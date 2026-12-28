"""Restricted N1b successful transactions only. Original apps, exact frozen wire.
Direct child wait4, resident observed proc tick interval, no metric substitution."""
import os,sys,json,base64,time,subprocess,pathlib,threading
from oracle_source import cmd
from runner_source import ChildIO,snapshot,verify_post,remaining,validate_wire_receipt
from runner_contract import verify_ack,schedule
from wire_qualify import APPS,FIXTURE_SHA,sha,bounded,server_loop
from server_source import check_private_lo
ROOT=pathlib.Path('/fixture')
TOOLS={'ftlc':'FTLC','gcc':'GCC','clang':'Clang','blood':'Blood'}
HZ=os.sysconf('SC_CLK_TCK')
def proc(pid):
    now=time.monotonic_ns()
    s=pathlib.Path(f'/proc/{pid}/stat').read_text()
    if int(s.split(' (',1)[0])!=pid:raise ValueError('PID')
    f=s.rsplit(') ',1)[1].split()
    if HZ<=0 or len(f)<20:raise ValueError('proc metric')
    return {'pid':pid,'start_ticks':int(f[19]),'state':f[0],'user_ticks':int(f[11]),'system_ticks':int(f[12]),'observed_ns':now,'read_end_ns':time.monotonic_ns()}
def launch_server(plan,parts):
    stop=threading.Event();ready=threading.Event();res={}
    def work():
        start=time.thread_time_ns()
        try:server_loop(plan,parts,time.monotonic()+3,stop,ready,res)
        finally:res['thread_cpu_ns']=time.thread_time_ns()-start
    t=threading.Thread(target=work,daemon=False);t.start()
    if not ready.wait(1) or 'error' in res:raise ValueError('listener')
    return t,stop,res
def stop_server(t,stop,res,deadline,manifest):
    stop.set();t.join(timeout=remaining(deadline))
    if t.is_alive() or 'error' in res or not isinstance(res.get('thread_cpu_ns'),int):raise ValueError('server terminal '+res.get('error',''))
    return validate_wire_receipt({'manifest':manifest},res['receipts']),res['thread_cpu_ns']
def direct_terminal(p,io,end):
    io._read(end,True)
    while True:
        pid,status,ru=os.wait4(p.pid,os.WNOHANG)
        if pid:
            terminal=time.monotonic_ns()
            if pid!=p.pid:raise ValueError('wait4 identity')
            p.returncode=os.waitstatus_to_exitcode(status)
            if ru.ru_maxrss<=0 or ru.ru_utime<0 or ru.ru_stime<0:raise ValueError('missing wait4 metric')
            return p.returncode,terminal,{'user_ns':round(ru.ru_utime*1e9),'system_ns':round(ru.ru_stime*1e9),'maxrss_bytes':ru.ru_maxrss*1024,'maxrss_scope':'direct child lifetime kernel wait4; includes startup and resident warmup','cpu_scope':'direct child lifetime through terminal'}
        remaining(end);time.sleep(.0001)
