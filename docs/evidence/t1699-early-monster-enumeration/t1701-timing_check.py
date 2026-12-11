from pathlib import Path
import ast,json,sys
R=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from test_pet_heal_live import complete
from fireball_prerequisite_growth import current_target
r=json.loads((R/'var/t1699-growth01/report.json').read_text());rows=[json.loads(v)for v in(R/'var/t1699-growth01/packets.ndjson').read_text().splitlines()if v.strip()]
f,l=[v['state']for v in r['root_asset_checks']]
source=ast.parse((R/'var/t1699/growth_root.py').read_text());func=next(n for n in source.body if isinstance(n,ast.FunctionDef)and n.name=='current_growth_targets')
def require(ok,message):
 if not ok:raise AssertionError(message)
ns=dict(complete=complete,require=require);exec(compile(ast.Module(body=[func],type_ignores=[]),'actual_current_targets','exec'),ns)
try:ns['current_growth_targets'](f)
except AssertionError as e:assert str(e)==r['failure']['message']
else:raise AssertionError('Fresh empty should reject')
current=ns['current_growth_targets'](l);assert len(current)==3
visibility=[q for q in rows if q['data'].startswith(('6a','6c'))]
assert len(visibility)==14 and all(f['bridge_ms']<q['received_ms']<l['bridge_ms']for q in visibility)
result=dict(status='actual_snapshot_target_timing_reproduced',fresh_entity_count=0,failed_snapshot_entity_count=14,live197_keys=[v['entity']['key']for v in current],first_entity_after_fresh_ms=visibility[0]['received_ms']-f['bridge_ms'],last_initial_entity_after_fresh_ms=visibility[-1]['received_ms']-f['bridge_ms'],snapshot_gap_ms=l['bridge_ms']-f['bridge_ms'],failure_before_planning_hint=True,does_not_prove_future_candidate=True)
(R/'var/t1701/timing.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
