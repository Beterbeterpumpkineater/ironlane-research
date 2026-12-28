"""Unexecuted source-only adapter for the existing frozen Python oracle.
Caller MUST already enforce the V1/V2 no-network read-only sandbox,
process-tree reservation and external resource/timing receipt contract.
"""
import hashlib
import json
import os
import selectors
import signal
import subprocess
import time
from pathlib import Path

SOURCE_SHA = "bbc9ec47a31c588ea2e5e3123e258e1ab23b7b63bb4d5ba8a0f815399ab7c1fe"
BASELINE_SHA = "ad07bcffee99bdb031b32148c5971fdfd233193a5bd52d34cb669dc30f7bf57d"
FIXTURE_SHA = "8cc48b10bf442a58c14bed1fef91b7ddb283262773946de1bd661f0bbd5b0e53"
MARKER = b"if len(sys.argv)==1:"
OUT_CAP = 2 * 1024 * 1024
ERR_CAP = 32 * 1024

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def load_pinned_oracle(source: Path, baseline: Path):
    """Returns original exact oracle(raw) and immutable legacy fixture tuple.
    Only the pinned pre-run prefix is executed, never the historical CLI runner.
    """
    raw = source.read_bytes()
    base = baseline.read_bytes()
    if sha(raw) != SOURCE_SHA or sha(base) != BASELINE_SHA:
        raise ValueError("legacy source/baseline mismatch")
    if raw.count(MARKER) != 1:
        raise ValueError("legacy boundary mismatch")
    prefix = raw.split(MARKER, 1)[0]
    namespace = {}
    exec(compile(prefix, "<pinned-legacy-oracle-prefix>", "exec"), namespace)
    cases = tuple(namespace["fixtures"])
    oracle = namespace["oracle"]
    observed = {
        "cases": len(cases),
        "valid": sum(oracle(case)[0] == 0 for case in cases),
        "sha256": sha(b"".join(hashlib.sha256(case).digest() for case in cases)),
    }
    expected = {"cases": 91, "valid": 52, "sha256": FIXTURE_SHA}
    if observed != expected or json.loads(base) != expected:
        raise ValueError("legacy corpus mismatch")
    return oracle, cases

def bounded_candidate(executable: Path, input_path: Path, category: str):
    """One candidate execution in an already qualified enclosing sandbox.
    Returns exact captured bytes only when within cap, status and monotonic wall;
    externally measured CPU/RSS/no-mutation and expected-output comparison
    are separate required gates. Never use this as a sandbox launcher.
    """
    if category not in ("legacy", "new"):
        raise ValueError("unknown timing class")
    timeout = 5 if category == "legacy" else 10
    # Resolve exact candidate before entering scope and verify hash externally.
    if not executable.is_absolute() or not input_path.is_absolute():
        raise ValueError("absolute pinned paths required")
    with input_path.open("rb") as inp:
        t0 = time.monotonic_ns()
        p = subprocess.Popen(
            [str(executable)], stdin=inp, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, close_fds=True, start_new_session=True,
            env={"PATH": "/usr/bin", "LC_ALL": "C", "HOME": "/tmp"},
        )
        end = t0 + timeout * 1_000_000_000
        chunks = [bytearray(), bytearray()]
        caps = (OUT_CAP, ERR_CAP)
        seen = [0, 0]
        fault = None
        rc = None
        try:
            with selectors.DefaultSelector() as sel:
                for i, f in enumerate((p.stdout, p.stderr)):
                    os.set_blocking(f.fileno(), False)
                    sel.register(f, selectors.EVENT_READ, i)
                while sel.get_map():
                    left = (end - time.monotonic_ns()) / 1_000_000_000
                    if left <= 0:
                        fault = "timeout"
                        break
                    ready = sel.select(left)
                    if not ready:
                        fault = "timeout"
                        break
                    for key, _ in ready:
                        if time.monotonic_ns() >= end:
                            fault = "timeout"
                            break
                        i = key.data
                        try:
                            # At most one excess byte necessary for cap refusal.
                            data = os.read(key.fd, min(65536, caps[i] - seen[i] + 1))
                        except BlockingIOError:
                            continue
                        if not data:
                            sel.unregister(key.fileobj)
                            continue
                        seen[i] += len(data)
                        if seen[i] > caps[i]:
                            fault = f"output-cap-{i}"
                            break
                        chunks[i].extend(data)
                    if fault is not None:
                        break
            if fault is None:
                left = (end - time.monotonic_ns()) / 1_000_000_000
                if left <= 0:
                    fault = "timeout"
                else:
                    try:
                        rc = p.wait(timeout=left)
                    except subprocess.TimeoutExpired:
                        fault = "timeout"
        finally:
            # Bounded cleanup of the one job's group; never a global process kill.
            if fault is not None or rc is None:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    fault = "cleanup-hold"
            p.stdout.close()
            p.stderr.close()
        # Wall includes process spawn/read/wait; fault cleanup is separate adverse
        # execution and is never admitted to primary successful timing.
        return {
            "status": "observed" if fault is None else fault,
            "rc": rc,
            "wall_ns": time.monotonic_ns() - t0,
            "stdout": bytes(chunks[0]),
            "stderr": bytes(chunks[1]),
            "observed_bytes_at_least": tuple(seen),
            "deadline_s": timeout,
        }
