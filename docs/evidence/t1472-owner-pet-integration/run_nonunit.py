from pathlib import Path
import subprocess,hashlib,json,datetime
R=Path('/Users/jun/Repos/lrmm-web');D=R/'var/t1472-default-nonunit02';D.mkdir()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def pins():
 names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','--','gateway','web','tests','tools','scripts','assets-manifest.json'],cwd=R,text=True).splitlines()
 return {n:hashlib.sha256((R/n).read_bytes()).hexdigest() for n in sorted(set(names)) if (R/n).is_file()}
def head():return subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
s=dict(head=head(),started_utc=now(),source_sha256=pins(),command=['sh','var/t1472/default-nonunit.sh'])
(D/'start.json').write_text(json.dumps(s,indent=2)+'\n')
with (D/'default.log').open('wb')as f:r=subprocess.run(s['command'],cwd=R,stdout=f,stderr=subprocess.STDOUT)
p=pins();o=dict(exit_code=r.returncode,ended_utc=now(),head_stable=head()==s['head'],source_hashes_stable=p==s['source_sha256'],source_count=len(p),log_sha256=hashlib.sha256((D/'default.log').read_bytes()).hexdigest())
(D/'result.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o));raise SystemExit(0 if r.returncode==0 and o['head_stable'] and o['source_hashes_stable'] else 1)
