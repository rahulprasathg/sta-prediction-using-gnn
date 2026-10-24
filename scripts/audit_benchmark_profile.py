"""Compare original netlists with/without benchmark_v1, without wire parasitics."""
import json
import re
import subprocess
import hashlib
from pathlib import Path
from audit_electrical import ROOT, STA, LIBERTY, DESIGNS, section, violations

OUT = ROOT / "results/constraint_profile/unplaced_audit"
PROFILE = ROOT / "constraints/benchmark_v1/profile.tcl"

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for design in DESIGNS:
        if design == "gcd":
            continue
        folder = ROOT / "designs" / design
        sdc = folder / "constraint.sdc"
        top, = re.findall(r"^current_design\s+(\w+)\s*$", sdc.read_text(), re.M)
        for case in ("baseline", "benchmark_v1"):
            dest = OUT / design / case
            dest.mkdir(parents=True, exist_ok=True)
            commands = f"read_liberty {{{LIBERTY}}}\nread_verilog {{{folder / 'netlist.v'}}}\nlink_design {top}\nread_sdc {{{sdc}}}\n"
            if case == "benchmark_v1":
                commands += f"source {{{PROFILE}}}\n"
            for name, command in [("CAP", "report_check_types -max_capacitance -violators -digits 6"), ("SLEW", "report_check_types -max_slew -violators -digits 6"), ("SETUP", "report_checks -path_delay max -digits 6"), ("COVERAGE", "check_setup -verbose")]:
                commands += f"puts BEGIN_{name}\n{command}\nputs END_{name}\n"
            commands = 'if {[catch {\n' + commands + '\n} message]} {puts stderr "AUDIT_FAILED: $message"; exit 1}\nexit\n'
            script = dest / "run.tcl"
            script.write_text(commands)
            proc = subprocess.run([str(STA), "-no_init", "-exit", str(script)], capture_output=True, text=True, timeout=240)
            text = proc.stdout + proc.stderr
            (dest / "run.log").write_text(text)
            if proc.returncode or re.search(r"(?im)^\s*(Error\b|AUDIT_FAILED:)", text):
                raise RuntimeError(str(dest))
            cap = violations(section(text, "CAP"))
            slew = violations(section(text, "SLEW"))
            slacks = re.findall(r"([-+\d.]+)\s+slack", section(text, "SETUP"))
            assert slacks, "No timed paths"
            slack = min(map(float, slacks))
            row = dict(design=design, case=case, capacitance=len(cap), slew=len(slew), worst_reported_max_slack_ns=float(slack), coverage_diagnostics=section(text,"COVERAGE").strip(), warnings=re.findall(r"(?im)^.*Warning.*$",text), netlist_sha256=hashlib.sha256((folder/"netlist.v").read_bytes()).hexdigest(), sdc_sha256=hashlib.sha256(sdc.read_bytes()).hexdigest())
            rows.append(row)
            (OUT / "summary.json").write_text(json.dumps(rows,indent=2)+"\n")
            print(f"{design} {case}: cap={len(cap)} slew={len(slew)} max_slack={slack} ns", flush=True)
    print("Saved:", OUT / "summary.json", flush=True)

if __name__ == "__main__":
    main()
