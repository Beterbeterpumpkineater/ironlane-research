"""Independent deterministic test integration; never provided to the coding sessions."""
import re,random,subprocess,json,sys,hashlib,time,os
R=re.compile(rb'[A-Za-z0-9_-]{1,24},-?[0-9]+\Z')
# Preserve LF/CRLF semantics, no stray CR; no empty trailing row from final LF.
def oracle(raw):
 if len(raw)>8*1024*1024:return 2,b''
 lines=raw.split(b'\n'); lines=[x[:-1] if i<len(lines)-1 and x.endswith(b'\r') else x for i,x in enumerate(lines)]
 if lines[-1]==b'': lines.pop()
 if not lines or lines[0]!=b'id,amount_cents' or len(lines)>100001:return 2,b''
 totals={}
 for l in lines[1:]:
  if not R.fullmatch(l):return 2,b''
  a,b=l.split(b','); neg=b.startswith(b'-'); num=b.removeprefix(b'-').lstrip(b'0') or b'0'
  if len(num)>10 or int(num)>1000000000:return 2,b''
  n=int(num)*(-1 if neg else 1);totals[a]=totals.get(a,0)+n
 return 0,b'id,total_cents\n'+b''.join(x+b','+str(totals[x]).encode()+b'\n' for x in sorted(totals))
assert oracle(b'id,amount_cents\nA,5\nB,-2\nA,7\n')==(0,b'id,total_cents\nA,12\nB,-2\n')
assert oracle(b'id,amount_cents\nA,1000000001\n')==(2,b'')
fixed=[b'',b'garbage\n',b'id,amount_cents',b'id,amount_cents\n',b'id,amount_cents\r\nB,-2\r\nA,5',b'id,amount_cents\nA,000002\nA,-0002',b'id,amount_cents\nA,1000000000\nA,-1000000000',b'id,amount_cents\n\n',b'id,amount_cents\r',b'id,amount_cents\nA,1\r',b'id,amount_cents\nA,+2',b'id,amount_cents\nA,1,2',b'id,amount_cents\nA,',b'id,amount_cents\nA\x00,1',b'id,amount_cents\n'+b'x'*25+b',1',b'id,amount_cents\nA,1\n\n',b'id,amount_cents\nA,9999999999999999999999',b'id,amount_cents\nA,1\n'+b'B,1\n'*100000,b'id,amount_cents\n'+b'A,'+b'0'*(8*1024*1024),b'id,amount_cents\n'+b'A,1000000000\n'*100000,b'id,amount_cents\n'+b'A,-1000000000\n'*100000]
r=random.Random(950613); gen=[]
for i in range(45):
 eol=b'\r\n' if i%3==0 else b'\n'; rows=[b'id,amount_cents']+[f'{r.choice(["A","B","b","_","k-1","0","__","z"])} ,{r.randint(-1000000000,1000000000)}'.replace(' ,',',').encode() for _ in range(r.randrange(0,300))]
 gen.append(eol.join(rows)+(eol if i%2==0 else b''))
for i in range(25):
 a=bytearray(gen[i]); a.insert(r.randrange(len(a)+1),0); gen.append(bytes(a))
fixtures=fixed+gen
# Ground truth receipts include no solution implementation and no private data.
if len(sys.argv)==1:print(json.dumps({'cases':len(fixtures),'valid':sum(oracle(s)[0]==0 for s in fixtures),'sha256':hashlib.sha256(b''.join(hashlib.sha256(s).digest() for s in fixtures)).hexdigest()}));sys.exit(0)
result=[]
for i,s in enumerate(fixtures):
 rc,expected=oracle(s); t=time.perf_counter_ns()
 try:
  q=subprocess.run([sys.argv[1]],input=s,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,env={'PATH':'/usr/bin','LC_ALL':'C','HOME':'/tmp'}); observed=(q.returncode,q.stdout); passed=observed==(rc,expected); got=q.returncode
 except subprocess.TimeoutExpired:passed=False;got='timeout'
 result.append({'id':i,'passed':passed,'expected_rc':rc,'observed_rc':got,'elapsed_ms':(time.perf_counter_ns()-t)/1e6})
print(json.dumps({'passed':sum(x['passed'] for x in result),'cases':len(result),'results':result},indent=2));sys.exit(0 if all(x['passed'] for x in result) else 1)
