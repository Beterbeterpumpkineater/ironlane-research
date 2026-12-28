"""Bounded controller source only. No main, no import-time file/socket/process
activity. Never invoke outside independently admitted one-CPU private leaf.
Requires exact approved source, fixture manifests, hard caps, and OS authority."""
import os, stat, time, hashlib, selectors, subprocess, struct, pathlib, threading
from dataclasses import dataclass
from oracle_source import cmd, ACK_CAP
from runner_contract import verify_ack
from server_source import serve_exact,check_private_lo
CANDIDATE=pathlib.Path('/candidate/app')
FIXTURE=pathlib.Path('/fixture')
ERR_CAP=65536
FILE_CAP=1048656
@dataclass(frozen=True)
class Admission:
    # Created only by the exact existing gate adapter after independent live
    # effective cgroup/identity and protected-headroom checks, not a user flag.
    scope_hash:str
    binary_sha:str
    boot_id:str
    cgroup_rel:str
    coordinator_receipt_sha:str
    deadline_ns:int
    expected_cpu:str
def sha(b):return hashlib.sha256(b).hexdigest()
def read_small(path,cap):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size>cap:raise ValueError('bounded file')
        out=bytearray()
        while True:
            b=os.read(fd,min(65536,cap+1-len(out)))
            if not b:break
            out+=b
            if len(out)>cap:raise ValueError('over cap')
        again=os.fstat(fd)
        if (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)!=(again.st_dev,again.st_ino,again.st_size,again.st_mtime_ns,again.st_ctime_ns):raise ValueError('changed')
        return bytes(out)
    finally:os.close(fd)
def check_admitted(a, independent_live_gate_verify):
    # Callback must bind exact gate authentic receipt and currently live leaf
    # identity; this source does not supply trusted gate authority itself.
    if not isinstance(a,Admission) or not independent_live_gate_verify(a):raise RuntimeError('admission authority HOLD')
    for v in (a.scope_hash,a.binary_sha,a.coordinator_receipt_sha):
        if len(v)!=64 or any(c not in '0123456789abcdef' for c in v):raise ValueError('digest')
    if time.monotonic_ns()>=a.deadline_ns:raise TimeoutError('scope deadline')
    if pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()!=a.boot_id:raise ValueError('boot')
    if pathlib.Path('/proc/self/cgroup').read_text().strip()!='0::'+a.cgroup_rel:raise ValueError('cgroup identity')
    if not a.cgroup_rel.startswith('/') or '..' in a.cgroup_rel.split('/'):raise ValueError('scope path')
    cg=pathlib.Path('/sys/fs/cgroup')/a.cgroup_rel.lstrip('/')
    if (cg/'memory.max').read_text().strip()!='1073741824' or (cg/'memory.swap.max').read_text().strip()!='0':raise ValueError('hard resource caps')
    if (cg/'cpuset.cpus.effective').read_text().strip()!=a.expected_cpu or not a.expected_cpu.isdecimal():raise ValueError('one logical CPU')
    quota,period=(cg/'cpu.max').read_text().split()
    if quota=='max' or int(quota)>int(period):raise ValueError('CPU quota')
    if str(os.sched_getaffinity(0))!=str({int(a.expected_cpu)}):raise ValueError('affinity')
    check_private_lo()
    # This independently checks file identity/hash; outer read-only mount
    # and actual binary provenance are independently required.
    if sha(read_small(CANDIDATE,64*1024*1024))!=a.binary_sha:raise ValueError('binary hash')
def snapshot(root):
    """Only controlled fixture tree. Never follow links, read FIFO, or enumerate
    arbitrary outside paths; source-only verifier for exact allowed fixture names."""
    info={}
    def walk(p,rel,depth):
        if depth>2:raise ValueError('tree cap')
        s=p.lstat()
        x={'dev':s.st_dev,'ino':s.st_ino,'mode':s.st_mode,'uid':s.st_uid,'nlink':s.st_nlink,'size':s.st_size}
        if stat.S_ISLNK(s.st_mode):x['link']=os.readlink(p)
        elif stat.S_ISREG(s.st_mode):x['sha256']=sha(read_small(p,FILE_CAP))
        elif stat.S_ISFIFO(s.st_mode):pass
        elif stat.S_ISDIR(s.st_mode):
            del x['size']  # directory allocated size is not immutable content
            names=sorted(q.name for q in p.iterdir())
            allowed={'slot0','slot1'} if depth==0 else {'bundle.bin','sentinel'}
            if len(names)>len(allowed) or any(n not in allowed for n in names):raise ValueError('unexpected fixture inventory')
            for n in names:walk(p/n,rel+'/'+n,depth+1)
        else:raise ValueError('unexpected fixture inode')
        info[rel]=x
    walk(root,'/fixture',0);return info
