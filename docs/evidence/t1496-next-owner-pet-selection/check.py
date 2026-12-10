"""Finite source selection check; no transport/config/credentials or live calls."""
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'gateway'))
from skill_family_profiles import original_profile
from self_effect_profiles import profile,CONFIGURATION_SHA256
files=['docs/FEATURES.md','docs/CONTRACTS.md','docs/CURRENT.md','var/t1465/REVIEW.md',
 'docs/tasks/T692-skill-family.md','docs/evidence/t692-skill-family.json',
 'docs/evidence/t697-current-config-02.json','gateway/skill_family_profiles.py','gateway/self_effect_profiles.py',
 'var/t1466/REVIEW.md','var/t1466/source-evidence.json','docs/tasks/T1468-owner-pet-positive-contract.md',
 'gateway/owner_pet_positive_intent.py','gateway/owner_pet_positive_session.py','gateway/standalone.py','gateway/client.py',
 'web/owner-pet-positive-ui.js','tests/browser/test_self_effect_family_live.py','var/t1477-cast01/report.json',
 'docs/tasks/T1027-control-groups-contract.md','docs/tasks/T1030-member-groups.md',
 'docs/evidence/t1027-control-groups/source-pins.json','web/member-selection-ui.js','web/gameplay-ui.js','gateway/gameplay.py']
pins={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}
assert pins['docs/evidence/t697-current-config-02.json']==CONFIGURATION_SHA256
cfg=json.loads((ROOT/'docs/evidence/t697-current-config-02.json').read_text())
p=original_profile(7,5);assert profile(7,5)=={'skill':7,'level':5,'target':'self','mp_cost':50,'effect':5,'cooldown_ms':7000,'duration_ms':6500}
row=[7,5,50,8,0,50,6500,7000,7,0,1,5,0,8,*b't1111110',8,*b't1111110',1,1]
assert len(row)==33 and [r for r in cfg['rows'] if r[:2]==[7,5]]==[row]
assert p.target_class[1+2]=='1' and p.pk_target_class[1+2]=='1'
r=json.loads((ROOT/'var/t1477-cast01/report.json').read_text())
s=r['actual_dispatch_before'];w=s['world'];assert w['skills_snapshot_complete'] is True
skill=[v for v in w['skills'] if v['skill']==7];assert skill==[{'skill':7,'level':5,'allocated_sp':50}]
pet=w['pets']['0:0'];assert (pet['resource'],pet['level'],pet['storage'],pet['slot'])==(543,200,0,0)
result={'status':'bounded_candidate_dependencies_verified_not_live_permission','recommended':'owner_skill7_level5_to_existing_own_active_pet',
 'current_configuration_source':{'sha256':CONFIGURATION_SHA256,'row':row,'scope':'existing trusted T697 historical current query; not a new SQL or server-memory check'},
 'original_profile':p.configuration(),'historical_sample':{'source':'var/t1477-cast01/report.json','epoch':s['epoch'],'map':s['map'],'character':w['player']['name'],'skill':skill[0],'owner_mp':w['player']['stats'][11],
 'active0':{'resource':pet['resource'],'level':pet['level'],'slot':pet['slot']},'not_fresh_authorization':True},
 'source_sha256':pins,'checks':['T697 exact SHA','unique complete33-field 7lv5 row','existing trusted profile exact','normal and PK relation2 allowed','actual880 complete learned7lv5','actual880 existing active543'],
 'unknown':['new target path not implemented','next fresh identity/positions/MP','pet current effect/expiry/benefit','new live result/recovery','original Windows visual']}
(OUT/'evidence.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps({'status':result['status'],'checks':result['checks'],'profile':profile(7,5)},indent=2))
