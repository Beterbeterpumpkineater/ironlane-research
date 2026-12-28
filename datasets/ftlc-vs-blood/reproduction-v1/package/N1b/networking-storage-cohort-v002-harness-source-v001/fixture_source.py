"""Source only. Pure fixture generator; nothing runs on import.
Independent verifier must inspect selected upstream AST before approved materialization.
Original test source MIT: Abomination81/magic-scraper 8206d57c63ef3b7e45a15d1e35d990f7049a76a2.
"""
import ast, hashlib, json
from oracle_source import (PATHS_FULL, PATHS_SINGLE, PATHS_BOUNDARY, success_wire,
                           request_bytes, expected_ack, opaque_vectors)
UPSTREAM_TEST_SHA='8b633b0c1001b87a2d0856d2b40d67149f2c36b733797c4f2cf0ad00e84b8d50'
def digest(x):return hashlib.sha256(x).hexdigest()
def public_bodies(pinned_source:bytes):
    if digest(pinned_source)!=UPSTREAM_TEST_SHA:raise ValueError('exact upstream input pin')
    tree=ast.parse(pinned_source)
    handler=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='do_GET')
    rows=next(n for n in handler.body if isinstance(n,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='rows' for v in n.targets))
    body=next(n for n in handler.body if isinstance(n,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='body' for v in n.targets))
    cursor=next(n for n in ast.walk(handler) if isinstance(n,ast.Assign) and any(isinstance(v,ast.Subscript) and isinstance(v.value,ast.Name) and v.value.id=='body' and isinstance(v.slice,ast.Constant) and v.slice.value=='next_cursor' for v in n.targets))
    # Exact original expressions only, as prior pin; disable imports and arbitrary builtins.
    # This is not a generic untrusted AST execution sandbox.
    code=compile(ast.Module(body=[rows,body,cursor],type_ignores=[]),'<pinned upstream fixture expressions>','exec')
    out=[]
    for offset in range(0,2507,200):
        ns={'__builtins__':{'range':range,'min':min,'max':max,'str':str,'int':int,'len':len},
            'offset':offset,'limit':200,'total':2507,'state':{'changed':False,'large':False},
            'q':{'category':'a'},'next_offset':offset+200}
        exec(code,ns)
        out.append(json.dumps(ns['body'],ensure_ascii=False,separators=(',',':')).encode('utf-8'))
    if len(out)!=13 or sum(map(len,out))>1048576:raise ValueError('unexpected fixture scope')
    return out
def cases(pinned_source):
    bodies=public_bodies(pinned_source)
    full=[success_wire(b) for b in bodies]
    cap=[success_wire(bytes([i])*65536) for i in range(16)]
    result={
       'full':(2,PATHS_FULL,full,0),
       'single':(1,PATHS_SINGLE,full[:1],0),
       'max-cumulative':(3,PATHS_BOUNDARY[:16],cap,0),
       'cumulative-plus-one':(4,PATHS_BOUNDARY,cap+[success_wire(b'Z')],2),
       'zero-length':(1,PATHS_SINGLE,[success_wire(b'')],0),
    }
    for name,wire in opaque_vectors().items():
        result[name]=(1,PATHS_SINGLE,[wire],0 if name in ('opaque-valid','mixed-case-reordered') else 2)
    result.update({
      'fail-second':(2,PATHS_FULL[:2],[full[0],b'HTTP/1.1 500 Error\r\nContent-Length: 0\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n'],2),
      'header-over-cap':(1,PATHS_SINGLE,[b'HTTP/1.1 200 OK\r\nContent-Length: 0\r\nX-Padding: '+b'A'*8192+b'\r\n\r\n'],2),
      'body-over-cap':(1,PATHS_SINGLE,[b'HTTP/1.1 200 OK\r\nContent-Length: 65537\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n'+b'A'*65537],2),
    })
    for name,(fid,paths,wires,status) in result.items():
        ack=expected_ack(wires)
        if ack[8]!=status:raise ValueError('independent expectation mismatch '+name)
        yield name,{'fixture_id':fid,'paths':list(paths),'request_sha256':[digest(request_bytes(p)) for p in paths],
          'wire_sha256':[digest(w) for w in wires],'wire_size':list(map(len,wires)),'ack_sha256':digest(ack),
          'ack_size':len(ack),'status':status},wires,ack
