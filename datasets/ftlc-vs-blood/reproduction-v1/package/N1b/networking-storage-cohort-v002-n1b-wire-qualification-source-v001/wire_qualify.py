"""Remaining exact untimed wire-only qualification; 29 frozen cases x4 arms.
No timing, no nonwire or external network. Run only existing admitted wrapper."""
import os,sys,json,base64,hashlib,time,socket,subprocess,pathlib,threading
from oracle_source import cmd,request_bytes
from runner_source import ChildIO,snapshot,verify_post,remaining,validate_wire_receipt
from runner_contract import verify_ack
from server_source import check_private_lo
ROOT=pathlib.Path('/fixture')
FIXTURE_SHA='c81ebd6a8d80c60fd87d03399f94f1ea44bb6e8d5f900db0cb168e13ab69fd90'
APPS={'FTLC':'89ae2045042e238faaf31e0065ff56c3f2664b4c73643417f07be4070161b524',
'GCC':'c67fc23da93466ab75499ce4076a5bd1e0d1fc9fac7838971046866284dd6dd2',
'Clang':'ae8ab1184eb6ad4c26d9baa2db49d2d22782537481853abd096c0e51122c64a4',
'Blood':'dbc591ccefd0a87f95aa916e998fd1428284eec46378a0cbb50db06c5708046d'}
CASES=tuple('bad-media body-over-cap chunked colon-whitespace cumulative-plus-one duplicate-length extra-byte fail-second folded fragment-mixed fragment-one gzip header-over-cap leading-zero malformed-crlf max-cumulative missing-length mixed-case-reordered negative-length opaque-valid overflow-length short-body signed-length status302 status429 status500 unknown-header wrong-status zero-length'.split())
def sha(b):return hashlib.sha256(b).hexdigest()
def bounded(path,cap):
    p=pathlib.Path(path);s=p.stat()
    if s.st_size>cap:raise ValueError('read cap')
    r=p.read_bytes()
    if len(r)!=s.st_size:raise ValueError('source size')
    return r
def server_loop(plan,parts,deadline,stop,ready,res):
    """One expected connection per frozen path, then enforce no extra connections
    until the exact candidate terminal. Positive cases require full send receipts;
    malformed final responses may be partially transmitted, not falsely complete."""
    receipts=[]
    def left():
        r=deadline-time.monotonic()
        if r<=0:raise TimeoutError('server deadline')
        return r
    def accept(s):
        while not stop.is_set():
            s.settimeout(min(.025,left()))
            try:return s.accept()
            except socket.timeout:continue
        return None
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as srv:
            srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            srv.bind(('127.0.0.1',39117));srv.listen(1);ready.set()
            for path,wire in plan:
                expected=request_bytes(path)
                item=accept(srv)
                if item is None:raise ValueError('missing expected connection')
                c,peer=item
                with c:
                    if peer[0]!='127.0.0.1':raise ValueError('peer')
                    if len(wire)>8192+65536+1024:raise ValueError('server wire cap')
                    req=bytearray()
                    while len(req)<len(expected):
                        c.settimeout(left());p=c.recv(len(expected)-len(req))
                        if not p:raise ValueError('request EOF')
                        req.extend(p)
                    if bytes(req)!=expected:raise ValueError('request bytes')
                    c.setblocking(False)
                    try:
                        if c.recv(1,socket.MSG_PEEK):raise ValueError('request surplus')
                    except BlockingIOError:pass
                    c.setblocking(True);at=0;partial=False;idx=0
                    try:
                        while at<len(wire):
                            n=parts[idx%len(parts)];idx+=1
                            if not 1<=n<=4096:raise ValueError('fragment schedule')
                            part=wire[at:at+n]
                            c.settimeout(left());c.sendall(part);at+=len(part)
                        c.shutdown(socket.SHUT_WR)
                    except (BrokenPipeError,ConnectionResetError):
                        partial=True
                    receipts.append({'path':path,'request_sha256':sha(req),'wire_sha256':sha(wire),
                        'intended_wire_bytes':len(wire),'acknowledged_sendall_prefix_bytes':at,'partial':partial,'fragment_calls':idx})
            # Keep exact listener until child terminal; no extra accepted/queued attempts.
            item=accept(srv)
            if item is not None:
                item[0].close();raise ValueError('extra connection')
            srv.setblocking(False)
            try:c,_=srv.accept()
            except BlockingIOError:pass
            else:
                c.close();raise ValueError('extra queued connection')
        res['receipts']=receipts
    except BaseException as e:
        res['error']=type(e).__name__+': '+str(e)[:160]
        res['receipts']=receipts
    finally:ready.set()
