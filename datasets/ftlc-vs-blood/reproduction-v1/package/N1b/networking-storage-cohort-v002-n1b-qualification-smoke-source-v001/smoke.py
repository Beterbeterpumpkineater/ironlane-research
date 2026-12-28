"""First finite untimed source-built N1b qualification subset.
Run ONLY from exact root-admitted private-loopback scope wrapper.
No arbitrary path, no source/user data; 4 arms x 2 exact valid cases."""
import os,sys,json,base64,hashlib,stat,time,subprocess,pathlib
from oracle_source import cmd
from runner_source import ChildIO,snapshot,verify_post,make_server,validate_wire_receipt,remaining
from runner_contract import verify_ack
from server_source import check_private_lo
ROOT=pathlib.Path('/fixture')
FIXTURE_SHA='c81ebd6a8d80c60fd87d03399f94f1ea44bb6e8d5f900db0cb168e13ab69fd90'
APPS={'FTLC':'89ae2045042e238faaf31e0065ff56c3f2664b4c73643417f07be4070161b524',
'GCC':'c67fc23da93466ab75499ce4076a5bd1e0d1fc9fac7838971046866284dd6dd2',
'Clang':'ae8ab1184eb6ad4c26d9baa2db49d2d22782537481853abd096c0e51122c64a4',
'Blood':'dbc591ccefd0a87f95aa916e998fd1428284eec46378a0cbb50db06c5708046d'}
def sha(b):return hashlib.sha256(b).hexdigest()
def bounded(p,n):
    x=pathlib.Path(p).read_bytes()
    if len(x)>n:raise ValueError('read cap')
    return x
def run(arm,case):
    if arm not in APPS or case not in ('single','full'):raise ValueError('scope')
    if os.sched_getaffinity(0)!={0}:raise ValueError('cpu gate')
    check_private_lo()
    raw=bounded('/fixtures.json',16777216)
    if sha(raw)!=FIXTURE_SHA or sha(bounded('/candidate/app',8388608))!=APPS[arm]:raise ValueError('source pins')
    spec=json.loads(raw)['rows'][case];m=spec['manifest']
    wires=[base64.b64decode(x,validate=True) for x in spec['wires_b64']]
    want=base64.b64decode(spec['ack_b64'],validate=True)
    if not (m['status']==0 and want[8]==0 and sha(want)==m['ack_sha256'] and len(want)==m['ack_size']):raise ValueError('expected')
    if len(wires)!=len(m['paths']) or [sha(x) for x in wires]!=m['wire_sha256'] or list(map(len,wires))!=m['wire_size']:raise ValueError('wire pins')
    if not ROOT.is_dir() or ROOT.is_symlink() or list(ROOT.iterdir()):raise ValueError('private fixture')
    ROOT.chmod(0o700);(ROOT/'slot0').mkdir(mode=0o700);(ROOT/'slot1').mkdir(mode=0o700)
    before=snapshot(ROOT)
    plan=[(p,w,[4096]) for p,w in zip(m['paths'],wires)]
    server,res=make_server(plan,time.monotonic()+3)
    end=time.monotonic_ns()+2_000_000_000
    p=subprocess.Popen(['/candidate/app'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
      env={'PATH':'/usr/bin','HOME':'/nonexistent','LANG':'C','LC_ALL':'C'},cwd=ROOT,close_fds=True)
    try:
        io=ChildIO(p);io.command(cmd(m['fixture_id'],0),end);p.stdin.close()
        actual=io.ack(end);exit_code=io.terminal(end)
        verify_ack(actual,want)
        if exit_code!=0 or io.err:raise ValueError('candidate exit/stderr')
        server.join(timeout=remaining(end))
        if server.is_alive() or 'error' in res:raise ValueError('server terminal')
        receipts=validate_wire_receipt({'manifest':m},res['receipt'])
        after=snapshot(ROOT);verify_post(before,after,0,0,want[16:])
        return {'arm':arm,'case':case,'status':'PASS','exit':exit_code,'requests':len(receipts),
            'wire_receipts':receipts,'ack_sha256':sha(actual),'ack_bytes':len(actual),'target_sha256':after['/fixture/slot0/bundle.bin']['sha256'],
            'target_bytes':after['/fixture/slot0/bundle.bin']['size'],'prestate':before,'poststate':after,
            'timing':None,'candidate_cpu_ns':None,'candidate_rss_bytes':None,'qualification_only':True}
    except BaseException:
        # Exact child owned by this one test; no unrelated process action;
        # outer scoped timeout/release proves any residual owned process.
        if p.poll() is None:
            p.terminate()
            try:p.wait(timeout=.5)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=.5)
        try:print(json.dumps({'arm':arm,'case':case,'status':'HOLD','terminal':p.returncode,'poststate':snapshot(ROOT)},sort_keys=True),flush=True)
        except Exception:pass
        raise
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('scope')
    print(json.dumps(run(sys.argv[1],sys.argv[2]),sort_keys=True),flush=True)
