"""Source only isolated raw fixture server. No listener on import. Never call on host
network. Independent harness preflight must authenticate effective namespace and cgroup."""
import socket, time, hashlib, pathlib
from oracle_source import request_bytes, REQUEST_CAP
PORT=39117
def check_private_lo():
    # Additional check, not substitute for independently verified namespace identity.
    if {line.split(':')[0].strip() for line in pathlib.Path('/proc/net/dev').read_text().splitlines() if ':' in line}!={'lo'}:
        raise RuntimeError('not private loopback')
    if len(pathlib.Path('/proc/net/route').read_text().splitlines())!=1:raise RuntimeError('route')
def serve_exact(plan,deadline,ready_callback=None):
    """One accepted connection per planned path. Caller owns deadline and exact
    independent transcript; no real external traffic or credentials.
    Plan tuples (path,wire,fragment_sizes). No arbitrary path supported."""
    check_private_lo()
    if not 1<=len(plan)<=17:raise ValueError('scope')
    receipt=[]
    def remaining():
        r=deadline-time.monotonic()
        if r<=0:raise TimeoutError('absolute deadline')
        return r
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        server.bind(('127.0.0.1',PORT));server.listen(1)
        if ready_callback:ready_callback()
        for path,wire,parts in plan:
            expected=request_bytes(path)
            # Server cap includes malformed test wire beyond normal candidate caps.
            if len(wire)>8192+65536+1024:raise ValueError('wire cap')
            server.settimeout(remaining())
            c,peer=server.accept()
            with c:
                if peer[0]!='127.0.0.1':raise ValueError('peer')
                buf=bytearray()
                while len(buf)<len(expected):
                    c.settimeout(remaining())
                    p=c.recv(min(4096,len(expected)-len(buf)))
                    if not p:raise ValueError('request EOF')
                    buf.extend(p)
                    if len(buf)>REQUEST_CAP:raise ValueError('request cap')
                if bytes(buf)!=expected:raise ValueError('unexpected request')
                # Detect buffered surplus without introducing variable sleep.
                c.setblocking(False)
                try:
                    if c.recv(1,socket.MSG_PEEK):raise ValueError('request surplus')
                except BlockingIOError:pass
                c.setblocking(True)
                at=0;partial=False
                try:
                    for n in parts:
                        if n<=0 or n>4096:raise ValueError('fragment')
                        if at>=len(wire):break
                        c.settimeout(remaining());part=wire[at:at+n];c.sendall(part);at+=len(part)
                    while at<len(wire):
                        c.settimeout(remaining());part=wire[at:at+4096];c.sendall(part);at+=len(part)
                    c.shutdown(socket.SHUT_WR)
                except (BrokenPipeError,ConnectionResetError):
                    # Refusing client may close on first invalid byte; prefix evidence retained.
                    partial=True
                receipt.append({'path':path,'request_sha256':hashlib.sha256(buf).hexdigest(),
                    'wire_sha256':hashlib.sha256(wire).hexdigest(),'intended_wire_bytes':len(wire),
                    'acknowledged_sendall_prefix_bytes':at,'partial':partial})
    return receipt
