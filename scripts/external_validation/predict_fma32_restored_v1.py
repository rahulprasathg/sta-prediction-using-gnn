from pathlib import Path
import hashlib, json, sys
import predict_external_coverage_v1 as base

R = Path("/home/rahul/fyp")
O = R / "results/external_validation_v1"
P = O / "fma32"
LOCK = O / "fma32_constant_input_supplement_v1.json"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def inputs():
    audit_path = P / "constant_restoration_v1_audit.json"
    audit = json.loads(audit_path.read_text())
    assert audit["equivalence_passed"] and audit["returncode"] == 0
    files = {
        P / "flow_input.v": audit["reference_sha256"],
        P / "post_repair.v": audit["original_export_sha256"],
        P / "post_repair_constants_v1.v": audit["candidate_sha256"],
        P / "equivalence_constants_v1.ys": audit["proof_script_sha256"],
        P / "equivalence_constants_v1.log": audit["proof_log_sha256"],
        audit_path: sha(audit_path),
        Path(__file__).resolve(): sha(Path(__file__)),
        base.LOCK: sha(base.LOCK),
    }
    assert sha(base.LOCK) == "5fda78488ef38e0b6c22b42061dec066d00961d1106e5680ac219ef2a3664496"
    return files

def verify(files):
    for path, expected in files.items():
        assert sha(Path(path)) == expected, "Changed input: " + str(path)

if sys.argv[1:] == ["lock"]:
    assert not LOCK.exists(), "Supplement already exists"
    base.w.unscored()
    base.w.method_check()
    verify(json.loads(base.LOCK.read_text())["hashes"])
    files = inputs()
    verify(files)
    LOCK.write_text(json.dumps({
        "reason": "Restore original constant-zero exceptions[3] lost during OpenROAD export",
        "effective_netlist": str(P / "post_repair_constants_v1.v"),
        "reference_extraction_policy": "Use this same corrected netlist for later OpenSTA reference extraction",
        "model_or_feature_algorithm_changes": False,
        "hashes": {str(p): digest for p, digest in files.items()},
    }, indent=2) + "\n")
    print("FMA32 CORRECTED-INPUT SUPPLEMENT LOCKED", sha(LOCK))

elif sys.argv[1:] == ["predict"]:
    verify(json.loads(LOCK.read_text())["hashes"])
    original_infer = base.d.infer
    def infer(netlist, *args, **kwargs):
        assert Path(netlist) == P / "post_repair.v"
        return original_infer(P / "post_repair_constants_v1.v", *args, **kwargs)
    base.d.infer = infer
    base.predict("fma32")
else:
    raise SystemExit("Use: lock | predict")
