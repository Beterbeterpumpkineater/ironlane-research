"""D1 timing collector: V2 bounded capture + Linux pidfd/wait4 per-child metrics.
Never imports generator or executes legacy oracle. Exact frozen manifest and
all four qualified binaries are mounted read-only by enclosing admitted scope.
"""
import csv
import hashlib
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import time

P=Path
FIX=P("/fixtures")
CAP=(2*1024*1024,32*1024)
EXPECTED_MANIFEST="9388d433da648147486deb5890bbd2660cef0731e226467f7c51b4de9b69f98e"
def sha(x):return hashlib.sha256(x).hexdigest()
def snapshot():
    result={}
    for n in ("loadavg","pressure/cpu","pressure/io","pressure/memory","meminfo"):
        try:
            data=(P("/proc")/n).read_text()
            if n=="meminfo":data="\n".join(s for s in data.splitlines() if s.startswith(("MemAvailable:","SwapFree:")))
            result[n]=data
        except OSError:result[n]=None
    return result

def observe(arm,case,stage,round_no,pos,rec):
    raw=FIX/f"{case}.rgba"
    expected=(FIX/f"{case}.out").read_bytes()
    if sha(raw.read_bytes())!=rec["input_sha256"] or sha(expected)!=rec["expected_sha256"]:
        raise ValueError("fixture mismatch")
    bufs=[bytearray(),bytearray()]
    seen=[0,0]
    p=None; pidfd=None; reaped=False; fault=None; ru=None; rc=None
    with raw.open("rb") as inp:
        utc0=time.time_ns()
        t0=time.monotonic_ns()
        deadline=t0+10_000_000_000
        try:
            p=subprocess.Popen([f"/apps/{arm}"],stdin=inp,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True,start_new_session=True,env={"PATH":"/usr/bin","LC_ALL":"C","HOME":"/tmp"})
            pidfd=os.pidfd_open(p.pid,0)
            with selectors.DefaultSelector() as sel:
                for i,f in enumerate((p.stdout,p.stderr)):
                    os.set_blocking(f.fileno(),False)
                    sel.register(f,selectors.EVENT_READ,i)
                sel.register(pidfd,selectors.EVENT_READ,2)
                while sel.get_map():
                    left=(deadline-time.monotonic_ns())/1e9
                    if left<=0: fault="timeout"; break
                    ready=sel.select(left)
                    if not ready: fault="timeout"; break
                    for key,_ in ready:
                        if time.monotonic_ns()>=deadline:
                            fault="timeout"; break
                        i=key.data
                        if i==2:
                            pid,stat,ru=os.wait4(p.pid,os.WNOHANG)
                            if pid!=p.pid:
                                fault="pidfd-wait4-mismatch"; break
                            reaped=True
                            rc=os.waitstatus_to_exitcode(stat)
                            p.returncode=rc
                            sel.unregister(pidfd)
                            continue
                        try:data=os.read(key.fd,min(65536,CAP[i]-seen[i]+1))
                        except BlockingIOError:continue
                        if not data:
                            sel.unregister(key.fileobj); continue
                        seen[i]+=len(data)
                        if seen[i]>CAP[i]:
                            fault=f"output-cap-{i}";break
                        bufs[i].extend(data)
                    if fault:break
            t1=time.monotonic_ns()
            if not reaped and not fault:fault="child-not-reaped"
        except Exception as exc:
            t1=time.monotonic_ns()
            fault=f"launcher-exception:{type(exc).__name__}:{exc}"
        finally:
            if p is not None:
                if fault is not None and not reaped:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    # pidfd waits for this exact child. Whole enclosing scope
                    # must still be proven dead on exit; no authority here.
                    if pidfd is not None:
                        with selectors.DefaultSelector() as cleanup:
                            cleanup.register(pidfd,selectors.EVENT_READ)
                            if cleanup.select(2):
                                pid,stat,ru=os.wait4(p.pid,os.WNOHANG)
                                if pid==p.pid:
                                    reaped=True;p.returncode=os.waitstatus_to_exitcode(stat)
                    if not reaped:fault="cleanup-hold"
                if p.stdout is not None:p.stdout.close()
                if p.stderr is not None:p.stderr.close()
            if pidfd is not None:os.close(pidfd)
    stdout=bytes(bufs[0]); stderr=bytes(bufs[1])
    passed=fault is None and rc==0 and stdout==expected and ru is not None
    row={"stage":stage,"round":round_no,"position":pos,"arm":arm,"size":case,
         "started_utc_ns":utc0,"wall_ns":t1-t0,"status":fault or "observed",
         "rc":rc,"passed":passed,"stdout_sha256":sha(stdout),"stderr_sha256":sha(stderr),
         "stdout_bytes":len(stdout),"stderr_bytes":len(stderr),
         "cpu_user_s":None if ru is None else ru.ru_utime,
         "cpu_system_s":None if ru is None else ru.ru_stime,
         "maxrss_kib":None if ru is None else ru.ru_maxrss,
         "observed_bytes_at_least":seen}
    print(json.dumps(row,sort_keys=True),flush=True)
    if not passed:raise SystemExit(2)

def main():
    raw=(FIX/"MANIFEST.json").read_bytes()
    if sha(raw)!=EXPECTED_MANIFEST:raise ValueError("manifest mismatch")
    manifest=json.loads(raw)
    sizes={r["id"]:r for r in manifest["records"] if r["class"]=="size"}
    assert set(sizes)=={"S","M","L"}
    arms=("Blood","FTLC","GCC","Clang")
    rows=list(csv.DictReader(open("/harness/ORDER.tsv"),delimiter="\t"))
    assert len(rows)==45
    assert {(int(r["round"]),r["size"]) for r in rows}=={(i,s) for i in range(1,16) for s in sizes}
    for r in rows:assert {r[f"arm{i}"] for i in range(1,5)}==set(arms)
    print(json.dumps({"stage":"start","host":snapshot(),"cache_intent":"warm files; OS cache state uncontrolled, fresh process each observation","temperature":None}),flush=True)
    # First starts during qualification already occurred; these are untimed
    # parity-checked warmup rows, not cold-cache samples.
    for case in ("S","M","L"):
        for pos,arm in enumerate(arms,1):
            observe(arm,case,"warmup",0,pos,sizes[case])
    for block,r in enumerate(rows,1):
        case=r["size"]; round_no=int(r["round"])
        print(json.dumps({"stage":"block","block":block,"round":round_no,"size":case,"utc_ns":time.time_ns(),"host":snapshot()}),flush=True)
        for pos in range(1,5):
            observe(r[f"arm{pos}"],case,"timed",round_no,pos,sizes[case])
    print(json.dumps({"stage":"end","host":snapshot()}),flush=True)
if __name__=="__main__":main()
