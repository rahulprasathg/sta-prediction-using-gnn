from pathlib import Path
import hashlib, json, re, subprocess, sys, time
import numpy as np
import pandas as pd
import run_external as runner

R = Path("/home/rahul/fyp")
O = R / "results/external_validation_v1"
SEAL = O / "joint_prediction_seal_v1.json"
LOCK = O / "joint_reference_method_lock_v1.json"
MARKER = O / "labels_opened.json"
NAMES = ("rv32im", "fft64", "fma32", "router5")
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    assert sha(SEAL) == "3fbe5429ade3d09aeb3a22b4477dfbb26067c0de5c58c4c68c93671cab81ee7d"
    seal = json.loads(SEAL.read_text())
    for path, expected in seal["hashes"].items():
        assert sha(path) == expected, "Changed sealed input: " + path
    runner.w.method_check()
    return seal

def netlist(name):
    if name == "fma32":
        supplement = json.loads(
            (O / "fma32_constant_input_supplement_v1.json").read_text()
        )
        return Path(supplement["effective_netlist"])
    return O / name / "post_repair.v"

def create_lock():
    verify()
    assert not LOCK.exists() and not MARKER.exists(), "Reference stage already locked/opened"
    paths = [Path(__file__).resolve(), SEAL, runner.w.STA,
             runner.d.LIB, runner.w.PROFILE]
    for name in NAMES:
        paths += [netlist(name), O/name/"constraint.sdc", O/name/"post_repair.spef"]
    LOCK.write_text(json.dumps({
        "prediction_seal_sha256": sha(SEAL),
        "reference_rule": "Maximum-delay register-D setup and output-delay checks; no reset/set or minimum-delay checks",
        "coverage_rule": "Exact endpoint equality with sealed predictions; report every excluded check",
        "hashes": {str(p): sha(p) for p in paths},
    }, indent=2) + "\n")
    print("JOINT REFERENCE METHOD LOCKED", sha(LOCK))

def extract(name):
    assert name in NAMES
    verify()
    method = json.loads(LOCK.read_text())
    for path, expected in method["hashes"].items():
        assert sha(path) == expected, "Changed reference input: " + path

    running = subprocess.check_output(["ps", "-eo", "comm="], text=True).split()
    assert not set(running) & {"sta", "openroad", "yosys", "abc", "yosys-abc"}, \
        "Another EDA job is running"
    folder = O / name
    out = folder / "reference_joint_v1"
    assert not out.exists(), "Reference attempt already exists; inspect it before retrying."

    if MARKER.exists():
        marker = json.loads(MARKER.read_text())
        assert marker["prediction_seal_sha256"] == sha(SEAL)
        assert marker["reference_method_lock_sha256"] == sha(LOCK)
    else:
        MARKER.write_text(json.dumps({
            "created_utc": runner.d.utc(),
            "prediction_seal_sha256": sha(SEAL),
            "reference_method_lock_sha256": sha(LOCK),
            "rule": "External labels opened after both models were sealed; no subsequent tuning or model selection",
        }, indent=2) + "\n")

    out.mkdir()
    tcl = out / "reference.tcl"
    tcl.write_text(f"""read_liberty {runner.d.LIB}
read_verilog {netlist(name)}
link_design {name}
read_sdc {folder}/constraint.sdc
source {runner.w.PROFILE}
read_spef {folder}/post_repair.spef
check_setup -verbose
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 9 > {out}/reference_checks.json
report_check_types -max_capacitance -max_slew -violators -digits 6 > {out}/electrical.rpt
puts REFERENCE_SAVED
exit
""")
    print(name, "OpenSTA reference extraction started.", flush=True)
    start = time.monotonic()
    with (out / "opensta.log").open("w") as log:
        try:
            result = subprocess.run(
                [str(runner.w.STA), "-no_init", "-exit", str(tcl)],
                cwd=R, stdout=log, stderr=subprocess.STDOUT, timeout=1800
            )
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    text = (out / "opensta.log").read_text(errors="replace")
    (out / "process_status.json").write_text(json.dumps({
        "returncode": code,
        "seconds": round(time.monotonic() - start, 1),
    }, indent=2) + "\n")
    assert code == 0 and "REFERENCE_SAVED" in text, "OpenSTA failed; inspect saved log"
    assert not re.search(r"(?im)^\s*error\b", text), "OpenSTA reported errors"

    accepted, excluded = [], []
    checks = json.loads((out / "reference_checks.json").read_text())["checks"]
    for check in checks:
        if check["path_type"] == "max" and (
            check["type"] == "output_delay" or
            (check["type"] == "check" and check["endpoint"].endswith("/D"))
        ):
            node = "port:" + check["endpoint"] if check["type"] == "output_delay" \
                else check["endpoint"][:-2]
            accepted.append({"node": node, "slack_ns": float(check["slack"]) * 1e9})
        else:
            excluded.append({
                k: check.get(k) for k in ("type", "endpoint", "path_type")
            })

    reference = pd.DataFrame(accepted, columns=["node", "slack_ns"])
    predictions = pd.read_csv(folder / "prediction/predictions.csv")
    coverage = {
        "predicted": len(predictions),
        "reference": len(reference),
        "missing_predictions": sorted(set(reference.node) - set(predictions.node)),
        "predictions_without_reference": sorted(set(predictions.node) - set(reference.node)),
        "duplicate_reference_endpoints": reference.node[reference.node.duplicated()].tolist(),
        "excluded_checks": excluded,
    }
    (out / "coverage.json").write_text(json.dumps(coverage, indent=2) + "\n")
    assert not coverage["missing_predictions"], "Reference has unexpected endpoints"
    assert not coverage["predictions_without_reference"], "Predictions lack reference endpoints"
    assert reference.node.is_unique and predictions.node.is_unique
    assert np.isfinite(reference.slack_ns).all()

    reference = reference.set_index("node").loc[predictions.node].reset_index()
    reference.to_csv(out / "reference.csv", index=False)
    verify()
    files = [p for p in out.iterdir() if p.is_file()]
    (out / "reference_audit.json").write_text(json.dumps({
        "completed_utc": runner.d.utc(),
        "prediction_seal_sha256": sha(SEAL),
        "reference_method_lock_sha256": sha(LOCK),
        "effective_netlist": str(netlist(name)),
        "endpoints": len(reference),
        "negative_slack_endpoints": int((reference.slack_ns < 0).sum()),
        "hashes": {str(p): sha(p) for p in files},
    }, indent=2) + "\n")
    print(name, "REFERENCE SAVED; EXACT COVERAGE:", len(reference), flush=True)

if __name__ == "__main__":
    if sys.argv[1:] == ["lock"]:
        create_lock()
    elif len(sys.argv) == 3 and sys.argv[1] == "extract":
        extract(sys.argv[2])
    else:
        raise SystemExit("Use: lock | extract CIRCUIT")
