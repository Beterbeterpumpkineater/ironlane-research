"""Private source-only N1b nonwire qualification, no automatic main outside exact gate.
14/15 frozen cases; exact-postcheck-EEXIST barrier explicitly unsupported pending
separate reviewed mechanism. This is not primary timing qualification."""
import os,sys,json,base64,hashlib,stat,time,socket,pathlib,subprocess,threading
from oracle_source import cmd,request_bytes
from runner_source import ChildIO,snapshot,verify_post,remaining
from negative_source import put_marker,zero_request_observer
from runner_contract import verify_ack
from server_source import check_private_lo
ROOT=pathlib.Path('/fixture');REAL=pathlib.Path('/fixture-real')
FIXTURE_SHA='c81ebd6a8d80c60fd87d03399f94f1ea44bb6e8d5f900db0cb168e13ab69fd90'
APPS={'FTLC':'89ae2045042e238faaf31e0065ff56c3f2664b4c73643417f07be4070161b524',
'GCC':'c67fc23da93466ab75499ce4076a5bd1e0d1fc9fac7838971046866284dd6dd2',
'Clang':'ae8ab1184eb6ad4c26d9baa2db49d2d22782537481853abd096c0e51122c64a4',
'Blood':'dbc591ccefd0a87f95aa916e998fd1428284eec46378a0cbb50db06c5708046d'}
ZERO=('existing-regular','existing-hardlink','existing-symlink','existing-fifo','root-mode','slot-mode','root-symlink','slot-symlink')
FAULTS=('prewrite','file-fsync','dir-fsync')
OTHERS=('target-appearance','connection-refused','stall-EOF')
MARKER=b'N1 INDEPENDENT COMPETING TARGET\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def bounded(p,n):
    p=pathlib.Path(p);s=p.stat()
    if s.st_size>n:raise ValueError('input cap')
    raw=p.read_bytes()
    if len(raw)!=s.st_size:raise ValueError('source changed')
    return raw
def setup(case):
    if case=='root-symlink':
        # Wrapper private mount /fixture-real and exact relative/absolute link.
        if not ROOT.is_symlink() or ROOT.resolve()!=REAL or REAL.is_symlink() or not REAL.is_dir():raise ValueError('root link scope')
        base=REAL
    else:
        if not ROOT.is_dir() or ROOT.is_symlink():raise ValueError('root identity')
        base=ROOT
    if list(base.iterdir()):raise ValueError('root not fresh')
    base.chmod(0o700)
    (base/'slot1').mkdir(mode=0o700)
    if case=='slot-symlink':os.symlink('slot1',base/'slot0')
    else:(base/'slot0').mkdir(mode=0o700)
    d=base/'slot0'
    if case=='existing-regular':put_marker(d/'bundle.bin',b'N1 EXISTING REGULAR\n')
    elif case=='existing-hardlink':put_marker(d/'sentinel',b'N1 EXISTING HARDLINK\n');os.link(d/'sentinel',d/'bundle.bin',follow_symlinks=False)
    elif case=='existing-symlink':put_marker(d/'sentinel',b'N1 EXISTING SYMLINK\n');os.symlink('sentinel',d/'bundle.bin')
    elif case=='existing-fifo':os.mkfifo(d/'bundle.bin',0o600)
    elif case=='root-mode':base.chmod(0o755)
    elif case=='slot-mode':d.chmod(0o755)
    return base
def snap(case,base):
    result={'root':snapshot(ROOT)}
    if case=='root-symlink':result['isolated_link_target']=snapshot(base)
    return result
def create_exact_marker():
    target=ROOT/'slot0'/'bundle.bin'
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        if os.write(fd,MARKER)!=len(MARKER):raise ValueError('marker write')
        os.fsync(fd)
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode)!=0o600 or st.st_uid!=os.geteuid() or st.st_nlink!=1 or st.st_size!=len(MARKER):
            raise ValueError('marker creation identity')
        return {'dev':st.st_dev,'ino':st.st_ino,'mode':st.st_mode,'uid':st.st_uid,'nlink':st.st_nlink,'size':st.st_size,'sha256':sha(MARKER)}
    finally:os.close(fd)