def verify_post(before,after,slot,status,expected_bundle=None):
    target=f'/fixture/slot{slot}/bundle.bin'
    if status==2:
        # Compare all existing entries and exact name set. Directory timestamp
        # deliberately not part of state; inode/mode/links and names retained.
        if before!=after:raise ValueError('mutation on refusal')
    elif status in (0,5):
        if target in before or set(after)!=set(before)|{target}:raise ValueError('target set')
        for k,v in before.items():
            if v!=after[k]:raise ValueError('existing object changed')
        t=after[target]
        if not stat.S_ISREG(t['mode']) or stat.S_IMODE(t['mode'])!=0o600 or t['uid']!=os.geteuid() or t['nlink']!=1:
            raise ValueError('target metadata')
        if expected_bundle is None or t['size']!=len(expected_bundle) or t['sha256']!=sha(expected_bundle):raise ValueError('target bytes')
    else:raise ValueError('nonqualified status')
def remaining(deadline_ns):
    r=(deadline_ns-time.monotonic_ns())/1e9
    if r<=0:raise TimeoutError('absolute sample deadline')
    return r
class ChildIO:
    def __init__(self,p):
        self.p=p;self.err=bytearray();self.out=bytearray()
        for stream in (p.stdin,p.stdout,p.stderr):os.set_blocking(stream.fileno(),False)
    def command(self,frame,deadline_ns):
        if len(frame)!=12:raise ValueError('command frame')
        at=0
        with selectors.DefaultSelector() as sel:
            sel.register(self.p.stdin,selectors.EVENT_WRITE)
            while at<len(frame):
                if not sel.select(remaining(deadline_ns)):raise TimeoutError('command')
                try:n=os.write(self.p.stdin.fileno(),frame[at:])
                except BlockingIOError:continue
                if n<=0:raise ValueError('command write')
                at+=n
    def _read(self,deadline_ns,want_eof=False):
        with selectors.DefaultSelector() as sel:
            sel.register(self.p.stdout,selectors.EVENT_READ,'out')
            sel.register(self.p.stderr,selectors.EVENT_READ,'err')
            while sel.get_map():
                if not want_eof and len(self.out)>=16:
                    n=int.from_bytes(self.out[12:16],'little')
                    if n>ACK_CAP or len(self.out)>16+n:raise ValueError('ACK overflow/trailing bytes')
                    if len(self.out)==16+n:
                        got=bytes(self.out);self.out.clear();return got
                events=sel.select(remaining(deadline_ns))
                if not events:raise TimeoutError('ACK/terminal')
                for k,_ in events:
                    try:b=os.read(k.fd,65536)
                    except BlockingIOError:continue
                    if not b:
                        sel.unregister(k.fileobj);continue
                    if k.data=='err':
                        self.err+=b
                        if len(self.err)>ERR_CAP:raise ValueError('stderr cap')
                    else:
                        self.out+=b
                        if want_eof or len(self.out)>16+ACK_CAP:raise ValueError('unexpected stdout')
            if not want_eof:raise ValueError('ACK missing')
    def ack(self,deadline_ns):return self._read(deadline_ns)
    def terminal(self,deadline_ns):
        self._read(deadline_ns,True)
        return self.p.wait(timeout=remaining(deadline_ns))
def make_server(plan,absolute_seconds):
    ready=threading.Event();result={}
    def thread():
        try:result['receipt']=serve_exact(plan,absolute_seconds,ready.set)
        except Exception as e:result['error']=type(e).__name__
        finally:ready.set()
    t=threading.Thread(target=thread,daemon=False)
    t.start()
    if not ready.wait(max(0,absolute_seconds-time.monotonic())) or 'error' in result:raise RuntimeError('server readiness')
    return t,result
