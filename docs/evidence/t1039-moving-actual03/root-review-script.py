"""Offline actual03 audit; reads frozen evidence, writes only /private/tmp output."""
import sys,json,hashlib,struct
from pathlib import Path
from copy import deepcopy
from collections import Counter
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from owner_weaken_assets import check,origin_bytes
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from entry import map_entry,entity_entry
from skill_cast import skill_alarm
from test_owner_weaken_live import cast_receipt,cast_intent,moving_target_stamp
P=ROOT/'var/t1039-moving-actual03';raw=(P/'packets.ndjson').read_bytes();r=json.loads((P/'report.json').read_text());ss={v['step']:v['state']for v in r['steps']}
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
assert r['root_script_sha256']=='8b32b0472500e34656b634d3dac5ac9f238f5c25e5eab87f3dcef9ec29949f18'
assert hashlib.sha256((ROOT/'docs/evidence/t1039-auth-stops/execution-script-next.py').read_bytes()).hexdigest()==r['root_script_sha256']
for name in ('tests/browser/test_owner_weaken_live.py','tests/browser/owner_weaken_assets.py','gateway/pet_lifecycle.py','gateway/pet_view.py','gateway/entry.py','gateway/owner_pet_session.py'):
 assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==r['source_sha256'][name],name
assert r['status']=='stopped_requires_root_review' and r['failure']['message']=='Other raw stat update requires root review'
assert not r['errors'] and r['source_hashes_stable'] and not r.get('cleanup_error') and not r.get('final_check_error')
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/skill/owner-weaken','/api/logout']
assert all(q['http_status']==200 for q in r['requests']) and r['attempted']==['cast']
fresh=ss['fresh_entry'];before=ss['moving_target_before_confirm'];result=ss['cast_result'];final=ss['failed_current'];epoch=before['epoch'];body=r['requests'][2]['body'];intent={k:v for k,v in body.items()if k!='request_id'}
assert epoch==721 and r['zero_post_cancels']==['weaken-preview']
assert cast_intent(before,9,moving_target=True)==intent
assert moving_target_stamp(before,intent)==r['moving_target_selected_preimage']==r['moving_target_confirmed_preimage']
owner=before['latest'][0];target=before['world']['entities'][body['target']['key']]
assert owner['slot']==0 and owner['cell']==owner['target']==[47,168] and owner['position_valid']
assert target['cell']==[44,168] and target['target']==[48,169] and target['motion_revision']==body['expected']['target_motion_revision']==1
rows=[json.loads(l)for l in raw.splitlines()];assert all(v['epoch']==epoch for v in rows)
assert all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
cut=lambda s:[v for v in rows if v['received_ms']<=s['bridge_ms']]
castrows=[v for v in cut(result)if v['received_ms']>before['bridge_ms']]
proof=cast_receipt(result,body,body['request_id'],castrows,9);assert proof==r['moving_target_outcome']['cast_proof'] and proof['exact_initial_debit']
alarms=[skill_alarm(bytes.fromhex(v['data']))for v in rows if bytes.fromhex(v['data'])[0]==0x99]
assert len(alarms)==1 and alarms[0]==dict(caster_kind=3,target_kind=4,target_id=9,raw_result=1,skill=9)
assert all(s['packet_counts'].get('zone:send:152')==1 for s in (result,final,r['terminal_state']))
allowed_sends={'zone:send:100':1,'zone:send:105':1,'zone:send:152':1}
assert {k:v for k,v in final['packet_counts'].items()if k.startswith('zone:send:')}==allowed_sends
assert not any(v['received_ms']>final['bridge_ms']for v in rows),'Captured changes after final snapshot need separate review'
post=[v for v in cut(final)if v['received_ms']>before['bridge_ms']]
deaths=[v for v in post if bytes.fromhex(v['data'])[0]==0x6e]
assert len(deaths)==1 and deaths[0]['data']=='6e0980012ea90000000000'
t=result['world']['entities']['4:9'];assert all(t[k]==body['target'][k]for k in body['target']) and t['status']==1 and t['hp']==0
# Confirm post-death removal rather than treating its absence at final as a fresh target.
removals=[v for v in post if bytes.fromhex(v['data'])[0]==0x6d and (int.from_bytes(bytes.fromhex(v['data'])[1:3],'little')>>13)==4 and ((int.from_bytes(bytes.fromhex(v['data'])[1:3],'little')>>3)&1023)==9]
assert len(removals)==1 and removals[0]['received_ms']>deaths[0]['received_ms'] and '4:9'not in final['world']['entities']
for v in post:
 b=bytes.fromhex(v['data'])
 if b[0]in(0x6a,0x6b,0x6c):assert entity_entry(b)['key']!='4:9','Target reused after cast'
