"""Read-only T1039 load audit; output only /private/tmp/t1039-loading-review.json."""
import sys,json,hashlib,importlib.util
from pathlib import Path
from copy import deepcopy
from collections import Counter
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from owner_weaken_assets import check,origin_bytes
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from entry import map_entry
from gameplay import inventory_entry

def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
oldp=ROOT/'var/t1039-moving-actual03';newp=ROOT/'var/t1039-loading01'
oldr=read(oldp/'report.json');r=read(newp/'report.json');old=next(v['state']for v in oldr['steps']if v['step']=='failed_current');ss={v['step']:v['state']for v in r['steps']};fresh=ss['fresh_entry'];final=ss['final_assets']
oldrows=[json.loads(v)for v in (oldp/'packets.ndjson').read_bytes().splitlines()];rows=[json.loads(v)for v in (newp/'packets.ndjson').read_bytes().splitlines()]
assert sha(oldp/'packets.ndjson')==oldr['raw_sha256']and sha(newp/'packets.ndjson')==r['raw_sha256']
assert r['status']=='observed_normal_entry_and_close'and r['zero_business_intents']and not r['errors']and r['source_hashes_stable']
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert r['requests'][1]['body']['slot']==0 and r['requests'][1]['body']['name']=='arlen1707'
assert all(v['epoch']==724 for v in rows)and all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
archive=ROOT/'docs/evidence/t1033-subset-actual03/execution-script.py';assert sha(archive)=='2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1'
spec=importlib.util.spec_from_file_location('auth_load_review',archive);auth=importlib.util.module_from_spec(spec);spec.loader.exec_module(auth)
stored=r['authentication_boundaries'][0];proof=auth.auth_boundary(ss['login_gateway'],ss['login_roster'],r['requests'][:1],stored['events'])
assert proof==stored and proof['manager_rejections']==1 and proof['context']==dict(epoch=724,retry=1,last_close=dict(epoch=723,complete=True,roles=['login','manager']))
old68=next(v for v in oldrows if v['data'].startswith('68'));new68=next(v for v in rows if v['data'].startswith('68'))
assert inventory_entry(bytes.fromhex(old68['data']))==old['world']['inventory']
assert inventory_entry(bytes.fromhex(new68['data']))==fresh['world']['inventory']==final['world']['inventory']
raw_source_elapsed=(new68['received_ms']-old68['received_ms'])/1000
try:check(old,old,fresh,prepared=True,skill=9)
except AssertionError as error:original_failure=str(error)
else:raise AssertionError('Expected preserved last-snapshot clock failure')
assert original_failure=='Unexpected item duration change'
# Source-time correction is detached audit metadata only, retaining final state/vitals.
clock_reference=deepcopy(old);clock_reference['bridge_ms']=old68['received_ms']
assert clock_reference['bridge_ms']<old['bridge_ms']<fresh['bridge_ms']
for key,p in old['world']['pets'].items():
 before=origin_bytes(p);after=origin_bytes(fresh['world']['pets'][key]);diff={i for i in range(120)if before[i]!=after[i]}
 allowed=set(range(37,45))if key in('0:1','0:2')else {82,83,104,105,106,107,110,111,112,113,116,117,118,119}if key=='0:0'else set()
 assert diff<=allowed,(key,diff)
 assert int.from_bytes(after[37:45],'little')==int(p['experience']),key+' loaded XP differs from actual03 final'
 if key=='0:0':assert int.from_bytes(after[82:84],'little')==p['stats'][10]==13036
for s in(fresh,final):
 assert s['world']['player']['experience']==old['world']['player']['experience']=='1965490030347400'
 assert {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1}
 assert s['world']['skill_operation']==dict(old['world']['skill_operation'],prior_session=True)
# Keep exact raw XP differences in primary result; comparison-copy only removes known persisted XP-byte change.
def growth_copy(state):
 n=deepcopy(state)
 for key in('0:1','0:2'):
  p=n['world']['pets'][key];wire=bytearray(origin_bytes(p));wire[37:45]=origin_bytes(old['world']['pets'][key])[37:45]
  p['record_hex']=p['origin']['record_hex']=wire.hex();p['raw_hash']=p['origin']['raw_hash']=hashlib.sha256(wire).hexdigest()
 return n
