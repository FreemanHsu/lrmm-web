"""Read-only archived evidence/AST checks; no wrapper imports or external runtime calls."""
import ast,hashlib,json,tarfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1339'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads((ROOT/p).read_text())
t=ast.parse((ROOT/'var/t1337_root_runner.py').read_text())
pins=next(ast.literal_eval(n.value)for n in t.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='PINS'for v in n.targets))
assert len(pins)==12 and all(sha(ROOT/p)==h for p,h in pins.items())
leases={p:read(p)['status']for p in pins if p.endswith('-lease.json')};assert set(leases.values())=={'released'}
old=ROOT/'var/t1320/t1318_root_runner.py.reviewed'
with tarfile.open(ROOT/'docs/evidence/t1318-prepared01/execution-sources.tar.gz')as archive:
 members=[m for m in archive.getmembers()if m.name=='var/t1318_root_runner.py'];assert len(members)==1
 assert archive.extractfile(members[0]).read()==old.read_bytes()
# Exact AST equality for ownership/recovery/normal-close functions that must remain unchanged.
a=ast.parse(old.read_text());b=t
unchanged=['json_equal','tail_floor','anchor','state','close','npc300_boundary']
for name in unchanged:
 aa=[n for n in ast.walk(a)if isinstance(n,ast.FunctionDef)and n.name==name]
 bb=[n for n in ast.walk(b)if isinstance(n,ast.FunctionDef)and n.name==name]
 assert len(aa)==len(bb)==1 and ast.dump(aa[0])==ast.dump(bb[0]),name
actual=read('var/t1318-prepared01/report.json');independent=read('docs/evidence/t1326-actual-review/audit.json')
assert independent['status']=='independent880_acquire_prepared_verified'
assert independent['input_sha256']['var/t1318-prepared01/report.json']==pins['var/t1318-prepared01/report.json']
last=next(x['state']for x in actual['steps']if x['step']=='refined_before_close')
assert last['epoch']==839
raw=[json.loads(x)for x in (ROOT/'var/t1318-prepared01/packets.ndjson').read_text().splitlines()]
assert len(raw)==57 and not [x for x in raw if x['received_ms']>last['bridge_ms']]
config=read('docs/evidence/t1331-current-configuration01/t1331-current-configuration01.json')
assert sorted(x[0]for x in config['rows'])==[201,881,5910] and all(len(x)==54 and x[-5:]==[1,1,3,1,6]for x in config['rows'])
for key in ('complete','configuration_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged'):assert config[key]is True
before=read('var/t1325-selected-save01-offline-after.json');after=read('var/t1331-current-configuration01-offline-after.json')
keys=('mode','epoch','retry','phase','ready','connected','world','pending','transport','latest')
assert all(before[k]==after[k]for k in keys) and after['epoch']==840 and after['transport']['last_close']['epoch']==839
old_deploy=read('var/t1318-deployment01.json');startup=read('var/t1318-startup01.json')
assert old_deploy['source_commit']=='615cd5506c62fc20ca9cc2223725e6ee030e1195'
for k in ('source_commit','source_sha256','manifest_sha256','assets'):assert old_deploy[k]==startup[k]
changes=subprocess.check_output(['git','diff','--name-status',old_deploy['source_commit'],'HEAD','--','gateway'],cwd=ROOT,text=True).splitlines()
assert set(changes)=={'M\tgateway/enchant_profiles.py','M\tgateway/enchant_purchase_profiles.py'}
for suffix in ('root_runner','preflight','deploy'):
 assert (OUT/f't1337_{suffix}.py.reviewed').read_bytes()==(ROOT/f'var/t1337_{suffix}.py').read_bytes()
result=dict(status='passed',scope='local archives and AST/Git only; no process inventory or runtime verification',source_commit_at_review=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),pins=pins,leases=leases,unchanged_ownership_AST=unchanged,archived_predecessor_wrapper_sha256=sha(old),actual_epoch=839,raw_rows=57,tail_rows=0,previous_offline_epoch=840,old_loaded_backend=old_deploy['source_commit'],backend_changes=changes,old_backend_files=len(old_deploy['source_sha256']),old_cache_files=len(old_deploy['assets']),old_http_files=len(old_deploy['http_sha256']))
(OUT/'evidence-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
