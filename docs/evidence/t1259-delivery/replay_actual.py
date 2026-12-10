"""Read-only replay of archived T1255, no transport/root wrapper imports."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser')]
import _paths
import ast,gzip,hashlib,json,tarfile
from copy import deepcopy
import synergy_upgrade_assets as helper
P=ROOT/'docs/evidence/t1255-blessed-synergy-actual01'
r=json.loads(gzip.decompress((P/'actual/report.json.gz').read_bytes()))
rows=[json.loads(line) for line in gzip.decompress((P/'actual/packets.ndjson.gz').read_bytes()).splitlines()]
steps={v['step']:v['state'] for v in r['steps']}
source=(ROOT/'tests/browser/synergy_upgrade_assets.py').read_bytes()
with tarfile.open(P/'execution-sources.tar.gz') as t:
 old=t.extractfile('tests/browser/synergy_upgrade_assets.py').read()
assert hashlib.sha256(old).hexdigest()==r['source_sha256']['tests/browser/synergy_upgrade_assets.py']
assert r['status']=='failed'
protected=('_owner_segment','_bd','_normalize','synergy_selection','synergy_equipment_proof','synergy_upgrade_proof')
def functions(b):
 s=b.decode();return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
a,b=functions(old),functions(source)
assert all(a[n]==b[n] for n in protected)
initial=steps['synergy_fresh'];records=r['synergy_upgrade_receipts'];previous=records[-1]['after']
saved=deepcopy((r,rows));checks=[]
for name in ('synergy_recovered','root_failed_current'):
 state=steps[name]
 try:
  proof=helper.synergy_asset_observation(initial,previous,state,records,rows,material_item=1027)
  changes=[x for p in proof['observations'] for x in p['timers']]
  assert len(changes)==9
  checks.append(dict(step=name,passed=True,changes=changes,timer_origin=proof.get('timer_origin')))
 except AssertionError as e:
  checks.append(dict(step=name,passed=False,error=str(e)))
assert (r,rows)==saved
out=dict(synthetic=False,actual_server_actions=False,original_report_status=r['status'],
 source_count=len(r['source_sha256']),original_helper_sha256=hashlib.sha256(old).hexdigest(),
 candidate_helper_sha256=hashlib.sha256(source).hexdigest(),unchanged_protected_functions=list(protected),
 original_sha256={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ('actual/report.json.gz','actual/packets.ndjson.gz','execution-sources.tar.gz')},
 checks=checks,input_unchanged=True)
print(json.dumps(out,ensure_ascii=False,indent=2))
raise SystemExit(0 if all(c['passed'] for c in checks) else 1)
