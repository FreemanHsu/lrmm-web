"""Root offline review of fixed T742 actual02; no game or network actions."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from live_owned_session import stable_assets
from test_fireball_live import differences

def review():
 d=ROOT/'docs/evidence/t742-stun-actual02';r=json.loads((d/'report.json').read_text())
 steps={x['step']:x['state'] for x in r['steps']}
 rows=[json.loads(x) for x in (d/'packets.ndjson').read_text().splitlines()]
 assert r['status']=='observed_confirmed_requires_asset_review' and not r['errors']
 assert r['cancel_zero_POST'] and r['normal_close_verified'] and r['source_hashes_stable']
 assert r['terminal_state']['epoch']==368 and r['terminal_state']['phase']=='offline'
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines());cached=[]
 for path,digest in r['source_sha256'].items():
  if path in tracked:data=subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)
  else:data=(ROOT/path).read_bytes();cached.append(path)
  assert hashlib.sha256(data).hexdigest()==digest,path
 assert hashlib.sha256((d/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
 op=r['cast_receipt'];target={'key':'4:57','resource':373,'entry_generation':2}
 assert op['kind']=='monster_stun' and op['skill']==4 and op['level']==6 and op['epoch']==366
 assert op['status']=='confirmed' and op['target']==target and op['raw_result']==1
 assert op['mp_observed'] and op['success_observed'] and not op['death_observed']
 assert 'damage' not in op and 'value' not in op
 raw={}
 for name,body in [('mp','bd030b3903'),('alarm','9939700104000000'),('end','4504390001010404')]:
  matches=[x for x in rows if x['epoch']==366 and x['data']==body]
  assert len(matches)==1,(name,len(matches));raw[name]=matches[0]
 assert raw['mp']['received_ms']<=raw['alarm']['received_ms']<raw['end']['received_ms']
 # Exact raw MP observation preceding the unique debit (not a guessed delta).
 mp=steps['before_cast']['world']['player']['stats'][11]
 debit=False
 for row in rows:
  if row['epoch']!=366:continue
  b=bytes.fromhex(row['data'])
  if len(b)==5 and b[:3]==b'\xbd\x03\x0b':
   value=int.from_bytes(b[3:5],'little')
   if row==raw['mp']:assert mp==915 and value==825;debit=True
   mp=value
 assert debit
 for name,active,ended in [('before_cast',[],[]),('cast_result',[4],[]),('server_effect_ended',[],[4])]:
  s=steps[name];e=s['world']['entities']['4:57'];obs=e['skill_observations']
  assert s['epoch']==366 and e['entry_generation']==2 and e['resource']==373 and e['hp']==6601
  assert obs['target']==target and obs['epoch']==366 and obs['complete'] is False
  assert obs['active_skills']==active and obs['ended_skills']==ended
 requests=[x for x in r['requests'] if x['path']=='/api/skill/monster-stun']
 assert len(requests)==1 and requests[0]['http_status']==200
 assert set(x['path'] for x in r['requests'])=={'/api/login','/api/characters/select','/api/move','/api/resync','/api/skill/monster-stun','/api/logout'}
 assert steps['cast_result']['packet_counts']['zone:send:152']==1
 recovered=steps['recovered'];assert recovered['epoch']==367
 assert {k:v for k,v in recovered['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1}
 for e in recovered['world']['entities'].values():
  if e['kind']==4:
   obs=e['skill_observations'];assert obs['complete'] is False and obs['active_skills']==obs['ended_skills']==[]
 before=steps['before_cast']['world'];after=steps['pre_logout']['world']
 delta=differences(stable_assets(before),stable_assets(after));assert delta==r['asset_differences']
 expected={};bindings=[]
 for section,known,amount,kind in [('equipment',{1:9315,3:9001,11:9485},6,1),('pocket',{0:940,3:1411,4:1412,7:1050,8:4225,12:1051},8,2)]:
  for slot,item in known.items():
   a=before['inventory'][section][str(slot)];b=after['inventory'][section][str(slot)]
   assert a['item']==b['item']==item and a['duration']-b['duration']==amount
   expected[f'/inventory/{section}/{slot}/duration']=(a['duration'],b['duration'])
   bindings.append(dict(section=section,slot=slot,item=item,duration_type=kind,delta=-amount))
 assert {x['path']:(x['before'],x['after']) for x in delta}==expected
 packets68={x['epoch']:x for x in rows if x['data'].startswith('68')}
 p=after['player'];assert after['map']=='112' and p['cell']==[41,180] and p['gold']==4169224835
 proof=dict(status='accepted_fixed4lv6_normal_end_completed_recovery',source_commit=r['source_commit'],source_hashes_checked=len(r['source_sha256']),current_generated_cache_files=cached,raw_proofs=raw,mp_debit=[915,825],server_end_after_alarm_ms=raw['end']['received_ms']-raw['alarm']['received_ms'],target_hp_unchanged=6601,asset_differences=delta,timed_item_bindings=bindings,timed_type_source='docs/tasks/T718-duration-recovery-review.md',packet68_interval_seconds=(packets68[367]['received_ms']-packets68[366]['received_ms'])/1000,recovery_epoch=367,recovery_only_64_69=True,normal_close_epoch=368,final_character=dict(name=p['name'],map=after['map'],cell=p['cell'],hp=p['stats'][10],mp=p['stats'][11],gold=p['gold']),files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in d.iterdir() if f.is_file()},limits=['One fixed level/target successful sample, not other levels, group stun, rejection, random result or pending-write interruption.','Monster observations remain incomplete; new entry cannot infer absence or replay an old ACK.','Nine timed differences explicitly bound to original item types; no exact SQL/save clock claim.','Normal UI success viewed; original stun graphics/Windows comparison and live ended-state re-selection remain debts.','Naturally regenerated MP is reported separately from the exact 90-point debit.'])
 (ROOT/'docs/evidence/t742-root-verification-02.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:proof[k] for k in ('status','source_hashes_checked','final_character')},ensure_ascii=False))
if __name__=='__main__':review()
