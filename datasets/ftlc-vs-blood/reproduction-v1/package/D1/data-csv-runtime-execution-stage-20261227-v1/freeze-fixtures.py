"""Source-only D1 V1/V2 fixture materializer, not executed at staging.
Requires prior hard reservation, independent review and isolated scratch.
Existing Python oracle integration only; new Blood candidates unchanged.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

H = b"id,amount_cents\n"
O = b"id,total_cents\n"
BRIDGE = Path(__file__).resolve().parents[1] / "data-csv-runtime-prereg-20261227-v2/legacy-oracle-bridge.py"
ROOT = Path(__file__).resolve().parents[1]

def digest(b):
    return hashlib.sha256(b).hexdigest()

def fmt(v):
    return str(v).encode("ascii")

def key(g):
    return b"k" + f"{g:05d}".encode("ascii")

def size_case(n, gcount):
    lines = []
    for i in range(n):
        j = (37 * i + 17) % n
        group, repeat = j % gcount, j // gcount
        lines.append(key(group) + b"," + fmt((group + 1) * (repeat - 4)) + b"\n")
    raw = H + b"".join(lines)
    expected = O + b"".join(key(g) + b"," + fmt(5 * (g + 1)) + b"\n" for g in range(gcount))
    return raw, expected

def cases():
    sizes = {k: size_case(n, g) for k, n, g in (("S",100,10),("M",10000,1000),("L",100000,10000))}
    for k, (raw, expected) in sizes.items():
        yield k, "size", raw, 0, expected
    positives = (
        (H, O),
        (b"id,amount_cents\r\nA,0002\r\nA,-0002\r\nB,-0", O+b"A,0\nB,0\n"),
        (H+b"A,1000000000\n"*100000, O+b"A,100000000000000\n"),
        (H+b"A,-1000000000\n"*100000, O+b"A,-100000000000000\n"),
        (H+b"Z,1\na,-2\n_,0\n", O+b"Z,1\n_,0\na,-2\n"),
        (H+b"x"*24+b",-1000000000\n", O+b"x"*24+b",-1000000000\n"),
    )
    for i,(raw,expected) in enumerate(positives,1):
        yield f"P{i:02d}", "new", raw, 0, expected
    L = sizes["L"][0]
    prefix, last = L[:-1].rsplit(b"\n",1)
    last_key = last.split(b",",1)[0]
    negatives = (
        H+b"A,1000000001\n", H+b"A,-1000000001\n",
        H+b"A,9223372036854775808\n", H+b"A,-9223372036854775809\n",
        H+b"A,+2\n", H+b"A,1,2\n", H+b",1\n", H+b"A,1\r",
        H+b"A,1\n\n", H+b"A,1\nB,\n", H+b"A,1\nB,\xff\n",
        H+b"A\x00,1\n", H+b"\xc3\xa9,1\n", H+b"x"*25+b",1\n",
        L+b"A,0\n", H+b"A,"+b"0"*(8*1024*1024),
        prefix+b"\n"+last_key+b",1000000001\n",
        H+b'"A",1\n', H+b"A,1\nB,1\rC,2\n",
    )
    for i,raw in enumerate(negatives,1):
        yield f"N{i:02d}", "new", raw, 2, b""

def main(out: Path):
    # Must verify full V1/V2 manifests outside this process before invocation.
    spec = importlib.util.spec_from_file_location("d1_exact_bridge", BRIDGE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    oracle, legacy = mod.load_pinned_oracle(
        ROOT/"agent-study/oracle/verify.py",
        ROOT/"agent-study/receipts/oracle-baseline.json")
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    records = []
    def store(name, group, raw, expected_rc, expected):
        if oracle(raw) != (expected_rc, expected):
            raise ValueError(f"independent oracle disagreement: {name}")
        for suffix, data in (("csv",raw),("out",expected)):
            path = out/f"{name}.{suffix}"
            with path.open("xb") as f:
                f.write(data)
            path.chmod(0o400)
        records.append({
            "id": name, "class": group, "bytes": len(raw),
            "input_sha256": digest(raw), "expected_sha256": digest(expected),
            "expected_rc": expected_rc, "expected_bytes": len(expected),
        })
    for i,raw in enumerate(legacy):
        rc, expect = oracle(raw)
        store(f"legacy-{i:02d}", "legacy", raw, rc, expect)
    for name,group,raw,rc,expect in cases():
        store(name, group, raw, rc, expect)
    if len(records) != 119:
        raise ValueError("unexpected fixture invocation count")
    data = {
        "count": len(records), "unique_inputs": len({r["input_sha256"] for r in records}),
        "records": records,
    }
    with (out/"MANIFEST.json").open("x", encoding="ascii") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    (out/"MANIFEST.json").chmod(0o400)
    # External reviewer must verify actual file hashes and closed-form expected
    # outputs before any candidate process is allowed to start.

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: freeze-fixtures.py ABSENT_PRIVATE_OUTPUT_DIRECTORY")
    main(Path(sys.argv[1]).absolute())
