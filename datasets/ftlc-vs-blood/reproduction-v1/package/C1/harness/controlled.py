"""C1 bounded collector, existing qualified D1 timing.py derivative; scope gate external.
Read-only source stage, no launch implied.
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
CAP=(4608,32*1024)
ARMS=("Blood","FTLC","GCC","Clang")
SCALE_IN="7426e2aa9c8e12cefa3cb5ce5714a28f0ffe5d704586c59898c2e92adcbdc08b"
SCALE_OUT="6a48b0ef89865d8ee3a2c03b0c85f4c5a90d2496587652638399ab57ffb3192d"
ORDER_HASH="edab9d32e285d1fba4202a49c36476b709e15733ee2ece5eb17773d1ec2cd054"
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

def observe(arm,case,stage,round_no,pos,rec,raw,expected=None):
    if arm not in ARMS or not isinstance(rec["args"],list) or len(rec["args"])>2: raise ValueError("fixed arm/args")
    if sha(raw.read_bytes())!=rec["input_sha256"] or (expected is not None and sha(expected)!=rec["expected_sha256"]):
        raise ValueError("fixture mismatch")
    timeout=8 if stage=="qualify" else 10
    bufs=[bytearray(),bytearray()]
    seen=[0,0]
    p=None; pidfd=None; reaped=False; fault=None; ru=None; rc=None
    with raw.open("rb") as inp:
        utc0=time.time_ns()
        t0=time.monotonic_ns()
        deadline=t0+timeout*1_000_000_000
        try:
            p=subprocess.Popen([f"/apps/{arm}",*rec["args"]],stdin=inp,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True,start_new_session=True,env={"PATH":"/usr/bin","LC_ALL":"C","HOME":"/tmp"})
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
    passed=fault is None and rc==rec["expected_rc"] and sha(stdout)==rec["expected_sha256"] and (expected is None or stdout==expected) and ru is not None
    row={"stage":stage,"round":round_no,"position":pos,"arm":arm,"case":case,"args":rec["args"],"input_sha256":rec["input_sha256"],"expected_sha256":rec["expected_sha256"],"expected_rc":rec["expected_rc"],"deadline_s":timeout,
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
    import sys
    if tuple(sys.argv[1:]) not in (('qualify',),('timed',)):raise SystemExit(3)
    if set(os.sched_getaffinity(0))!=set(range(8)):raise ValueError('eight logical CPUs required')
    mode=sys.argv[1]
    raw=P('/fixture/scale.tsv');assert sha(raw.read_bytes())==SCALE_IN
    print(json.dumps({'stage':'start','mode':mode,'host':snapshot(),'cpus':sorted(os.sched_getaffinity(0))}),flush=True)
    if mode=='qualify':
        # Manifest approval remains independent at host preflight. Runtime checks
        # every file against reviewed immutable literal hashes.
        root=P('/fixtures');m=json.loads((root/'MANIFEST.json').read_bytes())
        assert m['schema']=='c1-legacy-fixtures-v1' and len(m['records'])==63
        for i,r in enumerate(m['records']):
            assert r['id']==f'Q{i:02d}'
            prior=json.loads(P('/harness/legacy-oracle.json').read_bytes())['results'][i]
            assert prior['args']==r['args'] and prior['input_sha256']==r['input_sha256'] and prior['expected_rc']==r['expected_rc']
            expected=(root/(r['id']+'.out')).read_bytes();assert len(expected)==r['expected_bytes'] and len(expected)<=4608
            for pos,arm in enumerate(ARMS,1):observe(arm,r['id'],'qualify',i,pos,r,root/(r['id']+'.in'),expected)
    else:
        order=P('/harness/ORDER.tsv').read_bytes();assert sha(order)==ORDER_HASH
        rows=list(csv.DictReader(order.decode().splitlines(),delimiter='\t'));assert len(rows)==240
        expected_arms={(a,n) for a in ARMS for n in (1,2,4,8)}
        for block in range(15):
            batch=rows[block*16:block*16+16]
            assert [(int(r['round']),int(r['position'])) for r in batch]==[(block+1,i) for i in range(1,17)]
            assert {(r['arm'],int(r['threads'])) for r in batch}==expected_arms
        def scale(arm,n,stage,b,pos):
            observe(arm,'scale',stage,b,pos,{'args':[str(n)],'input_sha256':SCALE_IN,'expected_sha256':SCALE_OUT,'expected_rc':0},raw)
        for pos,(arm,n) in enumerate(sorted(expected_arms),1):scale(arm,n,'warmup',0,pos)
        for block in range(15):
            print(json.dumps({'stage':'block','round':block+1,'host':snapshot(),'utc_ns':time.time_ns()}),flush=True)
            for r in rows[block*16:block*16+16]:scale(r['arm'],int(r['threads']),'timed',int(r['round']),int(r['position']))
    print(json.dumps({'stage':'end','mode':mode,'host':snapshot()}),flush=True)
if __name__=='__main__':main()