assert not any(bytes.fromhex(v['data'])[0]in(0xb8,0x7b,0x7c,0x9a,0x95,0xbe,0x85,0x8e,0x8f,0x90,0x91,0xa4,0x53)for v in rows)
# Full owner raw66 + subsequent BD/B6 and all eight raw67 PetLifecycle replay.
audits=[];vital_ledger=[];growth=[]
for label in ('fresh_entry','before_cast','moving_target_before_confirm','cast_result','failed_current'):
 s=ss[label];wire=cut(s);counts=Counter(bytes.fromhex(v['data'])[0]for v in wire)
 assert counts[0x46]==2 and len({(v['received_ms'],v['data'])for v in wire if bytes.fromhex(v['data'])[0]==0x46})==1
 counts[0x46]=1 # two configured capture paths, same received event/body
 configured={0x53,0x66,0x67,0x8e,0x8f,0xa4,0xa3,0x44,0x46,0x6a,0x6b,0x6c,0x6d,0x6e,0x78,0xa7,0xb0,0x68,0x70,0x71,0x75,0x76,0x77,0x7b,0x7c,0x85,0x86,0x87,0x8a,0x8b,0x91,0xb6,0xb8,0xbc,0xbd,0xbe,0xc2,0xf8,0xfc,0xc4,0x9c,0x99,0x9a,0x95,0x43,0x42,0x45,0x47,0x49,0x4a}
 assert all(counts[op]==s['packet_counts'].get('zone:receive:'+str(op),0)for op in configured),label+' configured RX counters'
 unrecorded={k:v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')and int(k.split(':')[-1])not in configured}
 assert set(unrecorded)<=set('zone:receive:'+str(op)for op in(0x65,0xce,0x5f,0x92)),unrecorded
 entries=[(i,v)for i,v in enumerate(wire)if bytes.fromhex(v['data'])[0]==0x66];assert len(entries)==1
 start,entry=entries[0];p=deepcopy(map_entry(bytes.fromhex(entry['data']),entry['received_ms'])['player']);p.update(hp=p['stats'][10],max_hp=p['stats'][12]);life=PetLifecycle(epoch)
 for i,v in enumerate(wire):
  if i<start:continue # actual66 resets initial speculative/pre-entry BC projections
  b=bytes.fromhex(v['data']);op=b[0]
  if op==0x67 or op in(0xbc,0xbd,0xb6,0xb8)and b[1]<3:life.apply(b,epoch,i)
  if op==0xbd and b[1]==3:
   assert len(b)==5 and b[2]==11
   p['stats'][11]=int.from_bytes(b[3:5],'little')
  if op==0xb6 and b[1]==3:
   assert len(b)==10;p['experience']=str(int.from_bytes(b[2:10],'little'))
  if op in(0xbc,0xb8)and b[1]==3:raise AssertionError('Unexpected owner full stat/level update')
 assert _rows(life.snapshot()['records'])==s['world']['pets'],label+' full pet replay'
 assert not life.snapshot()['retired']
 assert all(s['world']['player'].get(k)==v for k,v in p.items()),label+' full original owner fields'
 assert all(origin_bytes(fresh['world']['pets'][k])==origin_bytes(s['world']['pets'][k])for k in fresh['world']['pets'])
 # All live deltas need raw values first. Normalize only proven XP/HP/MP in detached copy.
 n=deepcopy(s)
 for key in ['owner']+list(n['world']['pets']):
  old=fresh['world']['player']if key=='owner'else fresh['world']['pets'][key]
  cur=n['world']['player']if key=='owner'else n['world']['pets'][key]
  assert all(cur['stats'][i]==old['stats'][i]for i in range(14)if i not in(10,11))
  cur['experience']=old['experience'];cur['stats'][10:12]=old['stats'][10:12];cur['hp']=old['hp']
 a=check(fresh,fresh,n,prepared=True,skill=9,cast=label in('cast_result','failed_current'))
 assert a['safe']and not a['protected_differences']and not a['requires_root_review'],(label,a)
 audits.append(dict(step=label,configured_rx_counters_closed=True,uncaptured_opcode_counts=unrecorded,full_eight_pet_replay=True,full_owner66_replay=True,protected_asset_check=a))
# Explicit bounded vitality chains: only ownerMP debit, all other changes increases.
actors={3:deepcopy(fresh['world']['player']),**{p['slot']:deepcopy(p)for p in fresh['world']['pets'].values()if p['storage']==0}}
for v in rows:
 if not fresh['bridge_ms']<v['received_ms']<=final['bridge_ms']:continue
 b=bytes.fromhex(v['data'])
 if b[0]==0xbd:
  assert len(b)==5 and b[1]in actors and b[2]in(10,11)
  actor,index=b[1:3];old=actors[actor]['stats'][index];value=int.from_bytes(b[3:5],'little')
  assert 0<=value<=actors[actor]['stats'][index+2]
  if value<old:assert actor==3 and index==11 and old==915 and value==875
  actors[actor]['stats'][index]=value;vital_ledger.append(dict(actor=actor,index=index,before=old,after=value,data=b.hex(),received_ms=v['received_ms']))
 elif b[0]==0xb6:
  assert len(b)==10 and b[1]in actors
  actor=b[1];old=actors[actor]['experience'];value=str(int.from_bytes(b[2:10],'little'));assert int(old)<int(value)<int(actors[actor]['next_experience'])
  actors[actor]['experience']=value;growth.append(dict(actor=actor,before=old,after=value,delta=int(value)-int(old),data=b.hex()))
assert len([v for v in vital_ledger if v['after']<v['before']])==1
assert {v['actor']for v in growth}=={1,2,3}and len(growth)==3
for actor,value in actors.items():
 actual=final['world']['player']if actor==3 else final['world']['pets']['0:'+str(actor)]
 assert actual['stats']==value['stats']and actual['experience']==value['experience']
end=r['terminal_state'];assert all(r[k]for k in('ended_offline','normal_close_verified','exact_close_verified'))
assert end['epoch']==722 and end['retry']==final['retry'] and end['mode']=='standalone'and end['phase']=='offline'and not end['connected']and not end['ready']and end['world']is None and end['pending']is None and end['latest']==[]
assert end['transport']['last_close']==dict(epoch=721,complete=True,roles=['login','manager','zone'])and end['transport']['zone_connections']==0 and not end['transport']['handoffs']
out=dict(status='actual03_one9_and_same_entry_assets_independently_closed',epoch=721,offline_epoch=722,report_sha256=hashlib.sha256((P/'report.json').read_bytes()).hexdigest(),packets_sha256=r['raw_sha256'],cast_proof=proof,target_death=deaths[0],target_postdeath_removal=removals[0],vital_ledger=vital_ledger,growth=growth,snapshot_audits=audits,exact_close_report_verified=True,save_verified=False,global_vitals_fix_verified=False)
Path('/private/tmp/t1039-actual03-review-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status=out['status'],snapshots=len(audits),vital_updates=len(vital_ledger),growth=growth,exact_close=True,save_verified=False),ensure_ascii=False))
