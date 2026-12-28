"""Independent source-only wire serializer and frame oracle. No import of
production programs. No listener, subprocess, reads or writes on import.
Materialization must use separately approved exact pinned AST fixture extraction."""
import struct, re, json, hashlib
BODY_CAP=65536
TOTAL_CAP=1048576
COUNT_CAP=17
ACK_CAP=1048656
REQUEST_CAP=256
HEAD_CAP=8192
PATHS_FULL=('/api/cursor/start',)+tuple(f'/api/cursor/c{o}' for o in range(200,2507,200))
PATHS_SINGLE=PATHS_FULL[:1]
PATHS_BOUNDARY=tuple(f'/api/cursor/test-{i:02}' for i in range(17))
def request_bytes(path):
    if path not in PATHS_FULL+PATHS_BOUNDARY: raise ValueError('path')
    b=f'GET {path} HTTP/1.1\r\nHost: 127.0.0.1:39117\r\nAccept: application/json\r\nConnection: close\r\n\r\n'.encode('ascii')
    if len(b)>REQUEST_CAP: raise ValueError('request')
    return b
def success_wire(body):
    if len(body)>BODY_CAP: raise ValueError('body')
    return b'HTTP/1.1 200 OK\r\nContent-Length: '+str(len(body)).encode()+b'\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n'+body
def parse_wire(wire):
    """Independent whole-wire semantic oracle. Inputs exactly received through EOF;
    deadline, transport and receiver observations remain harness responsibilities."""
    head,sep,body=wire.partition(b'\r\n\r\n')
    if not sep or len(head)+4>HEAD_CAP or len(body)>BODY_CAP: raise ValueError('framing')
    lines=head.split(b'\r\n')
    if len(lines)!=4 or lines[0]!=b'HTTP/1.1 200 OK': raise ValueError('status')
    fields={}
    for line in lines[1:]:
        m=re.fullmatch(rb'([A-Za-z-]+): ([\x20-\x7e]+)',line)
        if not m: raise ValueError('header syntax')
        key,val=m[1].lower(),m[2]
        if key in fields: raise ValueError('duplicate')
        fields[key]=val
    if fields.keys()!={b'content-length',b'connection',b'content-type'}: raise ValueError('header set')
    n=fields[b'content-length']
    if not re.fullmatch(rb'(?:0|[1-9][0-9]{0,4})',n): raise ValueError('length')
    if int(n)!=len(body) or fields[b'connection']!=b'close' or fields[b'content-type']!=b'application/json':raise ValueError('validation')
    return body
def bundle(bodies):
    if not 1<=len(bodies)<=COUNT_CAP or any(len(x)>BODY_CAP for x in bodies) or sum(map(len,bodies))>TOTAL_CAP: raise ValueError('bounds')
    b=b'N1BNDL01'+struct.pack('<I',len(bodies))+b''.join(struct.pack('<I',len(x))+x for x in bodies)
    if len(b)>ACK_CAP: raise ValueError('bundle cap')
    return b
def cmd(fixture,slot):
    if not 1<=fixture<=255 or slot not in (0,1):raise ValueError('id')
    return b'N1CMD001'+bytes((fixture,slot,0,0))
def ack(status,payload=b''):
    if status not in (0,2,5) or (status!=0 and payload) or (status==0 and not payload) or len(payload)>ACK_CAP: raise ValueError('ack')
    return b'N1ACK001'+bytes((status,0,0,0))+struct.pack('<I',len(payload))+payload
def expected_ack(wires):
    try:return ack(0,bundle([parse_wire(w) for w in wires]))
    except ValueError:return ack(2)
def opaque_vectors():
    """Only generator functions; invocation requires materialization approval."""
    good=success_wire(b'\x00\xff\x80not JSON\r\n\r\n')
    h,b=good.split(b'\r\n\r\n',1)
    return {
      'opaque-valid':good,
      'extra-byte':good+b'X',
      'short-body':good[:-1],
      'missing-length':re.sub(rb'Content-Length: [0-9]+\r\n',b'',good,count=1),
      'duplicate-length':good.replace(b'\r\nContent-Type:',b'\r\nContent-Length: '+str(len(b)).encode()+b'\r\nContent-Type:',1),
      'leading-zero':good.replace(b'Content-Length: ',b'Content-Length: 0',1),
      'wrong-status':good.replace(b'200 OK',b'206 Partial Content',1),
      'bad-media':good.replace(b'application/json',b'text/html',1),
      'folded':good.replace(b'Content-Type: ',b' Content-Type: ',1),
      'chunked':good.replace(b'\r\nConnection:',b'\r\nTransfer-Encoding: chunked\r\nConnection:',1),
      'mixed-case-reordered':b'HTTP/1.1 200 OK\r\ncoNNection: close\r\nCONTENT-type: application/json\r\ncontent-Length: '+str(len(b)).encode()+b'\r\n\r\n'+b
    }