def serve_case(case,wire,deadline,stop,ready,r):
    try:
      with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);srv.bind(('127.0.0.1',39117));srv.listen(1);ready.set()
        srv.settimeout(max(.01,deadline-time.monotonic()));c,peer=srv.accept()
        with c:
          if peer[0]!='127.0.0.1':raise ValueError('peer')
          expected=request_bytes('/api/cursor/start');buf=bytearray()
          while len(buf)<len(expected):
            c.settimeout(max(.01,deadline-time.monotonic()));b=c.recv(len(expected)-len(buf))
            if not b:raise ValueError('request EOF')
            buf+=b
          if bytes(buf)!=expected:raise ValueError('request')
          r['request_sha256']=sha(buf);r['connections']=1
          if case=='target-appearance':r['marker_at_create']=create_exact_marker()
          c.settimeout(max(.01,deadline-time.monotonic()));c.sendall(wire);r['wire_sha256']=sha(wire);r['wire_bytes']=len(wire)
          if case=='stall-EOF':
            # Deliberately keep full body connection open beyond candidate 2s
            # transaction deadline. Stop is set only after actual terminal.
            r['stall_started_ns']=time.monotonic_ns()
            while not stop.is_set() and time.monotonic()<deadline:stop.wait(.02)
            r['stall_ended_ns']=time.monotonic_ns()
          else:c.shutdown(socket.SHUT_WR)
        # Check no extra connections through terminal.
        srv.settimeout(.025)
        while not stop.is_set() and time.monotonic()<deadline:
          try:d,_=srv.accept()
          except socket.timeout:continue
          d.close();raise ValueError('unexpected second connection')
        srv.setblocking(False)
        try:d,_=srv.accept()
        except BlockingIOError:pass
        else:d.close();raise ValueError('unexpected queued connection')
    except BaseException as e:r['error']=type(e).__name__+': '+str(e)[:100]
    finally:ready.set()