def validate_wire_receipt(scenario,rows):
    """Independent exact accepted transcript vs immutable fixture manifest.
    The acknowledged_sendall_prefix field means local completed sendall only,
    not proof of TCP delivery; client exact EOF+ACK+terminal are additionally required."""
    manifest=scenario["manifest"]
    paths=manifest["paths"]
    requests=manifest["request_sha256"]
    wires=manifest["wire_sha256"]
    sizes=manifest["wire_size"]
    if not 1<=len(paths)<=17 or not(len(paths)==len(requests)==len(wires)==len(sizes)==len(rows)):
        raise ValueError("wire receipt coverage")
    for i,r in enumerate(rows):
        if (r["path"]!=paths[i] or r["request_sha256"]!=requests[i] or
           r["wire_sha256"]!=wires[i] or r["intended_wire_bytes"]!=sizes[i] or
           r["partial"] is not False or r["acknowledged_sendall_prefix_bytes"]!=sizes[i]):
            raise ValueError("partial/wrong wire receipt")
    return rows

def unmeasured_metrics():
    # No CPU/RSS/peak measurement adapter proven in this source stage.
    # Do not count wall-only rows as primary-qualified, silently drop missing
    # measurements or substitute server/controller process RSS as candidate RSS.
    return {"candidate_cpu_user_ns":None,"candidate_cpu_system_ns":None,
      "candidate_rss_peak_bytes":None,"candidate_rss_scope":"unknown",
      "server_cpu_ns":None,"controller_cpu_ns":None,"whole_cgroup_memory_peak_bytes":None,
      "whole_cgroup_memory_events":None,"measurement_status":"HOLD_UNMEASURED_CPU_RSS",
      "primary_eligible":False}
def run_valid_sample(admission,independent_live_gate_verify,scenario,phase,expected_ack_bytes):
    """One valid sample only, initial source. Outer gate must own cleanup/terminal
    reconciliation for every exception; no unsafe retry, no arbitrary kill.
    Scenario fixture id and exact server plan from independently frozen manifest.
    No direct call until independent runner review and approved gate integration."""
    check_admitted(admission,independent_live_gate_verify)
    if phase not in ('cold','resident') or scenario['fixture_id'] not in (1,2):raise ValueError('timed scope')
    if expected_ack_bytes[8]!=0:raise ValueError('not qualified success')
    plan=scenario['plan']
    before=snapshot(FIXTURE)
    # Startup/ready before timing, independently bounded by scope. Server waits
    # through sample deadline; a fresh server for second resident request.
    t,srv=make_server(plan,min(admission.deadline_ns/1e9,time.monotonic()+2.5))
    start=time.monotonic_ns();end=min(start+2_000_000_000,admission.deadline_ns)
    p=subprocess.Popen([str(CANDIDATE)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
      env={'PATH':'/usr/bin','HOME':'/nonexistent','LANG':'C','LC_ALL':'C'},cwd='/fixture',close_fds=True)
    io=ChildIO(p)
    io.command(cmd(scenario['fixture_id'],0),end)
    if phase=='cold':p.stdin.close()
    first=io.ack(end)
    if phase=='cold':
        code=io.terminal(end);finished=time.monotonic_ns()
        if code!=0:raise RuntimeError('candidate terminal mismatch')
    verify_ack(first,expected_ack_bytes)
    t.join(timeout=remaining(end))
    if t.is_alive() or 'error' in srv:raise RuntimeError('server terminal')
    first_server=validate_wire_receipt(scenario,srv['receipt'])
    if phase=='cold':
        verify_post(before,snapshot(FIXTURE),0,0,first[16:])
        return {'wall_ns':finished-start,'phase':phase,'wire':first_server,'ack_sha':sha(first),'stderr_sha':sha(io.err),'measurements':unmeasured_metrics()}
    verify_post(before,snapshot(FIXTURE),0,0,first[16:])
    before2=snapshot(FIXTURE)
    t2,srv2=make_server(plan,min(admission.deadline_ns/1e9,time.monotonic()+2.5))
    start2=time.monotonic_ns();end2=min(start2+2_000_000_000,admission.deadline_ns)
    io.command(cmd(scenario['fixture_id'],1),end2);second=io.ack(end2);finished2=time.monotonic_ns()
    verify_ack(second,expected_ack_bytes);p.stdin.close()
    code=io.terminal(end2);t2.join(timeout=remaining(end2))
    if code!=0 or t2.is_alive() or 'error' in srv2:raise RuntimeError('resident terminal mismatch')
    verify_post(before2,snapshot(FIXTURE),1,0,second[16:])
    return {'wall_ns':finished2-start2,'phase':phase,'wire':validate_wire_receipt(scenario,srv2['receipt']),'ack_sha':sha(second),'stderr_sha':sha(io.err),'warmup_ack_sha':sha(first),'warmup_wire':first_server,'measurements':unmeasured_metrics()}
