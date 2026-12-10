"""Offline actual snapshot + original pure seed method; no wrapper or I/O APIs."""
import ast,base64,copy,hashlib,importlib.util,json,math
from pathlib import Path
from types import SimpleNamespace
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1416'
def require(v,m):
 if not v:raise AssertionError(m)
def function(path,name):
 t=ast.parse((R/path).read_text());return next(n for n in ast.walk(t) if isinstance(n,ast.FunctionDef) and n.name==name)
def compile_fn(n,env):exec(compile(ast.fix_missing_locations(ast.Module(body=[n],type_ignores=[])),'actual-pure-source','exec'),env);return env[n.name]
r=json.loads((R/'var/t1411-prepare_pets01/report.json').read_text());snap=lambda name:next(q['state']for q in r['steps']if q['step']==name)
actual=snap('pet1_before');before=snap('pet0_before');candidate=snap('pet0_candidate')
assert r['failure']=={'type':'AssertionError','message':'Complete native party motion fields required'} and r['normal_close_verified'] is True
assert [q['path']for q in r['requests']].count('/api/pets/summon')==1
assert r['lifecycle_proofs'][0]['receipt']['status']=='confirmed'
original=compile_fn(function('tests/browser/test_map113_live.py','party_motion'),{'require':require})
try:original(actual)
except AssertionError as e:original_failure=str(e)
else:raise AssertionError('Original failure not reproduced')
assert original_failure==r['failure']['message']
(O/'original-failure.log').write_text(original_failure+'\n')
# Bind exact actual 8F receive time to the production seed method's returned row.
rows=[json.loads(l) for l in (R/'var/t1411-prepare_pets01/packets.ndjson').read_text().splitlines() if l]
wire=[q for q in rows if q['epoch']==actual['epoch'] and q['data'].startswith('8f')]
assert len(wire)==1 and wire[0]['data']=='8f0000e6880000e6880000e6880000'
seed=compile_fn(function('gateway/owner_pet_session.py','_owner_pet_seed'),{})
pet=actual['world']['pets']['0:0'];motion=next(q for q in actual['latest'] if q['slot']==1)
owner=copy.deepcopy(before['latest'][0]);fake=SimpleNamespace(latest={0:owner},world=copy.deepcopy(before['world']),pending=None,motion_proof=True,motion_attack_tainted=False)
record={'generation':pet['generation'],'projection':{'view':pet}}
assert seed(fake,1,record,wire[0]['received_ms'],False)==motion
# Load only the new pure proposal (no external loader/transports).
env={};exec(compile((O/'stationarity_scope.py').read_text(),'pure-proposal','exec'),env);check=env['party_motion']
compile_fn(function('tests/browser/test_pet_heal_live.py','complete'),env)
env.update(base64=base64,GATES={});cur=compile_fn(function('tests/browser/test_map113_live.py','current'),env)
for s in (before,candidate,actual,snap('root_failed_current')):
 unchanged=copy.deepcopy(s);cur(s,{'057':None},'arlen1707');assert s==unchanged
cases={
 'missing_deadline':lambda s:s['latest'][1].pop('deadline'),
 'unknown_source':lambda s:s['latest'][1].update(position_source='unknown'),
 'owner_projection':lambda s:s['latest'][1].update(position_source='owner_projection'),
 'invalid_position':lambda s:s['latest'][1].update(position_valid=False),
 'requires_resync':lambda s:s['latest'][1].update(position_requires_resync=True),
 'stale_generation':lambda s:s['latest'][1].update(generation=8),
 'wrong_active_slot':lambda s:s['latest'][1].update(active_slot=1),
 'nonzero_revision_with_none':lambda s:s['latest'][1].update(motion_revision=1),
 'bool_revision':lambda s:s['latest'][1].update(motion_revision=False),
 'different_cell':lambda s:s['latest'][1].update(cell=[95,107],target=[95,107]),
 'owner_moving':lambda s:s['latest'][0].update(target=[95,107]),
 'wrong_budget':lambda s:s['latest'][1].update(budget=4),
 'delayed_seed':lambda s:s['latest'][1].update(delay_ms=1),
 'future_seed':lambda s:s['latest'][1].update(received_ms=s['bridge_ms']+1),
 'owner_none_deadline':lambda s:s['latest'][0].update(deadline=None),
 'pending':lambda s:s.update(pending={}),
 'combat':lambda s:s['world']['combat'].update(target='4:1'),
}
for name,mutate in cases.items():
 s=copy.deepcopy(actual);mutate(s)
 try:cur(s,{'057':None},'arlen1707')
 except AssertionError:pass
 else:raise AssertionError('Bad state accepted: '+name)
# The ordinary int-deadline branch remains byte-for-byte in the copied function,
# and actual pre-summon state still passes both original and new checks.
original(before)
source_paths=['gateway/owner_pet_session.py','tests/unit/test_owner_pet_session.py','tests/browser/test_pet_leaf_collection_live.py','tests/browser/test_map113_live.py','var/t1411_web.py','var/t1411-prepare_pets01/report.json','var/t1411-prepare_pets01/packets.ndjson']
result={'status':'offline_actual_snapshot_reproduction_and_pure_proposal_passed','actual_epoch':862,'actual_summons':1,'actual_raw8f':wire[0],'original_assertion':original_failure,'production_seed_exact_matches_actual':True,'actual_snapshots_passed':['pet0_before','pet0_candidate','pet1_before','root_failed_current'],'bad_state_rejections':list(cases),'source_sha256':{p:hashlib.sha256((R/p).read_bytes()).hexdigest()for p in source_paths},'limits':['not a full actual audit','no new game or native run','no authorization to replay first summon','no product or wrapper change']}
(O/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
