"""Finite synthetic fresh deltas over real839; AST-only CROSS functions, no wrapper import."""
import ast,json,hashlib,sys
from copy import deepcopy
from math import isfinite
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1339'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from tree_handoff_flow import asset_observation as protected_assets
from test_self_effect_family_live import EXISTING_TIMERS
from test_storage_expansion_recovery import interval_budget,compare_inventory,utc_seconds
import test_equipment_enchant_live as flow
from enchant_profiles import enchant_capabilities,enchant_capability
checks=[]
def check(name,ok):
 assert ok,name
 checks.append(name)
def reject(name,fn):
 try:fn()
 except AssertionError:checks.append(name)
 else:raise AssertionError(name+' accepted')
source=(ROOT/'var/t1201_cross_entry.py').read_text();tree=ast.parse(source)
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'require','number','unique','raw_anchor','compare_fresh'}]
e=dict(globals());exec(compile(ast.Module(body=nodes,type_ignores=[]),'selected_pure_CROSS','exec'),e)
r=json.loads((ROOT/'var/t1318-prepared01/report.json').read_text());last=e['unique'](r,'refined_before_close');entry=e['unique'](r,'refined_recovered')
raw=ROOT/'var/t1318-prepared01/packets.ndjson';anchor=e['raw_anchor'](r,raw,entry,'refined_recovery_raw')
check('actual839 unique raw68 bound to complete original entry',entry['epoch']==last['epoch']==839 and anchor<=entry['bridge_ms']<=last['bridge_ms'])
check('five actual old201 options2/4/8/16/32 and GP4149072335',[(last['world']['inventory']['pocket'][str(s)]['option'],last['world']['inventory']['pocket'][str(s)]['option_level']) for s in (19,20,21,22,23)]==[(2,1),(4,1),(8,1),(16,1),(32,1)] and last['world']['player']['gold']==4149072335)
fresh=deepcopy(last);fresh['epoch']=900;fresh['entry_generation']=1;fresh['world']['skill_effects']['epoch']=900
# Synthetic future observation only, not new entry proof, authentication, or operation permission.
kw=dict(anchor_68_received_ms=anchor,historical_intervals=[dict(start=r['observed_start_utc'],end=r['observed_end_utc'],source='actual880_envelope')],current_start=dict(utc='2026-12-11T00:00:00+00:00',monotonic_ms=0),current_fresh=dict(utc='2026-12-11T00:00:01+00:00',monotonic_ms=1000))
def compare(s):return e['compare_fresh'](last,entry,s,**kw)
proof=compare(fresh);check('unchanged synthetic fresh assets accepted without persistence claim',proof['original_snapshots_modified'] is False and proof['vital_rollback_resolved'] is False and proof['selected_sql_verified'] is False)
for slot in (19,20,21,22,23):
 bad=deepcopy(fresh);bad['world']['inventory']['pocket'][str(slot)]['option']=64
 reject('old201 full record slot'+str(slot)+' changed',lambda b=bad:compare(b))
bad=deepcopy(fresh);bad['world']['player']['gold']-=1
reject('unreceipted GP debit',lambda:compare(bad))
bad=deepcopy(fresh);bad['world']['player']['budget']-=1
reject('owner budget change',lambda:compare(bad))
bad=deepcopy(fresh);bad['world']['inventory']['pocket']['0']['duration']=1
reject('timer decline outside observed online bound',lambda:compare(bad))
bad=deepcopy(fresh);bad['world']['player']['stats'][10]-=1;bad['world']['player']['hp']-=1
reject('owner HP rollback',lambda:compare(bad))
bad=deepcopy(fresh);pet=bad['world']['pets']['1:0'];record=bytearray.fromhex(pet['record_hex']);record[92]^=1;pet['record_hex']=record.hex();pet['raw_hash']=hashlib.sha256(record).hexdigest()
reject('nonlocal pet raw92 change even with updated hash',lambda:compare(bad))
caps=dict(enchant_capability=enchant_capability(),enchant_capabilities=enchant_capabilities())
check('current full9 capability accepted',flow._refined_capability(caps,flow.WISDOM_PROFILE['profile_id'])==flow.WISDOM_PROFILE)
for name,change in [('eight',lambda c:c['enchant_capabilities']['profiles'].pop()),('duplicate',lambda c:c['enchant_capabilities']['profiles'].__setitem__(8,c['enchant_capabilities']['profiles'][7])),('boolean level',lambda c:c['enchant_capabilities']['profiles'][8].__setitem__('option_level',True))]:
 bad=deepcopy(caps);change(bad)
 reject('881 capability '+name,lambda b=bad:flow._refined_capability(b,flow.WISDOM_PROFILE['profile_id']))
check('actual last/entry untouched',last==e['unique'](json.loads((ROOT/'var/t1318-prepared01/report.json').read_text()),'refined_before_close') and entry==e['unique'](json.loads((ROOT/'var/t1318-prepared01/report.json').read_text()),'refined_recovered'))
result=dict(status='passed',count=len(checks),checks=checks,raw68_received_ms=anchor,scope='Real839 anchor plus explicitly synthetic fresh deltas; no synthetic authentication/entry/operation proof',cross_sha256=hashlib.sha256(source.encode()).hexdigest())
(OUT/'fresh-probe.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
