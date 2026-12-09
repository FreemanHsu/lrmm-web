from pathlib import Path
import json,hashlib,datetime,subprocess
R=Path.cwd()
assert not (R/'var/t1033-subset-actual02').exists()
# Repeat all read-only process, backend/cache/HTTP and fresh offline checks.
p=R/'var/t1033_subset_live.py'
exec(Path('/private/tmp/t1033_prepare_actual02.py').read_text().split('now=datetime.datetime.now')[0])
now=datetime.datetime.now(datetime.timezone.utc)
rp=R/'var/t1033-runtime02.json';lp=R/'var/t1033-root-lease02.json';ap=R/'var/t1033-args02.json'
r=m.read(rp);l=m.read(lp);a=m.read(ap)
assert l['status']=='active' and l['script_sha256']==sha(p)
for src in (rp,lp,ap,R/'var/t1033-root-lease02-active.json'):
 dst=src.with_name(src.stem+'-initial'+src.suffix);assert not dst.exists();dst.write_bytes(src.read_bytes())
r['attested_at_utc']=now.isoformat();r['offline_state']=fresh
rp.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
l.update(runtime_sha256=sha(rp),refreshed_before_execution_at_utc=now.isoformat(),expires_at_utc=(now+datetime.timedelta(minutes=10)).isoformat())
lp.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n');(R/'var/t1033-root-lease02-active.json').write_bytes(lp.read_bytes())
a[a.index('--runtime-sha256')+1]=sha(rp);a[a.index('--lease-sha256')+1]=sha(lp)
ap.write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n')
with (R/'var/t1033-execution02.log').open('w') as log:
 result=subprocess.run(a,stdout=log,stderr=subprocess.STDOUT)
print('T1033 finite process exit',result.returncode)
raise SystemExit(result.returncode)
