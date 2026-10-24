import csv
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STA = Path("/home/rahul/OpenSTA/build/sta")
LIBERTY = Path("/home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib")
OUTPUT = ROOT / "results" / "electrical_audit" / "original"

DESIGNS = [
    "gcd", "uart", "spi", "dynamic_node", "aes", "jpeg",
    "ethmac", "fifo", "s298", "s344", "s386", "s400", "s510",
]


def section(text, name):
    begin = f"BEGIN_{name}"
    end = f"END_{name}"
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError(f"Missing or ambiguous report section: {name}")
    return text.split(begin, 1)[1].split(end, 1)[0]


def violations(text):
    rows = []
    for line in text.splitlines():
        if "(VIOLATED)" not in line:
            continue
        fields = line.split()
        if len(fields) != 5 or fields[-1] != "(VIOLATED)":
            raise ValueError(f"Unexpected report format: {line}")
        rows.append({
            "pin": fields[0],
            "limit": float(fields[1]),
            "actual": float(fields[2]),
            "slack": float(fields[3]),
        })
    return rows


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    summary = []

    for design in DESIGNS:
        folder = ROOT / "designs" / design
        sdc = (folder / "constraint.sdc").read_text()
        tops = re.findall(
            r"^[ \t]*current_design[ \t]+(\w+)[ \t]*$",
            sdc,
            re.MULTILINE,
        )
        if len(tops) != 1:
            raise ValueError(f"{design}: cannot determine top module")

        commands = f"""
if {{[catch {{
    read_liberty {{{LIBERTY}}}
    read_verilog netlist.v
    link_design {tops[0]}
    read_sdc constraint.sdc
    puts BEGIN_CAP
    report_check_types -max_capacitance -violators -digits 6
    puts END_CAP
    puts BEGIN_SLEW
    report_check_types -max_slew -violators -digits 6
    puts END_SLEW
}} message]}} {{
    puts stderr "AUDIT_FAILED: $message"
    exit 1
}}
exit
"""
        run = subprocess.run(
            [str(STA), "-exit", "/dev/stdin"],
            input=commands,
            cwd=folder,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        log = OUTPUT / f"{design}.log"
        log.write_text(run.stdout)

        if run.returncode != 0 or re.search(
            r"(?im)^\s*(?:Error\b|AUDIT_FAILED:)", run.stdout
        ):
            raise RuntimeError(f"{design}: audit failed; inspect {log}")

        cap = violations(section(run.stdout, "CAP"))
        slew = violations(section(run.stdout, "SLEW"))
        row = {
            "design": design,
            "capacitance_violations": len(cap),
            "slew_violations": len(slew),
            "worst_cap_pin": min(
                cap, key=lambda item: item["slack"]
            )["pin"] if cap else "",
            "worst_slew_pin": min(
                slew, key=lambda item: item["slack"]
            )["pin"] if slew else "",
        }
        summary.append(row)
        print(
            f"{design}: capacitance={len(cap)}, slew={len(slew)}",
            flush=True,
        )
        if re.search(r"(?im)^\s*Warning\b", run.stdout):
            print(f"  Warnings present: inspect {log}", flush=True)

    output = OUTPUT / "summary.csv"
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    print("Saved:", output)
    print("Complete reports:", OUTPUT)


if __name__ == "__main__":
    main()