"""Offline T1200 feasibility only. Never an execution/live entry point."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import json,hashlib,math,struct
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from tree_handoff_flow import asset_observation,EXISTING_TIMERS
from test_equipment_enchant_live import refined_entry_proof
from skill_effects import SelfSkillEffects,skill_effects,reduce_skill_effects
from protocol import decode_update
from test_storage_expansion_recovery import interval_budget,compare_inventory
from datetime import datetime,timedelta
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
p=ROOT/'var/t1176-prepared02';r=read(p/'report.json');audit=read(p/'root-audit.json')
assert sha(p/'report.json')==audit['report_sha256']
assert sha(p/'packets.ndjson')==audit['raw_sha256']==r['raw_sha256']
states={q['step']:q['state'] for q in r['steps']}
entry=states['refined_recovered'];last=states['root_failed_current']
rows=[json.loads(x) for x in (p/'packets.ndjson').read_text().splitlines()]
proof=refined_entry_proof(rows,entry)
assert proof==r['refined_recovery_raw']
raw68=[q for q in rows if q['epoch']==804 and bytes.fromhex(q['data'])[0]==0x68]
assert len(raw68)==1
tail=[q for q in rows if entry['bridge_ms']<q['received_ms']<=last['bridge_ms']]
assert len(tail)==2 and [bytes.fromhex(q['data'])[0] for q in tail]==[0x45,0xbc]
effect=skill_effects(bytes.fromhex(tail[0]['data']))
start=entry['world']['skill_effects']
assert effect==dict(kind=3,entity=start['entity'],action=1,effects=[dict(skill=29,effect=14)])
end=reduce_skill_effects(SelfSkillEffects(804,start['entity'],((14,29),),(),True),effect,epoch=804).public()
bc=bytes.fromhex(tail[1]['data']);assert len(bc)==33 and bc[1]==3
assert list(struct.unpack_from('<14H',bc,2))==last['world']['player']['stats']==entry['world']['player']['stats']
assert int.from_bytes(bc[30:32],'little')==last['world']['player']['free_points']==entry['world']['player']['free_points']
w=deepcopy(entry['world']);w['player']['effects']=[];w['player']['budget']=bc[32];w['skill_effects']=end
assert w==last['world']
latest=deepcopy(entry['latest']);latest[0]['budget']=bc[32];assert latest==last['latest']
assert last['world']['player']['budget']==5 and not last['world']['player']['effects']
assert last['world']['inventory']==entry['world']['inventory']

def compare(old,fresh,elapsed):
    # Proposal in isolation, NOT a production acceptance hook. Caller must pin
    # old/raw sampling clock and establish real elapsed independently.
    assert type(elapsed) in (int,float) and math.isfinite(elapsed) and elapsed>=0
    assert fresh['epoch']>old['epoch'] and fresh['entry_generation']>old['entry_generation']
    assert old['world']['map']==fresh['world']['map']=='057'
    assert len(old['world']['pets'])==len(fresh['world']['pets'])==8
    # Fields deliberately absent from shared stable_assets need explicit guards.
    for k in ('budget','effects'):
        assert old['world']['player'][k]==fresh['world']['player'][k],k
    assert old['world']['skill_effects']['effects']==fresh['world']['skill_effects']['effects']
    assert old['world']['skill_effects']['known_absent']==fresh['world']['skill_effects']['known_absent']
    assert old['world']['skill_effects']['complete'] is fresh['world']['skill_effects']['complete'] is True
    assert fresh['latest'][0]['budget']==fresh['world']['player']['budget']
    a,b=deepcopy(old),deepcopy(fresh);timers=[];found=set()
    for group,inv in a['world']['inventory'].items():
        assert inv.keys()==b['world']['inventory'][group].keys()
        for slot,row in inv.items():
            new=b['world']['inventory'][group][slot]
            if (group,row['item']) not in EXISTING_TIMERS:continue
            assert all(type(v) is int for v in (row['duration'],new['duration']))
            assert 0<new['duration']<=row['duration'] and row['duration']-new['duration']<=elapsed+5
            assert {k:v for k,v in row.items() if k!='duration'}=={k:v for k,v in new.items() if k!='duration'}
            found.add((group,row['item']));timers.append(dict(group=group,slot=slot,item=row['item'],before=row['duration'],after=new['duration']))
            new['duration']=row['duration']
    assert len(timers)==9 and found==EXISTING_TIMERS
    # Only timer values/timestamps in comparison copies are normalized. All
    # original state/raw remains available; no MAX_SECONDS/global mutation.
    a['bridge_ms']=b['bridge_ms']=0
    result=asset_observation(a,a,b)
    return dict(timers=timers,other_assets=result)

base=deepcopy(last);fresh=deepcopy(last);fresh['epoch']+=3;fresh['entry_generation']+=1;fresh['bridge_ms']+=7200000
for group,inv in fresh['world']['inventory'].items():
    for row in inv.values():
        if (group,row['item']) in EXISTING_TIMERS:row['duration']-=3600 if group=='pocket' else 2
# These values are deliberately synthetic, never represented as an observed807.
checks=[]
def check(name,fn,reject=False):
    try:fn()
    except (AssertionError,ValueError,KeyError) as e:
        assert reject,(name,str(e));checks.append(dict(name=name,rejected=True,reason=str(e)))
    else:
        assert not reject,name;checks.append(dict(name=name,accepted=True))
original=json.dumps([base,fresh],sort_keys=True)
check('synthetic_7200_seconds_preserves_full_assets',lambda:compare(base,fresh,7200))
check('old_tree1800_cap_still_rejects',lambda:asset_observation(base,base,fresh),True)
for name,edit in [
 ('GP',lambda s:s['world']['player'].__setitem__('gold',0)),
 ('old876',lambda s:s['world']['inventory']['pocket']['15'].__setitem__('count',8)),
 ('old201',lambda s:s['world']['inventory']['pocket']['19'].__setitem__('option',4)),
 ('old8593',lambda s:s['world']['inventory']['pocket']['1'].__setitem__('count',92)),
 ('effects',lambda s:s['world']['player'].__setitem__('effects',[dict(kind=29,slot=14)])),
 ('budget',lambda s:s['world']['player'].__setitem__('budget',7)),
 ('pet_stats',lambda s:s['world']['pets']['1:0']['stats'].__setitem__(0,999)),
 ('unknown_timer',lambda s:s['world']['inventory']['pocket']['17'].__setitem__('duration',35999)),
 ('timer_increase',lambda s:s['world']['inventory']['pocket']['0'].__setitem__('duration',9999999)),
 ('timer_zero',lambda s:s['world']['inventory']['pocket']['0'].__setitem__('duration',0)),
 ('timer_overbound',lambda s:s['world']['inventory']['pocket']['0'].__setitem__('duration',base['world']['inventory']['pocket']['0']['duration']-7206)),
]:
    changed=deepcopy(fresh);edit(changed);check(name,lambda:compare(base,changed,7200),True)
assert original==json.dumps([base,fresh],sort_keys=True)
assert decode_update(bytes.fromhex('750102030400000000'))['budget'] is None
start=datetime.fromisoformat(r['observed_end_utc'])+timedelta(hours=2)
intervals=[dict(start=r['observed_start_utc'],end=r['observed_end_utc'],source='actual_prepared02'),dict(start=start.isoformat(),end=(start+timedelta(seconds=5)).isoformat(),source='synthetic_future_window')]
budget=interval_budget(intervals)
check('existing_clock_inventory_reuse_long_offline',lambda:compare_inventory(base['world']['inventory'],fresh['world']['inventory'],fresh_entry=True,budget=budget))
bad=deepcopy(fresh);bad['world']['inventory']['equipment']['1']['duration']-=100
check('equipped_online_decrease_cannot_spend_offline_gap',lambda:compare_inventory(base['world']['inventory'],bad['world']['inventory'],fresh_entry=True,budget=budget),True)
check('actual804_cached_tail_inventory_exact',lambda:compare_inventory(entry['world']['inventory'],last['world']['inventory'],fresh_entry=False))
out=dict(status='finite_offline_feasibility_checked_not_live_acceptance',original_status=r['status'],report_sha256=sha(p/'report.json'),raw_sha256=sha(p/'packets.ndjson'),root_audit_sha256=sha(p/'root-audit.json'),entry_epoch=804,entry_68_received_ms=raw68[0]['received_ms'],entry_snapshot_ms=entry['bridge_ms'],last_snapshot_ms=last['bridge_ms'],cached_tail_lag_seconds=(last['bridge_ms']-raw68[0]['received_ms'])/1000,tail_exact_world_and_latest=True,tail_budget=[7,5],synthetic_interval_budget=budget,timer_rows=compare(base,fresh,7200)['timers'],checks=checks,synthetic_future_not_observed=True,originals_unchanged=True,vital_rollback_resolved=False)
(ROOT/'var/t1200/check-result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(dict(status=out['status'],checks=len(checks),tail_lag=out['cached_tail_lag_seconds'])))