configured={0x43,0x42,0x44,0x45,0x46,0x47,0x49,0x4a,0x53,0x66,0x67,0x68,0x6a,0x6b,0x6c,0x6d,0x6e,0x70,0x71,0x75,0x76,0x77,0x78,0x7b,0x7c,0x85,0x86,0x87,0x8a,0x8b,0x8e,0x8f,0x91,0x95,0x99,0x9a,0x9c,0xa3,0xa4,0xa7,0xb0,0xb6,0xb8,0xbc,0xbd,0xbe,0xc2,0xc4,0xf8,0xfc}
reviews=[];previous=old;raw_diff={}
for label in('fresh_entry','final_assets'):
 s=ss[label];wire=[v for v in rows if v['received_ms']<=s['bridge_ms']];counts=Counter(bytes.fromhex(v['data'])[0]for v in wire)
 assert counts[0x46]==2 and len({(v['received_ms'],v['data'])for v in wire if v['data'].startswith('46')})==1;counts[0x46]=1
 assert all(counts[op]==s['packet_counts'].get('zone:receive:'+str(op),0)for op in configured)
 other={k:v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')and int(k.split(':')[-1])not in configured};assert other=={'zone:receive:101':1,'zone:receive:206':1}
 entries=[(i,v)for i,v in enumerate(wire)if v['data'].startswith('66')];assert len(entries)==1;start,entry=entries[0]
 owner=map_entry(bytes.fromhex(entry['data']),entry['received_ms'])['player'];owner.update(hp=owner['stats'][10],max_hp=owner['stats'][12]);life=PetLifecycle(724)
 for i,v in enumerate(wire):
  if i<start:continue
  b=bytes.fromhex(v['data']);op=b[0]
  if op==0x67 or op in(0xbc,0xbd,0xb6,0xb8)and b[1]<3:life.apply(b,724,i)
  assert not(op in(0xbc,0xbd,0xb6,0xb8)and b[1]==3),'Unexpected owner change during zero-business loading'
 assert len(life.snapshot()['records'])==8 and _rows(life.snapshot()['records'])==s['world']['pets']
 assert all(s['world']['player'].get(k)==v for k,v in owner.items())
 assert all(origin_bytes(p)==origin_bytes(fresh['world']['pets'][k])for k,p in s['world']['pets'].items())
 original=check(clock_reference,previous,s,prepared=True,skill=9)
 assert {x['path']for x in original['protected_differences']}=={'/active_origin_stable/0:1','/active_origin_stable/0:2'}
 adjusted=check(clock_reference,growth_copy(previous)if previous['epoch']==724 else previous,growth_copy(s),prepared=True,skill=9)
 assert adjusted['safe']and not adjusted['protected_differences']
 # No vitals are normalized in either check. Cross-entry declines stay explicit/unaccepted.
 if label=='fresh_entry':
  expected={'cross_entry_pet_equipment_seconds','0:1:cross_entry_vitals_requires_root_review','0:2:cross_entry_vitals_requires_root_review'}
  assert set(adjusted['requires_root_review'])==expected
  assert [(v['actor'],v['index'],v['before'],v['after'])for v in adjusted['vitals']]==[('0:1',11,788,712),('0:2',11,788,712)]
 else:assert set(adjusted['requires_root_review'])=={'cross_entry_pet_equipment_seconds'}
 reviews.append(dict(step=label,all_original66_67_sources_match=True,captured_counters_close=True,uncaptured_counts=other,clock_corrected_original_check=original,raw_xp_comparison_copy_check=adjusted,full_vitals_save_verified=False))
 previous=s
# Raw loading sources independently contain restored protected values; elapsed durations only on known fields.
pet_origins=[]
for key,p in fresh['world']['pets'].items():
 oldraw=origin_bytes(old['world']['pets'][key]);newraw=origin_bytes(p)
 pet_origins.append(dict(actor=key,resource=p['resource'],old_sha256=hashlib.sha256(oldraw).hexdigest(),loaded_sha256=hashlib.sha256(newraw).hexdigest(),changed_offsets=[i for i in range(120)if oldraw[i]!=newraw[i]],loaded_experience=p['experience'],old_final_hp_mp=old['world']['pets'][key]['stats'][10:12],loaded_hp_mp=p['stats'][10:12],last_hp_mp=final['world']['pets'][key]['stats'][10:12]))
assert not any(bytes.fromhex(v['data'])[0]in(0x99,0x98,0xb6,0xb8,0xbe,0x85,0x8e,0x8f,0xa4,0x7b,0x7c)for v in rows)
end=r['terminal_state'];assert all(r[k]for k in('ended_offline','normal_close_verified','exact_close_verified'))
assert end['epoch']==725 and end['retry']==1 and end['phase']=='offline'and end['mode']=='standalone'and not end['connected']and not end['ready']and end['world']is None and end['pending']is None and end['latest']==[]
assert end['transport']['last_close']==dict(epoch=724,complete=True,roles=['login','manager','zone'])and end['transport']['zone_connections']==0 and not end['transport']['handoffs']
release=read(newp/'root-release.json');assert release['status']=='released_exact_offline'and release['fresh']['epoch']==725 and release['initial_root_assertion_failure']
out=dict(status='protected_loaded_values_match_vitals_regression_unaccepted',report_sha256=sha(newp/'report.json'),packets_sha256=sha(newp/'packets.ndjson'),authentication=dict(rejected_epoch=723,entry_epoch=724,offline_epoch=725,manager_rejections=1),zero_business=True,original_check_failure=original_failure,timer_source=dict(old68_ms=old68['received_ms'],new68_ms=new68['received_ms'],elapsed_seconds=raw_source_elapsed,last_snapshot_gap_seconds=(fresh['bridge_ms']-old['bridge_ms'])/1000,source_time_audit_copy_only=True),pet_origins=pet_origins,reviews=reviews,protected_loaded_values_verified=True,all_vitals_save_verified=False,db_or_atomic_save_verified=False,root_release_correction=release['initial_root_assertion_failure'])
Path('/private/tmp/t1039-loading-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status=out['status'],entry_epoch=724,offline_epoch=725,protected_loaded_values_verified=True,all_vitals_save_verified=False,timer_source_seconds=raw_source_elapsed,pet_mp_regression='active1/2:788->712; final731'),ensure_ascii=False))