def validate_negative(m,rows):
    """All manifest paths observed in exact order, nonterminal preceding good
    responses fully sent; final invalid response may close early. No extra/missing."""
    if len(rows)!=len(m['paths']):raise ValueError('negative request count')
    for i,r in enumerate(rows):
        n=m['wire_size'][i]
        if (r['path']!=m['paths'][i] or r['request_sha256']!=m['request_sha256'][i] or
            r['wire_sha256']!=m['wire_sha256'][i] or r['intended_wire_bytes']!=n):raise ValueError('negative wire hash/order')
        at=r['acknowledged_sendall_prefix_bytes']
        if not 0<=at<=n:raise ValueError('wire count')
        if i+1<len(rows) and (r['partial'] or at!=n):raise ValueError('preceding accepted response partial')
        if not r['partial'] and at!=n:raise ValueError('alleged full prefix')
def run(arm,case):
    if arm not in APPS or case not in CASES:raise ValueError('scope')
    if os.sched_getaffinity(0)!={0}:raise ValueError('cpu gate')
    check_private_lo()
    raw=bounded('/fixtures.json',16777216)
    if sha(raw)!=FIXTURE_SHA or sha(bounded('/candidate/app',8388608))!=APPS[arm]:raise ValueError('pins')
    spec=json.loads(raw)['rows'][case]
    if 'nonwire_case' in spec:raise ValueError('wire only')
    m=spec['manifest'];status=m['status']
    if status not in (0,2):raise ValueError('status')
    wires=[base64.b64decode(x,validate=True) for x in spec['wires_b64']]
    want=base64.b64decode(spec['ack_b64'],validate=True)
    if want[8]!=status or sha(want)!=m['ack_sha256'] or len(want)!=m['ack_size']:raise ValueError('expected')
    if len(wires)!=len(m['paths']) or [sha(x) for x in wires]!=m['wire_sha256'] or list(map(len,wires))!=m['wire_size']:raise ValueError('wire pins')
    if not ROOT.is_dir() or ROOT.is_symlink() or list(ROOT.iterdir()):raise ValueError('root')
    ROOT.chmod(0o700);(ROOT/'slot0').mkdir(mode=0o700);(ROOT/'slot1').mkdir(mode=0o700)
    before=snapshot(ROOT)
    stop=threading.Event();ready=threading.Event();res={}
    plan=list(zip(m['paths'],wires));parts=spec.get('fragments',[4096])
    if not parts or any(not 1<=v<=4096 for v in parts):raise ValueError('fragment')
    server=threading.Thread(target=server_loop,args=(plan,parts,time.monotonic()+3,stop,ready,res),daemon=False)
    server.start()
    if not ready.wait(1) or 'error' in res:raise ValueError('listener')
    end=time.monotonic_ns()+2_000_000_000
    p=subprocess.Popen(['/candidate/app'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
      env={'PATH':'/usr/bin','HOME':'/nonexistent','LANG':'C','LC_ALL':'C'},cwd=ROOT,close_fds=True)
    try:
        io=ChildIO(p);io.command(cmd(m['fixture_id'],0),end);p.stdin.close()
        got=io.ack(end);code=io.terminal(end);stop.set()
        verify_ack(got,want)
        if code!=status or io.err:raise ValueError('exit/stderr')
        server.join(timeout=remaining(end))
        if server.is_alive() or 'error' in res:raise ValueError('server terminal '+res.get('error',''))
        rows=res['receipts']
        if not status:validate_wire_receipt({'manifest':m},rows)
        else:validate_negative(m,rows)
        after=snapshot(ROOT);verify_post(before,after,0,status,want[16:] if not status else None)
        return {'arm':arm,'case':case,'status':'PASS','expected_exit':status,'exit':code,'ack_bytes':len(got),
          'ack_sha256':sha(got),'wire_receipts':rows,'request_count':len(rows),'no_extra_connections':True,'fragment_schedule':parts,
          'prestate':before,'poststate':after,'timing':None,'candidate_cpu_ns':None,'candidate_rss_bytes':None,'qualification_only':True}
    except BaseException:
        stop.set()
        if p.poll() is None:
            p.terminate()
            try:p.wait(timeout=.5)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=.5)
        server.join(timeout=.5)
        try:print(json.dumps({'arm':arm,'case':case,'status':'HOLD','terminal':p.returncode,'server':res,'poststate':snapshot(ROOT)},sort_keys=True),flush=True)
        except Exception:pass
        raise
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('scope')
    print(json.dumps(run(sys.argv[1],sys.argv[2]),sort_keys=True),flush=True)
