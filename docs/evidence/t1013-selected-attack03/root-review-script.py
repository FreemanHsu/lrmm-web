import sys,json,hashlib,importlib.util
from pathlib import Path
from copy import deepcopy
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from owner_weaken_assets import check
from test_owner_weaken_live import reviewed_assets
from gameplay import attack_event
from protocol import decode_update
from test_pet_heal_live import writes
for number in (1,2,3):
 out=ROOT/f'var/t1013-selected-attack{number:02}';r=json.loads((out/'report.json').read_text());raw=(out/'packets.ndjson').read_bytes();assert hashlib.sha256(raw).hexdigest()==r['raw_sha256'];rows=[json.loads(l)for l in raw.splitlines()];ss={x['step']:x['state']for x in r['steps']};initial=ss['fresh_entry'];epoch=initial['epoch'];assert r['ended_offline']and r['normal_close_verified']and r['source_hashes_stable']and not r['errors']and not r.get('cleanup_error');bs=[bytes.fromhex(q['data'])for q in rows if q['epoch']==epoch]
 if number<3:
  assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout'];assert writes(initial)==writes(ss['failed_current']);a=check(initial,initial,ss['failed_current'],prepared=True,skill=9);reviewed_assets(a)
  result=dict(status='accepted_zero_business_stop',epoch=epoch,protected_assets=a,first_attack_not_attempted=True,failure=r['failure'])
 else:
  assert r['status']=='passed'and len(r['fights'])==2
  for index,fight in enumerate(r['fights']):
   actor=(1,3)[index];assert fight['actor']==actor and fight['selection']['mode']=='single'and fight['selection']['actors'][0]['slot']==(2,0)[index]
   before=ss['before_attack_'+str(actor)];after=ss['after_attack_'+str(actor)];source=f'{actor}:{initial["world"]["player"]["entity_id"]}';target=fight['target'];packets=[bytes.fromhex(q['data'])for q in rows if q['epoch']==epoch and before['bridge_ms']<=q['received_ms']<=after['bridge_ms']]
   hits=[dict(packet=b.hex(),event=attack_event(b,22))for b in packets if b[0]in(0x7b,0x7c)];assert len(hits)==1 and hits==fight['positive_hits']and hits[0]['event']['source']==source and hits[0]['event']['target']==target['key'];assert hits[0]['event']['damage']==(1362,756)[index]
   deaths=[b for b in packets if b[0]==0x6e and b[3]==1];assert [b.hex()for b in deaths]==fight['original_death']and int.from_bytes(deaths[0][1:3],'little')==(4<<13|target['id'])
   xp=[b for b in packets if b[0]==0xb6];assert len(xp)==3 and {b[1]for b in xp}=={1,2,3}
   for b in xp:
    key='player'if b[1]==3 else f'0:{b[1]}';old=before['world']['player']if key=='player'else before['world']['pets'][key];new=after['world']['player']if key=='player'else after['world']['pets'][key];assert int.from_bytes(b[2:10],'little')==int(new['experience'])==int(old['experience'])+300
   untouched={u['slot']:{k:u[k]for k in('cell','target','generation')}for u in before['latest']if u['slot']!=fight['slot']}
   assert all({k:u[k]for k in('cell','target','generation')}==untouched[u['slot']]for u in after['latest']if u['slot']in untouched)
  base=deepcopy(initial);previous=base;checks=[]
  for name in('fresh_entry','before_attack_1','after_attack_1','before_attack_3','after_attack_3','hard_refreshed'):
   state=deepcopy(ss[name]);observed=[bytes.fromhex(q['data'])for q in rows if q['epoch']==epoch and q['received_ms']<=state['bridge_ms']]
   for kind in range(4):
    old=base['world']['player']if kind==3 else base['world']['pets'][f'0:{kind}'];now=state['world']['player']if kind==3 else state['world']['pets'][f'0:{kind}'];xp=[str(int.from_bytes(b[2:10],'little'))for b in observed if b[:2]==bytes((0xb6,kind))];assert now['experience']==(xp[-1]if xp else old['experience']);now['experience']=old['experience']
   a=check(base,previous,state,prepared=True,skill=9);reviewed_assets(a);checks.append(a);previous=state
  assert ss['hard_refreshed']['packet_counts']['zone:send:122']==2 and not ss['hard_refreshed']['packet_counts'].get('zone:send:152',0)and not ss['hard_refreshed']['packet_counts'].get('zone:send:114',0)
  movement=[dict(packet=b.hex(),decoded=decode_update(b))for b in bs if b[0]in(0x75,0x76)]
  result=dict(status='accepted_two_selected_member_attacks',epoch=epoch,terminal_epoch=r['terminal_state']['epoch'],source_commit=r['source_commit'],fights=[{k:f[k]for k in('actor','slot','selection','target','http_body','positive_hits','original_death','unselected_motion_unchanged')}for f in r['fights']],original_movement=movement,experience_increment_per_kill=dict(owner=300,pet1=300,pet2=300,pet0=0),checks=checks,hard_refresh_zero_POST=True,ordinary_attack_count=2,independent_recovery_pending=True,hpmp_persistence_verified=False,exact_original_visuals_verified=False)
 (out/'root-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(number,result['status'])
