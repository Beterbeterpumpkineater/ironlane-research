"""Source-only controlled fixture negative cases. Never run outside independently
admitted private namespace, exact mount identity and sole owner. No main."""
import os,stat,time,socket,threading,hashlib
from runner_source import (FIXTURE,CANDIDATE,check_admitted,snapshot,verify_post,ChildIO,
                           remaining,sha)
from oracle_source import cmd,ack
import subprocess
def put_marker(p,b):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        if os.write(fd,b)!=len(b):raise ValueError('marker short write')
    finally:os.close(fd)
def prepare_prestate(admission,independent_live_gate_verify,case):
    check_admitted(admission,independent_live_gate_verify)
    # Exact initially empty controlled dir slots, independent gate owns namespace.
    root=FIXTURE
    s=root.lstat()
    if not stat.S_ISDIR(s.st_mode) or stat.S_IMODE(s.st_mode)!=0o700 or s.st_uid!=os.geteuid():raise ValueError('root identity')
    if sorted(p.name for p in root.iterdir())!=['slot0','slot1']:raise ValueError('root inventory')
    for n in ('slot0','slot1'):
        d=root/n;t=d.lstat()
        if not stat.S_ISDIR(t.st_mode) or stat.S_IMODE(t.st_mode)!=0o700 or t.st_uid!=os.geteuid() or list(d.iterdir()):raise ValueError('slot identity')
    d=root/'slot0';target=d/'bundle.bin';sentinel=d/'sentinel'
    if case=='existing-regular':put_marker(target,b'N1 EXISTING REGULAR\n')
    elif case=='existing-hardlink':put_marker(sentinel,b'N1 EXISTING HARDLINK\n');os.link(sentinel,target,follow_symlinks=False)
    elif case=='existing-symlink':put_marker(sentinel,b'N1 EXISTING SYMLINK\n');os.symlink('sentinel',target)
    elif case=='existing-fifo':os.mkfifo(target,0o600)
    elif case=='root-mode':os.chmod(root,0o755)
    elif case=='slot-mode':os.chmod(d,0o755)
    else:raise ValueError('unsupported prestate')
    return snapshot(root)
def zero_request_observer(stop,ready,result,deadline_ns):
    """Exact loopback listener independently checks whether any TCP connect
    occurs until candidate terminal; no external client/real host."""
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            s.bind(('127.0.0.1',39117));s.listen(1);s.settimeout(.025)
            ready.set();result['connections']=0
            while not stop.is_set():
                if time.monotonic_ns()>=deadline_ns:raise TimeoutError('zero request deadline')
                try:c,peer=s.accept()
                except socket.timeout:continue
                with c:
                    result['connections']+=1
                    raise ValueError('unexpected connection')
            # Final queued connection check after exact child terminal.
            s.setblocking(False)
            try:c,_=s.accept()
            except BlockingIOError:pass
            else:
                c.close();result['connections']+=1;raise ValueError('queued connection')
    except Exception as e:result['error']=type(e).__name__
    finally:ready.set()
def run_zero_request(admission,independent_live_gate_verify,case):
    before=prepare_prestate(admission,independent_live_gate_verify,case)
    ready=threading.Event();stop=threading.Event();obs={}
    expiry=min(admission.deadline_ns,time.monotonic_ns()+2_500_000_000)
    server=threading.Thread(target=zero_request_observer,args=(stop,ready,obs,expiry),daemon=False)
    server.start()
    if not ready.wait(remaining(expiry)) or 'error' in obs:raise RuntimeError('listener readiness')
    end=min(admission.deadline_ns,time.monotonic_ns()+2_000_000_000)
    p=subprocess.Popen([str(CANDIDATE)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
      env={'PATH':'/usr/bin','HOME':'/nonexistent','LANG':'C','LC_ALL':'C'},cwd='/fixture',close_fds=True)
    try:
        io=ChildIO(p);io.command(cmd(1,0),end);p.stdin.close()
        received=io.ack(end);code=io.terminal(end)
        if received!=ack(2) or code!=2:raise ValueError('refusal contract')
        verify_post(before,snapshot(FIXTURE),0,2)
    finally:stop.set()
    server.join(timeout=remaining(expiry))
    if server.is_alive() or obs.get('connections')!=0 or 'error' in obs:raise ValueError('zero request nonqualified')
    return {'case':case,'status':2,'ack_sha':sha(received),'connections':0,'exit':code}
