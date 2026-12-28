"""Approved private synthetic corpus generation only; no listener or candidate.
Execute inside gated namespace with exact readonly upstream source and source modules."""
import sys, json, base64, hashlib, re
from fixture_source import cases, public_bodies
from oracle_source import (PATHS_SINGLE,PATHS_FULL,success_wire,request_bytes,expected_ack,ack,bundle)
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode('ascii')
raw=open('/source/test_harvest.py','rb').read(262144)
rows={}
for name,manifest,wires,want in cases(raw):
    if name in rows:raise ValueError('duplicate case')
    rows[name]={'manifest':manifest,'wires_b64':[b64(w) for w in wires],'ack_b64':b64(want)}
# Add V2 explicit malformed cases whose wire semantics derive independently
# from exact opaque canonical small message, without new data sources.
body=b'\0\xffopaque\r\n\r\n'
wire=success_wire(body)
extra={
 'signed-length':wire.replace(b'Content-Length: ',b'Content-Length: +',1),
 'negative-length':wire.replace(b'Content-Length: ',b'Content-Length: -',1),
 'overflow-length':re.sub(rb'Content-Length: [0-9]+',b'Content-Length: 18446744073709551616',wire,count=1),
 'malformed-crlf':wire.replace(b'HTTP/1.1 200 OK\r\n',b'HTTP/1.1 200 OK\n',1),
 'status302':wire.replace(b'200 OK',b'302 Found',1),
 'status429':wire.replace(b'200 OK',b'429 Too Many Requests',1),
 'status500':wire.replace(b'200 OK',b'500 Server Error',1),
 'gzip':wire.replace(b'\r\nConnection:',b'\r\nContent-Encoding: gzip\r\nConnection:',1),
 'unknown-header':wire.replace(b'\r\nConnection:',b'\r\nX-Unknown: no\r\nConnection:',1),
 'colon-whitespace':wire.replace(b'Content-Length:',b'Content-Length :',1),
}
for name,w in extra.items():
    want=expected_ack([w])
    if want!=ack(2) or name in rows:raise ValueError(name)
    path=PATHS_SINGLE[0]
    rows[name]={'manifest':{'fixture_id':1,'paths':[path],'request_sha256':[sha(request_bytes(path))],
       'wire_sha256':[sha(w)],'wire_size':[len(w)],'ack_sha256':sha(want),'ack_size':16,'status':2},
       'wires_b64':[b64(w)],'ack_b64':b64(want)}
# Distinct fixture variants preserve exact same wire and expected outputs.
for name in ('fragment-one','fragment-mixed'):
    rows[name]=dict(rows['single'])
    rows[name]['fragments']=[1] if name=='fragment-one' else [1,3,7,4096]
    # For fragment-one runner must repeat the fragment schedule over the entire body.
# Explicit non-wire conditions use canonical valid source testament; separately
# administered and checked by actual independent runner. Do not score unexecuted.
for name in ('existing-regular','existing-hardlink','existing-symlink','existing-fifo','root-mode','slot-mode','root-symlink','slot-symlink','target-appearance','exact-postcheck-EEXIST','connection-refused','stall-EOF','prewrite','file-fsync','dir-fsync'):
    m=dict(rows['single']['manifest'])
    n={'manifest':m,'wires_b64':rows['single']['wires_b64'],'normal_ack_b64':rows['single']['ack_b64'],'nonwire_case':name}
    status=5 if name=='dir-fsync' else 2
    if name=='stall-EOF':n['expected_terminal']='UNKNOWN_TIMEOUT_NO_MUTATION';n['ack_b64']=None
    else:n['expected_terminal']=status;n['ack_b64']=b64(ack(status))
    if name.startswith('existing-') or name in ('root-mode','slot-mode','root-symlink','slot-symlink'):
        n['expected_connections']=0
    rows[name]=n
obj={'schema':'n1b-private-fixtures-v1','upstream_sha256':sha(raw),'rows':rows,
     'count':len(rows),'source_body_count':13}
out=json.dumps(obj,sort_keys=True,separators=(',',':')).encode()+b'\n'
if len(out)>16*1024*1024:raise ValueError('output cap')
sys.stdout.buffer.write(out)
