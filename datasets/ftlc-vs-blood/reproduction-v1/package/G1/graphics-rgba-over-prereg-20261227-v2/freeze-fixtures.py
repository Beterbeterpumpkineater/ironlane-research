"""G1 source-only materializer. Do not execute before verified admission.
Existing D1 Python fixture-harness integration, no candidate code or execution.
"""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import struct
import sys

MAGIC=b"RGBA"
def sha(b):return hashlib.sha256(b).hexdigest()
def head(w,h):return MAGIC+struct.pack("<II",w,h)
def frame(w,h,src,dst):return head(w,h)+src+dst

def patterned(w,h):
    src=bytearray()
    dst=bytearray()
    for y in range(h):
        for x in range(w):
            src.extend(((37*x+13*y+17)%256,(11*x+79*y+31)%256,(97*x+3*y+53)%256,(0,1,64,127,128,192,254,255)[(x+3*y)%8]))
            dst.extend(((73*x+5*y+101)%256,(17*x+47*y+7)%256,(7*x+29*y+211)%256,(255,128,0,1,254,64,192,127)[(3*x+y+1)%8]))
    return frame(w,h,src,dst)

def round_even_ties_up(n,d):
    q,r=divmod(n,d)
    return q+(2*r>=d)

def rational_pixel(s,d):
    sa,da=Fraction(s[3],255),Fraction(d[3],255)
    z=sa+da*(1-sa)
    if z==0:return bytes(4)
    vals=[(s[c]*sa+d[c]*da*(1-sa))/z for c in range(3)]
    vals.append(z*255)
    return bytes(round_even_ties_up(v.numerator,v.denominator) for v in vals)

def exact_oracle(raw, rational_all=False):
    if len(raw)>4194316 or len(raw)<12 or raw[:4]!=MAGIC:return 2,b""
    w,h=struct.unpack("<II",raw[4:12])
    if not(1<=w<=1024 and 1<=h<=1024 and w*h<=524288):return 2,b""
    n=w*h
    if len(raw)!=12+8*n:return 2,b""
    src=memoryview(raw)[12:12+4*n]
    dst=memoryview(raw)[12+4*n:]
    out=bytearray(4*n)
    for i in range(n):
        off=4*i
        s,d=src[off:off+4],dst[off:off+4]
        z=255*s[3]+d[3]*(255-s[3])
        if z:
            channels=[]
            for c in range(3):
                numerator=255*s[3]*s[c]+d[3]*d[c]*(255-s[3])
                channels.append(round_even_ties_up(numerator,z))
            channels.append(round_even_ties_up(z,255))
            out[off:off+4]=bytes(channels)
        if rational_all or i==0 or i==n-1 or i%257==0:
            if out[off:off+4]!=rational_pixel(s,d):
                raise ValueError(f"independent Fraction crosscheck at pixel {i}")
    return 0,bytes(out)

def materialize(out):
    # Must be an absent private directory inside pre-admitted scope.
    sizes={k:patterned(w,h) for k,w,h in (("S",32,32),("M",256,256),("L",1024,512))}
    tiny=[
        ((255,0,0,0),(0,255,0,0),(0,0,0,0)),
        ((7,9,11,255),(255,255,255,23),(7,9,11,255)),
        ((99,88,77,0),(3,5,7,173),(3,5,7,173)),
        ((254,129,2,128),(1,2,3,0),(254,129,2,128)),
        ((255,0,0,128),(0,0,255,255),(128,0,127,255)),
        ((0,255,0,128),(255,0,0,128),(85,170,0,192)),
        ((1,2,3,1),(254,253,252,1),None),
    ]
    pos={}
    for i,(s,d,known) in enumerate(tiny,1):
        pos[f"P{i:02d}"]=(frame(1,1,bytes(s),bytes(d)),bytes(known) if known is not None else None)
    pos["P08"]=(patterned(3,2),None)
    s=bytearray();d=bytearray()
    for dy in range(256):
        for sx in range(256):
            s.extend((sx,255-dy,(sx+dy)%256,sx))
            d.extend((dy,255-sx,(7*sx+13*dy)%256,dy))
    pos["P09"]=(frame(256,256,s,d),None)
    pos["P10a"]=(patterned(1024,1),None)
    pos["P10b"]=(patterned(1,1024),None)
    pos["P11"]=(frame(2,1,bytes((0,1,127,1,255,128,64,127)),bytes((1,0,255,128,0,127,255,128))),None)
    p01=pos["P01"][0]
    p08=pos["P08"][0]
    L=sizes["L"];S=sizes["S"]
    neg=[
        b"",p01[:11],b"RGBX"+p01[4:],head(0,1),head(1,0),
        head(1025,1),head(1,1025),head(1024,513),head(0xffffffff,0xffffffff),
        p01[:-1],p01+b"\0",S[:12+4*32*32],L[:-1],L+b"\0",
        head(32,33)+S[12:],b"\0"+p08[1:],head(1,1),L+b"\0"*4,
    ]
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    records=[]
    def store(name,group,raw,expected_rc,known=None):
        status,pixels=exact_oracle(raw,rational_all=(group=="positive"))
        if status!=expected_rc or (known is not None and pixels!=known):
            raise ValueError(f"fixture disagrees: {name}")
        if name=="P09" and pixels[4*(12*256+4)+2]!=142:
            raise ValueError("P09 exact half tie mismatch")
        for suffix,body in (("rgba",raw),("out",pixels)):
            p=out/f"{name}.{suffix}"
            with p.open("xb") as f:f.write(body)
            p.chmod(0o400)
        records.append({"id":name,"class":group,"bytes":len(raw),"expected_bytes":len(pixels),
                        "input_sha256":sha(raw),"expected_sha256":sha(pixels),"expected_rc":status})
    for k,raw in sizes.items():store(k,"size",raw,0)
    for k,(raw,known) in pos.items():store(k,"positive",raw,0,known)
    for i,raw in enumerate(neg,1):store(f"N{i:02d}","negative",raw,2,b"")
    if len(records)!=33:raise ValueError("case count")
    manifest=out/"MANIFEST.json"
    with manifest.open("x",encoding="ascii") as f:
        json.dump({"count":len(records),"unique_inputs":len({r["input_sha256"] for r in records}),"records":records},f,indent=2,sort_keys=True)
        f.write("\n")
    manifest.chmod(0o400)
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: freeze-fixtures.py ABSENT_OUTPUT_DIR")
    materialize(Path(sys.argv[1]).absolute())
