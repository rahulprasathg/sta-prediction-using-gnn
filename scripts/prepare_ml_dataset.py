import csv
import json
import math
from pathlib import Path
from extract_structural_features import NEIGHBOUR_FEATURES
from extract_structural_features_v3 import CONE_FEATURES

DESIGNS = {
    "gcd": 53,
    "uart": 94,
    "spi": 35,
    "dynamic_node": 2588,
    "aes": 691,
    "jpeg": 4403,
    "ethmac": 10629,
    "fifo": 1094,
    "s298": 20,
    "s344": 26,
    "s386": 13,
    "s400": 27,
    "s510": 13,
}

STRUCTURAL = [
    "cell_type",
    "node_kind",
    "data_input_pin_count",
    "data_predecessor_count",
    "data_successor_count",
    "logic_depth",
    "is_constant_output",
]
STRUCTURAL = STRUCTURAL + NEIGHBOUR_FEATURES + CONE_FEATURES
CONSTRAINTS = [
    "endpoint_clock",
    "clock_period_ns",
    "configured_input_delay_ns",
    "endpoint_output_delay_ns",
]
NUMERIC = STRUCTURAL[2:] + CONSTRAINTS[1:]
ROOT = Path(__file__).resolve().parents[1]


def read_table(path):
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    result = {}
    for row in rows:
        node = row["node"]
        if node in result:
            raise ValueError(f"{path}: duplicate node {node}")
        result[node] = row
    return result


def main():
    combined = []

    for design, expected_count in DESIGNS.items():
        folder = ROOT / "designs" / design
        structural = read_table(folder / "structural_features_v3.csv")
        constraints = read_table(folder / "constraint_features.csv")
        graph = json.loads((folder / "labeled_graph.json").read_text())

        if graph["graph"].get("slack_unit") != "ns":
            raise ValueError(f"{design}: expected labels in ns")
        if graph["graph"].get("analysis") != "max":
            raise ValueError(f"{design}: expected max analysis")

        nodes = graph["nodes"]
        ids = [node["id"] for node in nodes]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{design}: duplicate graph nodes")
        if set(structural) != set(ids):
            raise ValueError(f"{design}: structural/graph node mismatch")

        expected_metadata = {
            node for node, row in structural.items()
            if row["node_kind"] in {"register", "output"}
        }
        if set(constraints) != expected_metadata:
            raise ValueError(f"{design}: constraint coverage mismatch")

        design_rows = []
        for attributes in nodes:
            if attributes.get("is_endpoint") is not True:
                continue

            node = attributes["id"]
            features = structural[node]
            metadata = constraints[node]
            slack = float(attributes["slack_ns"])

            if not math.isfinite(slack):
                raise ValueError(f"{design}/{node}: invalid slack")
            if features["node_kind"] != attributes["endpoint_kind"]:
                raise ValueError(f"{design}/{node}: endpoint kind mismatch")
            if features["cell_type"] != attributes["cell_type"]:
                raise ValueError(f"{design}/{node}: cell type mismatch")
            if int(features["is_constant_output"]) != 0:
                raise ValueError(f"{design}/{node}: labeled constant output")

            row = {"design": design, "node": node}
            row.update({key: features[key] for key in STRUCTURAL})
            row.update({key: metadata[key] for key in CONSTRAINTS})

            for key in NUMERIC:
                value = float(row[key])
                if not math.isfinite(value) or value < 0:
                    raise ValueError(f"{design}/{node}: invalid {key}")
            if float(row["clock_period_ns"]) <= 0:
                raise ValueError(f"{design}/{node}: invalid clock period")

            row["slack_ns"] = slack
            design_rows.append(row)

        if len(design_rows) != expected_count:
            raise ValueError(
                f"{design}: expected {expected_count} labels, "
                f"found {len(design_rows)}"
            )

        combined.extend(design_rows)
        slacks = [row["slack_ns"] for row in design_rows]
        print(
            f"{design}: {len(design_rows)} endpoints; "
            f"slack {min(slacks):.6f} to {max(slacks):.6f} ns"
        )

    output = ROOT / "data" / "ml" / "endpoints_v3.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(combined[0]))
        writer.writeheader()
        writer.writerows(combined)

    print(f"\nTotal labeled endpoints: {len(combined)}")
    print(f"Saved: {output}")


if __name__ == "__main__":
    main()