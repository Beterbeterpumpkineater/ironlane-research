"""Pure schedule and bounded framing verifier source; no process/socket/file actions.
Real supervised runner remains HOLD pending independent review and admission."""
import random,struct,hashlib
from oracle_source import ACK_CAP
TOOLS=('blood','ftlc','gcc','clang')
SEED=202612271
def schedule():
    r=random.Random(SEED)
    rows=[]
    for size in ('single','full'):
        for phase in ('cold','resident'):
            for rnd in range(15):
                order=list(TOOLS);r.shuffle(order)
                for i,tool in enumerate(order):rows.append((size,phase,rnd,i,tool))
    if len(rows)!=240 or len(set(rows))!=240:raise ValueError('schedule')
    return rows
def verify_ack(actual:bytes,expected:bytes):
    if len(actual)<16 or len(actual)>16+ACK_CAP:raise ValueError('ack bounds')
    magic,status,r0,r1,r2,n=struct.unpack('<8sBBBBI',actual[:16])
    if magic!=b'N1ACK001' or status not in (0,2,5) or r0 or r1 or r2 or n!=len(actual)-16 or (status and n) or (not status and not n):
        raise ValueError('ack grammar')
    if actual!=expected:raise ValueError('byte mismatch')
    return len(actual),hashlib.sha256(actual).hexdigest()
