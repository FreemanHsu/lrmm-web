from pathlib import Path
import hashlib,json,subprocess,time
root=Path.cwd();out=root/'var/t1210-default-0639b3f3';out.mkdir(exist_ok=False)
paths=sorted({p for d in ('gateway','web','tests','scripts','tools') for p in (root/d).rglob('*') if p.is_file() and p.suffix in ('.py','.js','.sh','.html','.css') and '__pycache__' not in p.parts}|{root/'assets-manifest.json'})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before={str(p.relative_to(root)):sha(p) for p in paths};(out/'sources-before.json').write_text(json.dumps(before,indent=2)+'\n')
start=time.monotonic()
with (out/'default.log').open('w') as log:r=subprocess.run(['sh','scripts/test.sh'],cwd=root,stdout=log,stderr=subprocess.STDOUT)
after={str(p.relative_to(root)):sha(p) for p in paths if p.is_file()}
report={'exit':r.returncode,'elapsed_seconds':time.monotonic()-start,'source_count':len(before),'sources_stable':before==after,'changed':[p for p,v in before.items() if after.get(p)!=v],'not_actual_game':True,'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'public_changes_uncommitted':False}
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
