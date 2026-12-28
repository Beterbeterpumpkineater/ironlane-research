"""Private D1 standalone replay fixture closure check. Read-only, no generator/build/run."""
import hashlib,json,os,pathlib,stat,sys
ROOT=pathlib.Path(__file__).resolve().parent; PIN="7b50be4a85b4eb2d63c24d99c126a0c7e9bb248dd546a1f4acbc3a40cca9ec95"
def ck(x,m):
 if not x:raise ValueError(m)
def digest(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def main(d):
 d=pathlib.Path(d).absolute();ck(d.resolve(strict=True)==d and d.is_dir(),"private fixture directory")
 m=ROOT/"expected/MANIFEST.json";ck(digest(m)==PIN,"exact historical manifest")
 observed=d/"MANIFEST.json";ck(observed.is_file() and not observed.is_symlink() and digest(observed)==PIN,"new generated manifest not exact")
 x=json.loads(m.read_text());records=x["records"];ck(x["count"]==len(records)==119 and len({r["id"] for r in records})==119,"manifest count")
 roster={"MANIFEST.json"};size=0
 for r in records:
  ck(r["id"] in ("S","M","L") or r["id"].startswith(("P","N","legacy-")),"case id")
  for ext,k,l in (("csv","input_sha256","bytes"),("out","expected_sha256","expected_bytes")):
   name=r["id"]+"."+ext;ck("/" not in name and "\\" not in name and name not in roster,"invalid case name");roster.add(name);p=d/name;s=p.lstat()
   ck(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==r[l] and stat.S_IMODE(s.st_mode)==0o400 and digest(p)==r[k],"fixture exact bytes/type/mode")
   size+=s.st_size
 ck({p.name for p in d.iterdir()}==roster and len(roster)==239,"fixture roster")
 print(json.dumps({"status":"EXACT_GENERATED_D1_FIXTURE_MATCH_ONLY","cases":119,"files":239,"logical_fixture_bytes":size,"manifest_sha256":PIN,"candidate_invocations":0},sort_keys=True))
if __name__=="__main__":
 if len(sys.argv)!=2:raise SystemExit("usage: verify_generated.py EXACT_PRIVATE_GENERATED_FIXTURE_DIR")
 main(sys.argv[1])