def run(index,arm,case,phase,rnd,position):
    if schedule()[index]!=(case,phase,rnd,position,arm.lower()) or TOOLS[arm.lower()]!=arm:raise ValueError('schedule')
    if os.sched_getaffinity(0)!={0}:raise ValueError('cpu gate')
    check_private_lo()
    raw=bounded('/fixtures.json',16777216)
    if sha(raw)!=FIXTURE_SHA or sha(bounded('/candidate/app',8388608))!=APPS[arm]:raise ValueError('pins')
    spec=json.loads(raw)['rows'][case];m=spec['manifest']
    wires=[base64.b64decode(x,validate=True) for x in spec['wires_b64']]
    want=base64.b64decode(spec['ack_b64'],validate=True)
    if not (m['status']==0 and want[8]==0 and sha(want)==m['ack_sha256'] and len(want)==m['ack_size']):raise ValueError('expected')
    if len(wires)!=len(m['paths']) or [sha(x) for x in wires]!=m['wire_sha256'] or list(map(len,wires))!=m['wire_size']:raise ValueError('wire pins')
    if not ROOT.is_dir() or ROOT.is_symlink() or list(ROOT.iterdir()):raise ValueError('private fixture')
    ROOT.chmod(0o700);(ROOT/'slot0').mkdir(mode=0o700);(ROOT/'slot1').mkdir(mode=0o700)
    before=snapshot(ROOT);plan=list(zip(m['paths'],wires));parts=spec.get('fragments',[4096])
    if not parts or any(not 1<=v<=4096 for v in parts):raise ValueError('fragment')
    active=[];p=None
    try:
        t,stop,res=launch_server(plan,parts);active.append((t,stop,res))
        c0=time.thread_time_ns();start=time.monotonic_ns();end=start+2_000_000_000
        p=subprocess.Popen(['/candidate/app'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
          env={'PATH':'/usr/bin','HOME':'/nonexistent','LANG':'C','LC_ALL':'C'},cwd=ROOT,close_fds=True)
        io=ChildIO(p)
        io.command(cmd(m['fixture_id'],0),end)
        if phase=='cold':p.stdin.close()
        first=io.ack(end);first_ack_ns=time.monotonic_ns()
        if phase=='cold':
            code,terminal,usage=direct_terminal(p,io,end);c1=time.thread_time_ns()
            if code!=0 or io.err:raise ValueError('terminal')
            rows,scpu=stop_server(t,stop,res,end,m)
            verify_ack(first,want);after=snapshot(ROOT);verify_post(before,after,0,0,want[16:])
            return {'index':index,'arm':arm,'case':case,'phase':phase,'round':rnd,'position':position,'status':'PASS','exit':code,'wall_ns':terminal-start,'start_ns':start,'ack_ns':first_ack_ns,'terminal_ns':terminal,'candidate_lifetime':usage,'candidate_cpu_interval':None,'server_cpu_ns':scpu,'controller_cpu_ns':c1-c0,'wire_receipts':rows,'ack_bytes':len(first),'ack_sha256':sha(first),'prestate':before,'poststate':after,'stderr_bytes':len(io.err),'stderr_sha256':sha(io.err),'no_extra_connections':True,'fragment_schedule':parts}
        # Warmup is separately validated, never measured as the resident row.
        warm_rows,warm_cpu=stop_server(t,stop,res,end,m);verify_ack(first,want)
        before2=snapshot(ROOT);verify_post(before,before2,0,0,want[16:])
        t2,stop2,res2=launch_server(plan,parts);active.append((t2,stop2,res2))
        base=proc(p.pid)
        if base['state']=='Z':raise ValueError('resident not live')
        c2=time.thread_time_ns();s2=time.monotonic_ns();e2=s2+2_000_000_000
        io.command(cmd(m['fixture_id'],1),e2);second=io.ack(e2);a2=time.monotonic_ns();c3=time.thread_time_ns()
        post=proc(p.pid) # unreaped child remains identifiable including zombie; no poll/wait beforehand
        if (base['pid'],base['start_ticks'])!=(post['pid'],post['start_ticks']) or min(post['user_ticks']-base['user_ticks'],post['system_ticks']-base['system_ticks'])<0:raise ValueError('resident CPU identity')
        p.stdin.close();code,terminal,usage=direct_terminal(p,io,e2)
        if code!=0 or io.err:raise ValueError('terminal')
        rows,scpu=stop_server(t2,stop2,res2,e2,m);verify_ack(second,want)
        after=snapshot(ROOT);verify_post(before2,after,1,0,want[16:])
        return {'index':index,'arm':arm,'case':case,'phase':phase,'round':rnd,'position':position,'status':'PASS','exit':code,'wall_ns':a2-s2,'start_ns':s2,'ack_ns':a2,'terminal_ns':terminal,'candidate_lifetime':usage,'candidate_cpu_interval':{'before':base,'after':post,'clock_ticks_per_second':HZ,'user_ticks':post['user_ticks']-base['user_ticks'],'system_ticks':post['system_ticks']-base['system_ticks'],'scope':'observed proc stat interval bracketing second send/ACK; after may include terminal tail; tick quantization'},'server_cpu_ns':scpu,'controller_cpu_ns':c3-c2,'wire_receipts':rows,'ack_bytes':len(second),'ack_sha256':sha(second),'prestate':before2,'poststate':after,'warmup':{'prestate':before,'poststate':before2,'wire_receipts':warm_rows,'ack_sha256':sha(first),'ack_bytes':len(first),'server_cpu_ns':warm_cpu},'stderr_bytes':len(io.err),'stderr_sha256':sha(io.err),'no_extra_connections':True,'fragment_schedule':parts}
    except BaseException as ex:
        for t,stop,res in active:stop.set()
        if p is not None and p.returncode is None:
            p.terminate()
            try:p.wait(timeout=.5)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=.5)
        for t,stop,res in active:t.join(timeout=.5)
        try:print(json.dumps({'index':index,'arm':arm,'case':case,'phase':phase,'status':'HOLD','error':str(ex),'type':type(ex).__name__,'terminal':None if p is None else p.returncode,'server':[r for _,_,r in active],'poststate':snapshot(ROOT)},sort_keys=True),flush=True)
        except Exception:pass
        raise
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('scope')
    idx,arm,case,phase,rnd,pos=sys.argv[1:]
    print(json.dumps(run(int(idx),arm,case,phase,int(rnd),int(pos)),sort_keys=True),flush=True)
