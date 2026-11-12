from pathlib import Path
from threading import Lock
import json
import sys
import joblib
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from gnn_data import load_graphs, tensorize, EXPECTED_SHA
from gnn_model import EndpointGraphSAGE

MODEL_ROOT = ROOT / "results" / "gnn_repaired_v1"
DESIGNS = (
    "aes", "dynamic_node", "ethmac", "fifo", "gcd", "jpeg",
    "s298", "s344", "s386", "s400", "s510", "spi", "uart",
)
SEEDS = (42, 43, 44)
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
_LOCK = Lock()
_GRAPHS = None

def available_models():
    return [
        {"design": design, "seed": seed}
        for design in DESIGNS
        for seed in SEEDS
        if all(
            (MODEL_ROOT / f"seed_{seed}" / design / name).is_file()
            for name in ("model.pt", "preprocessing.joblib", "metrics.json")
        )
    ]

def run_diagnosis(design: str, seed: int = 42) -> dict:
    global _GRAPHS
    if design not in DESIGNS or seed not in SEEDS:
        raise ValueError("Unsupported design or seed.")

    with _LOCK:
        folder = MODEL_ROOT / f"seed_{seed}" / design
        metrics = json.loads((folder / "metrics.json").read_text())
        prep = joblib.load(folder / "preprocessing.joblib")
        expected = set(DESIGNS) - {design}
        if metrics["test_design"] != design or metrics["seed"] != seed:
            raise ValueError("Checkpoint metadata does not match selection.")
        for training in (metrics["train_designs"], prep["train_designs"]):
            if len(training) != 12 or set(training) != expected:
                raise ValueError("Invalid held-out training split.")
        if any(
            item["dataset_sha256"] != EXPECTED_SHA
            for item in (metrics, prep)
        ):
            raise ValueError("Model dataset provenance mismatch.")

        if _GRAPHS is None:
            _GRAPHS = load_graphs()
        batch = tensorize(_GRAPHS[design], prep)
        saved = torch.load(
            folder / "model.pt", map_location="cpu", weights_only=True
        )
        if saved["architecture"] != metrics["architecture"]:
            raise ValueError("Checkpoint architecture metadata mismatch.")
        if batch["inputs"]["x"].shape[1] != saved["architecture"]["input_dim"]:
            raise ValueError("Preprocessing feature dimension mismatch.")

        model = EndpointGraphSAGE(**saved["architecture"])
        model.load_state_dict(saved["state_dict"], strict=True)
        model = model.to(DEVICE).eval()
        with torch.inference_mode():
            inputs = {k: v.to(DEVICE) for k, v in batch["inputs"].items()}
            residual = model(**inputs).cpu().numpy().astype(np.float64)
        slack = batch["clock_period_ns"] - residual
        if slack.shape != (len(batch["endpoint_names"]),):
            raise ValueError("Prediction shape mismatch.")
        if not np.isfinite(slack).all():
            raise ValueError("Non-finite predictions.")
        predictions = [
            {
                "endpoint": str(endpoint),
                "predicted_slack_ns": round(float(value), 9),
                "predicted_status": (
                    "potential_violation" if value < 0 else "non_negative_slack"
                ),
            }
            for endpoint, value in zip(batch["endpoint_names"], slack)
        ]
        return {
            "design": design,
            "seed": seed,
            "model": "GraphSAGE",
            "checkpoint": f"seed_{seed}_{design}",
            "device": str(DEVICE),
            "prediction_count": len(predictions),
            "predictions": predictions,
            "disclaimer": (
                "Research prototype using prepared circuit graphs. "
                "The selected design was held out from this model's training. "
                "Negative predictions require STA verification; "
                "violation detection performance has not been established."
            ),
        }
