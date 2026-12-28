"""C1 existing-oracle integration. Only runs within admitted fixture phase.
No candidate executable called; preserves prior case generators and expected math.
"""
import hashlib, json, pathlib, sys
P=pathlib.Path
sha=lambda b:hashlib.sha256(b).hexdigest()
verify=P('/harness/verify.py').read_bytes()
legacy=P('/harness/legacy-oracle.json').read_bytes()
assert sha(verify)=='a0e101b4f26428a22c21f2bdc359ec29a927e552853b43d935cef2572b931429'
assert sha(legacy)=='02dc40eabc2a5ed9b810c264c7ff6bda4f2f07a6ceb25a59c8d0be87a6752d36'
control=json.loads(legacy);assert control['cases']==63 and control['passed']==63
# Keep exact historical generator/case matrix; replace its one subprocess
# callback with a fixture record callback. Skip only original runner+print.
start=b'def run(args,raw,rc,out):\n'; end=b'for rows in [[],[('; tail=b'print(json.dumps('
assert verify.count(start)==verify.count(end)==verify.count(tail)==1
prefix,rest=verify.split(start,1); _,cases=rest.split(end,1); cases=end+cases.split(tail,1)[0]
assert prefix.count(b'bin=sys.argv[1]; ')==1
prefix=prefix.replace(b'bin=sys.argv[1]; ',b'')
output=P('/fixtures-out');assert output.is_dir() and not list(output.iterdir())
records=[];total=0

def record(args,raw,rc,out):
    global total
    i=len(records); assert i<63 and isinstance(args,list) and all(isinstance(x,str) and len(x)<=8 for x in args)
    assert len(args)<=2 and rc in (0,2) and isinstance(raw,bytes) and isinstance(out,bytes)
    assert len(raw)<=1048608 and len(out)<=4608
    prior=control['results'][i]
    assert prior['id']==i and prior['args']==args and prior['input_sha256']==sha(raw) and prior['expected_rc']==rc and prior['passed'] is True
    # Require exact legacy refusal contract, not empty input rejection.
    if rc==2:assert out==b''
    stem=f'Q{i:02d}'
    for suffix,b in [('in',raw),('out',out)]:
        total+=len(b);assert total<=4*1024*1024
        with (output/f'{stem}.{suffix}').open('xb') as f:f.write(b)
    records.append({'id':stem,'args':args,'input_sha256':sha(raw),'expected_sha256':sha(out),'expected_bytes':len(out),'expected_rc':rc})
ns={};exec(compile(prefix,'<pinned-legacy-prefix>','exec'),ns);ns['run']=record;exec(compile(cases,'<pinned-legacy-cases>','exec'),ns)
assert len(records)==63
with (output/'MANIFEST.json').open('x') as f:json.dump({'schema':'c1-legacy-fixtures-v1','records':records},f,sort_keys=True,separators=(',',':'));f.write('\n')
print(json.dumps({'count':len(records),'bytes':total,'manifest_sha256':sha((output/'MANIFEST.json').read_bytes())},sort_keys=True))
