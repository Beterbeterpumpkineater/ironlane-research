import json, sys, time, traceback, pathlib, hashlib
sys.path.insert(0,"/harness")
from bridge import bounded_candidate
P=pathlib.Path
def digest(data):return hashlib.sha256(data).hexdigest()
fixture=P("/fixtures")
manifest=json.loads((fixture/"MANIFEST.json").read_text())
assert len(manifest["records"])==119
for k in ("FTLC","GCC","Clang","Blood"):
    for record in manifest["records"]:
        name=record["id"]; raw=fixture/f"{name}.csv"; expected=(fixture/f"{name}.out").read_bytes()
        assert digest(raw.read_bytes())==record["input_sha256"]
        assert digest(expected)==record["expected_sha256"]
        try:
            q=bounded_candidate(P("/apps")/k,raw,"legacy" if record["class"]=="legacy" else "new")
            passed=q["status"]=="observed" and q["rc"]==record["expected_rc"] and q["stdout"]==expected
            row={"arm":k,"case":name,"status":q["status"],"expected_rc":record["expected_rc"],"rc":q["rc"],"passed":passed,"wall_ns":q["wall_ns"],"stdout_sha256":digest(q["stdout"]),"stderr_sha256":digest(q["stderr"]),"stdout_bytes":len(q["stdout"]),"stderr_bytes":len(q["stderr"]),"deadline_s":q["deadline_s"],"utc_ns":time.time_ns()}
            if not passed:row["stdout_prefix_hex"]=q["stdout"][:256].hex();row["stderr_prefix_hex"]=q["stderr"][:256].hex()
        except Exception as exc:
            row={"arm":k,"case":name,"passed":False,"status":"launcher-exception","error":repr(exc)}
        print(json.dumps(row,sort_keys=True),flush=True)
        # First genuine discrepancy stops four-way qualification: no timings.
        if not row["passed"]:raise SystemExit(2)
