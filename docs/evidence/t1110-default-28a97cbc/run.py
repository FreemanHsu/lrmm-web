from pathlib import Path
import datetime,hashlib,json,re,subprocess,time
root=Path.cwd();out=root/'var/t1110-default'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'],text=True).strip()
files=subprocess.check_output(['git','ls-files','-z'],text=True).split('\0')
files=[p for p in files if p and Path(p).suffix in ('.py','.js','.html','.css','.sh') and p.split('/')[0] in ('gateway','web','tests','scripts','tools')]
before={'source_commit':head,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':{p:sha(root/p) for p in files}}
assert not (out/'before.json').exists();(out/'before.json').write_text(json.dumps(before,indent=2)+'\n')
started=time.monotonic()
with (out/'default-01.log').open('w') as f:result=subprocess.run(['sh','scripts/test.sh'],stdout=f,stderr=subprocess.STDOUT)
log=(out/'default-01.log').read_text()
report={'source_commit':head,'exit_code':result.returncode,'source_files':len(files),'source_mismatches':[p for p,h in before['files'].items() if not (root/p).is_file() or sha(root/p)!=h],'python_runs':re.findall(r'Ran (\d+) tests in ([0-9.]+)s',log),'python_skipped':re.findall(r'OK \(skipped=(\d+)\)',log),'elapsed_seconds':time.monotonic()-started,'log_sha256':sha(out/'default-01.log'),'ended_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(out/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
raise SystemExit(result.returncode or bool(report['source_mismatches']))