def run(arm,case):
    if arm not in APPS or case not in ZERO+FAULTS+OTHERS:raise ValueError('scope')
    if os.sched_getaffinity(0)!={0}:raise ValueError('cpu')
    check_private_lo()
    raw=bounded('/fixtures.json',16777216)
    if sha(raw)!=FIXTURE_SHA or sha(bounded('/candidate/app',8388608))!=APPS[arm]:raise ValueError('pins')
    spec=json.loads(raw)['rows'][case]
    if spec.get('nonwire_case')!=case:raise ValueError('case')
    normal=base64.b64decode(spec['normal_ack_b64'],validate=True);wire=base64.b64decode(spec['wires_b64'][0],validate=True)
    expected=None if spec['ack_b64'] is None else base64.b64decode(spec['ack_b64'],validate=True)
    base=setup(case);before=snap(case,base)
    stop=threading.Event();ready=threading.Event();res={};server=None
    if case in ZERO:
        server=threading.Thread(target=zero_request_observer,args=(stop,ready,res,time.monotonic_ns()+4_000_000_000))
    elif case=='connection-refused':
        # Prove exact private port available then close; no listener created or
        # address outside the private fixed loopback requested.
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as probe:probe.bind(('127.0.0.1',39117))
        ready.set();res['listener_absent_preflight']=True
    else:
        server=threading.Thread(target=serve_case,args=(case,wire,time.monotonic()+4,stop,ready,res))
    if server:server.start()
    if not ready.wait(1) or 'error' in res:raise ValueError('server ready')
    env={'PATH':'/usr/bin','HOME':'/nonexistent','LANG':'C','LC_ALL':'C'}
    if case in FAULTS:env['N1_TEST_FAULT']=case
    end=time.monotonic_ns()+2_000_000_000
    p=subprocess.Popen(['/candidate/app'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,cwd=ROOT,close_fds=True)
    result={'arm':arm,'case':case,'qualification_only':True,'timing':None,'candidate_cpu_ns':None,'candidate_rss_bytes':None}
    try:
      io=ChildIO(p);io.command(cmd(1,0),end);p.stdin.close()
      if case=='stall-EOF':
        # Exact bounded timeout classification; no ACK2 or timing assertion.
        # Collect literal terminal if possible; force only exact child after cap.
        got=None;why=None;observed_error_ns=None
        try:got=io.ack(end)
        except Exception as e:
            why=type(e).__name__;observed_error_ns=time.monotonic_ns()
            if not isinstance(e,TimeoutError) or observed_error_ns<end:raise ValueError('early/non-timeout ACK failure') from e
        if p.poll() is None:
            try:p.wait(timeout=.25)
            except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=.5)
        stop.set()
        if server:server.join(timeout=.5)
        if got is not None or p.returncode is None or snap(case,base)!=before or 'error' in res or res.get('connections')!=1 or server is None or server.is_alive():raise ValueError('timeout effect/terminal')
        if res.get('request_sha256')!=spec['manifest']['request_sha256'][0] or res.get('wire_sha256')!=spec['manifest']['wire_sha256'][0] or res.get('wire_bytes')!=spec['manifest']['wire_size'][0]:raise ValueError('stall wire evidence')
        if not isinstance(res.get('stall_started_ns'),int) or not isinstance(res.get('stall_ended_ns'),int) or not res['stall_started_ns']<end<=observed_error_ns<=res['stall_ended_ns']:raise ValueError('stall duration evidence')
        result.update(status='UNKNOWN_TIMEOUT_NO_MUTATION',terminal=p.returncode,ack=None,reason=why,deadline_ns=end,ack_error_observed_ns=observed_error_ns,wire=res,prestate=before,poststate=snap(case,base))
        return result
      got=io.ack(end);code=io.terminal(end);stop.set()
      if server:server.join(timeout=remaining(end))
      if server and server.is_alive() or 'error' in res:raise ValueError('server terminal')
      verify_ack(got,expected)
      status=expected[8]
      if code!=status or io.err:raise ValueError('exit/stderr')
      after=snap(case,base)
      if case in ZERO:
        if res.get('connections')!=0 or before!=after:raise ValueError('zero connection/mutation')
      elif case=='connection-refused':
        if before!=after:raise ValueError('connection refusal mutation')
      elif case=='target-appearance':
        t='/fixture/slot0/bundle.bin'
        if set(after['root'])!=set(before['root'])|{t}:raise ValueError('marker set')
        if any(after['root'][k]!=v for k,v in before['root'].items()):raise ValueError('existing changed')
        marker=after['root'][t]
        if marker!=res.get('marker_at_create'):raise ValueError('marker creation/final identity mismatch')
      else:verify_post(before['root'],after['root'],0,status,normal[16:] if status==5 else None)
      if case in FAULTS+('target-appearance',):
        if res.get('connections')!=1 or res.get('request_sha256')!=spec['manifest']['request_sha256'][0] or res.get('wire_sha256')!=spec['manifest']['wire_sha256'][0]:raise ValueError('wire evidence')
      result.update(status='PASS_EXPECTED_NEGATIVE',exit=code,ack_bytes=len(got),ack_sha256=sha(got),wire=res,prestate=before,poststate=after)
      return result
    except BaseException:
      stop.set()
      if p.poll() is None:
        p.terminate()
        try:p.wait(timeout=.5)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=.5)
      if server:server.join(timeout=.5)
      try:print(json.dumps({'arm':arm,'case':case,'status':'HOLD','terminal':p.returncode,'server':res,'poststate':snap(case,base)},sort_keys=True),flush=True)
      except Exception:pass
      raise
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('scope')
    print(json.dumps(run(sys.argv[1],sys.argv[2]),sort_keys=True),flush=True)
