import sys,subprocess,random,json,hashlib
bin=sys.argv[1]; r=random.Random(441982)
def recur(n,x):
 for i in range(n):x=((x*1664525+1013904223)&0xffffffff);x^=x>>13
 return x
def make(rows,trail=True):
 return ('\n'.join(f'{a}\t{n}\t{x}' for a,n,x in rows)+ ('\n' if rows and trail else '')).encode(),b''.join(f'{a}\t{recur(n,x)}\n'.encode() for a,n,x in rows)
checks=[]
def run(args,raw,rc,out):
 try:
  q=subprocess.run([bin,*args],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8,env={'HOME':'/tmp','PATH':'/usr/bin','LC_ALL':'C'}); observed=q.returncode;ok=q.returncode==rc and q.stdout==out
 except subprocess.TimeoutExpired:observed='timeout';ok=False
 checks.append({'id':len(checks),'args':args,'input_sha256':hashlib.sha256(raw).hexdigest(),'expected_rc':rc,'actual_rc':observed,'passed':ok})
for rows in [[],[('A',0,7),('B',1,0)], [('Z',10000,0xffffffff),('a',0,0),('_',100,12)], [(f'R{i:03}',r.randrange(500),r.randrange(2**32)) for i in range(128)],[(f'x{i}',r.randrange(3000),r.randrange(2**32)) for i in range(40)]]:
 for end in [True,False]:
  raw,expected=make(rows,end)
  for t in ['1','2','4','8']:run([t],raw,0,expected)
for raw in [b'\n',b'a\t1\t1\r\n',b'a\t1\t1\na\t1\t2\n',b'a\t2000001\t1\n',b'a\t1\t4294967296\n',b'a\t-1\t0',b'a\t+0\t0\n',b'a/\t1\t1\n',b'a\x00\t1\t1\n',b'a\t1\t1\t3\n',b'a\t1\n',b'a\t\t0\n',b'X'*25+b'\t1\t1\n', b''.join(f'X{i}\t0\t0\n'.encode() for i in range(129)),b''.join(f'X{i}\t2000000\t0\n'.encode() for i in range(11)),b'a\t1\t'+b'9'*1048576]:run(['2'],raw,2,b'')
for args in [[],['0'],['9'],['01'],['1','extra'],['+1']]:run(args,b'',2,b'')
run(['4'],b'leading\t00001\t0000\n',0,f'leading\t{recur(1,0)}\n'.encode())
print(json.dumps({'cases':len(checks),'passed':sum(c['passed'] for c in checks),'results':checks},indent=2));sys.exit(0 if all(c['passed'] for c in checks) else 1)
