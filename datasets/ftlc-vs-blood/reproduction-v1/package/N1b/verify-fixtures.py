"""Read-only verification of regenerated exact historical N1b synthetic fixture JSON."""
import hashlib,json,pathlib,stat,sys
ROOT=pathlib.Path(__file__).resolve().parent
PIN="c81ebd6a8d80c60fd87d03399f94f1ea44bb6e8d5f900db0cb168e13ab69fd90";SIZE=5212898
def ck(v,m):
 if not v:raise ValueError(m)
def main(p):
 p=pathlib.Path(p).absolute();s=p.lstat();ck(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==SIZE,"fixture owner path/type/size")
 raw=p.read_bytes();ck(len(raw)==SIZE and hashlib.sha256(raw).hexdigest()==PIN,"exact fixture byte digest")
 x=json.loads(raw);m=json.loads((ROOT/"expected/FIXTURE-METADATA.json").read_text())
 ck(x["schema"]=="n1b-private-fixtures-v1" and x["count"]==len(x["rows"])==46 and x["source_body_count"]==13 and x["upstream_sha256"]==m["upstream_sha256"],"fixture scope")
 derived={k:{f:v for f,v in r.items() if f not in ("wires_b64","ack_b64","normal_ack_b64")} for k,r in x["rows"].items()};ck(derived==m["rows"],"manifest/golden mismatch")
 print(json.dumps({"state":"EXACT_N1B_REGENERATED_FIXTURE_MATCH_ONLY","count":46,"source_body_count":13,"bytes":SIZE,"sha256":PIN,"candidate_invocations":0,"listener_launched":False},sort_keys=True))
if __name__=="__main__":
 if len(sys.argv)!=2:raise SystemExit("usage: verify-fixtures.py EXACT_PRIVATE_FIXTURES_JSON")
 main(sys.argv[1])
