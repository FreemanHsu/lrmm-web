import sys,json,gzip,hashlib,shutil,datetime,urllib.request
from pathlib import Path
from copy import deepcopy
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
import test_self_effect_family_live as driver
from owner_weaken_assets import _assets,_scope
from test_pet_target_live import origin_bytes
from test_fireball_live import differences
from entry import map_entry
r=json.loads((root/'var/t990-selected-motion02/report.json').read_text());o=json.loads((root/'var/t990-observe01/report.json').read_text())
assert r['status']=='passed'and r['ended_offline']and not r['errors']and not r.get('cleanup_error')
assert o['status']=='observed_normal_entry_and_close'and o['ended_offline']and o['zero_business_intents']and not o['errors']and not o.get('cleanup_error')
for record,src in ((r,root/'var/t990-selected-motion02'),(o,root/'var/t990-observe01')):
 assert record['source_hashes_stable'] and all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in record['source_sha256'].items())
 assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==record['raw_sha256']
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move-actor','/api/move-actor','/api/logout']
assert [q['path']for q in o['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']
initial=next(x['state']for x in r['steps']if x['step']=='fresh_entry');beforeclose=next(x['state']for x in r['steps']if x['step']=='hard_refreshed')
checks={};rows=[json.loads(line)for line in (root/'var/t990-observe01/packets.ndjson').read_text().splitlines()];previous=beforeclose
for x in o['steps']:
 if x['step']not in('fresh_entry','recovered','final_assets'):continue
 s=x['state'];_scope(s);w=s['world'];assert w['map']=='003'and w['player']['cell']==[40,181]
 assert w['player']['effects']==[dict(kind=29,slot=14)] and w['skill_effects']['effects']==[dict(skill=29,effect=14)] and w['skill_effects']['complete']
 assert w['skill_operation'] is None and initial['world']['skill_operation'] is None
 entries=[map_entry(bytes.fromhex(row['data']),0)for row in rows if row['epoch']==s['epoch']and bytes.fromhex(row['data'])[0]==0x66]
 assert len(entries)==1 and entries[0]['player']['effects']==w['player']['effects']and entries[0]['player']['entity_id']==w['player']['entity_id']
 assert w['player']['budget']==entries[0]['player']['budget']==7 and next(m['budget']for m in s['latest']if m['slot']==0)==7
 assert w['owner_motion_eligibility']['confirmed']is False and w['owner_motion_eligibility']['kind']=='entry'
 a=_assets(initial['world']);b=_assets(w);rawdiff=differences(a,b);a['player'].pop('effects');b['player'].pop('effects');vitals=[];timers=[]
 elapsed=(s['bridge_ms']-initial['bridge_ms'])/1000;assert 0<=elapsed<=1800
 for key,old,new,prev in [('owner',a['player'],b['player'],previous['world']['player'])]+[(k,a['pets'][k],b['pets'][k],previous['world']['pets'][k])for k in a['pets']if k.startswith('0:')]:
  for idx in (10,11):
   value=new['stats'][idx];assert type(value)is int and 0<=value<=new['stats'][idx+2]
   vitals.append(dict(actor=key,index=idx,previous=prev['stats'][idx],current=value,accepted_as_persistence=False))
   new['stats'][idx]=old['stats'][idx]
  if key=='owner':new['hp']=old['hp']
 for group,items in b['inventory'].items():
  for slot,item in items.items():
   old=a['inventory'].get(group,{}).get(slot)
   if old is None or item['duration']==old['duration']:continue
   assert(group,old['item'])in driver.EXISTING_TIMERS and 0<item['duration']<=old['duration']and old['duration']-item['duration']<=elapsed+5
   timers.append(dict(group=group,slot=slot,before=old['duration'],after=item['duration']));item['duration']=old['duration']
 pet_timers=[]
 for key,pet in b['pets'].items():
  old=a['pets'][key];last=_assets(previous['world'])['pets'][key]
  if pet['equipment_durations']==old['equipment_durations']==last['equipment_durations']:continue
  raw=origin_bytes(w['pets'][key])
  assert key=='0:0'and raw[:2]==b'\x00\x00'and raw[101]==3
  assert all(v['resource']==543 and v['equipment_slots']==3 and v['equipment_items']==[3709,3709,3709]for v in(old,last,pet))
  assert s['epoch']!=previous['epoch']or(pet['equipment_durations']==last['equipment_durations']and raw==origin_bytes(previous['world']['pets'][key]))
  for slot,(start,recent,value)in enumerate(zip(old['equipment_durations'],last['equipment_durations'],pet['equipment_durations'])):
   assert all(type(v)is int for v in(start,recent,value))and 0<value<=recent<=start and start-value<=elapsed+5
   assert int.from_bytes(raw[102+6*slot:104+6*slot],'little')==3709 and int.from_bytes(raw[104+6*slot:108+6*slot],'little')==value
   pet_timers.append(dict(actor=key,slot=slot,item=3709,before=start,previous=recent,after=value,raw67_agrees=True))
  pet['equipment_durations']=deepcopy(old['equipment_durations'])
 protected=differences(a,b);assert not protected,protected
 checks[x['step']]=dict(epoch=s['epoch'],elapsed_seconds=elapsed,full_differences=rawdiff,protected_differences=protected,selected_protected_assets_match=True,authoritative66_speed_effect=True,no_old_cast_receipt_replayed=True,vitals_unaccepted=vitals,timers=timers,pet_equipment_timers=pet_timers)
 previous=s
state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline'and state['epoch']==627 and state['world']is None and state['pending']is None and state['transport']['zone_connections']==0
lease=root/'var/t990-observe-lease01.json';l=json.loads(lease.read_text());assert l['status']=='held';l.update(status='released',ended_offline_epoch=627,released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='625 fresh/626 recovery original66 owner saved40,181, retains29:14/budget7; protected assets/timers agree; old motion proof revoked, pet vitals explicitly not accepted');lease.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
out=root/'docs/evidence/t990-observe01';out.mkdir();src=root/'var/t990-observe01'
for p in src.glob('*.png'):shutil.copy2(p,out/p.name)
for p,n in [(src/'packets.ndjson','packets.ndjson'),(lease,'lease.json'),(Path(__file__),'root-review-script.py')]:shutil.copy2(p,out/n)
for n,data in [('report.json',o),('asset-reviews.json',checks)]:(out/(n+'.gz')).write_bytes(gzip.compress(json.dumps(data,ensure_ascii=False).encode(),mtime=0))
review=dict(status='accepted_zero_business_selected_owner_position_loading',epochs=[625,626],normal_offline=627,owner_saved_cell=[40,181],authoritative66_effect29_14=True,authoritative66_budget=7,protected_assets_match=True,zero_business_intents=True,no_old_cast_receipt_replayed=True,pet_vitals_persistence=False,limits=['73/74 actual movement separately accepted in t990-selected-motion02; no pet-position persistence, expiry/time/failure/Windows acceptance','No SQL or full save claim; activepetMP rollback remains unresolved'])
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');(out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in out.iterdir()if p.is_file()},indent=2)+'\n');print(json.dumps(review,ensure_ascii=False))
