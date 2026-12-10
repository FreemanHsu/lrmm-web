"""Bounded source/config/history check plus explicitly synthetic pure intents."""
from pathlib import Path
import hashlib,json,struct,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'gateway'))
from skill_allocation import SkillAllocationIntent
import skill_allocation_profiles as ap
import self_effect_profiles as ep
from skill_family_profiles import original_profile,effect_slot_available
from self_evasion_intent import SelfEffect
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(ROOT/'docs/evidence/t412-skill-allocation-configuration-01.json')==ap.CONFIGURATION_SHA256
assert sha(ROOT/ep.CONFIGURATION_EVIDENCE)==ep.CONFIGURATION_SHA256
config=json.loads((ROOT/'docs/evidence/t412-skill-allocation-configuration-01.json').read_text())
profiles=config['configuration']['supported_profiles'];assert ap.profile(7) in (list(profiles.values())if isinstance(profiles,dict)else profiles)
assert ap.profile(7)==dict(skill=7,max_level=5,thresholds=[5,12,22,35,50])
p=ep.profile(7,1);assert p==dict(skill=7,level=1,target='self',mp_cost=10,effect=5,cooldown_ms=3000,duration_ms=3300)
c=json.loads((ROOT/ep.CONFIGURATION_EVIDENCE).read_text());row=[r for r in c['rows']if r[0]==7 and r[1]==1];assert len(row)==1 and row[0][:8]==[7,1,10,8,0,5,3300,3000]and row[0][-2:]==[1,1]
r=json.loads((ROOT/'var/t1422-learning01/report.json').read_text());s=next(v['state']for v in r['steps']if v['step']=='recovered');w=s['world']
assert [v for v in w['skills']if v['skill']==7]==[dict(skill=7,level=0,allocated_sp=0)]and w['skill_points']==8 and w['player']['stats'][11]==15
intent=SkillAllocationIntent('synthetic7',7,5,dict(level=0,allocated_sp=0,skill_points=8),ap.profile(7),sequence=0)
assert intent.payload.hex()=='480100070500'and intent.preview==dict(level=1,allocated_sp=5,spent=5,remaining=3)
intent.observe(bytes.fromhex('460300'),sequence=1)
intent.observe(bytes.fromhex('470001070105000000000000'),sequence=2)
assert intent.public()['status']=='confirmed'
def cast():return SelfEffect('synthetic7',22,0,mp=15,cost=10,effect=5,max_mp=15,skill=7,level=1)
x=cast();x.observe_stats({11:5},1);x.observe_alarm(dict(caster_kind=3,target_kind=3,target_id=22,raw_result=1,skill=7),2);assert x.public()['status']=='pending'
x.observe_effect(dict(kind=3,entity=22,action=0,effects=[dict(skill=7,effect=5)]),3);assert x.public()['status']=='confirmed'
y=cast();y.observe_alarm(dict(caster_kind=3,target_kind=3,target_id=22,raw_result=0,skill=7),1);assert y.public()['status']=='unconfirmed'
assert not effect_slot_available(original_profile(7,1),dict(complete=True,effects=[dict(skill=18,effect=5)]))
assert ep.profile(7,0)is None
out=dict(status='bounded_offline_conditions_verified',actual_game_action=False,history_epoch=s['epoch'],history_report_sha256=sha(ROOT/'var/t1422-learning01/report.json'),skill7_before=dict(level=0,allocated_sp=0,available_sp=8,mp=15),allocation_preview=intent.preview,cast_profile=p,synthetic_allocation=intent.public(),synthetic_cast=x.public(),unknown_alarm_status=y.public()['status'],historical_config_only=True,current_fresh_still_required=True)
(ROOT/'var/t1430/check-result.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:out[k]for k in ('status','history_epoch','allocation_preview','cast_profile')},indent=2))
