import sys,json,gzip,hashlib,shutil,datetime,urllib.request
from pathlib import Path
from copy import deepcopy
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from owner_weaken_assets import _assets,_scope
from test_self_effect_family_live import EXISTING_TIMERS
from test_pet_target_live import origin_bytes
from test_fireball_live import differences
from entry import map_entry
r=json.loads((root/'var/t937-weaken-actual09/report.json').read_text());src=root/'var/t974-moving-observe01';o=json.loads((src/'report.json').read_text());before=next(x['state']for x in r['steps']if x['step']=='failed_current');initial=next(x['state']for x in r['steps']if x['step']=='fresh_entry');beforecast=next(x['state']for x in r['steps']if x['step']=='before_cast');cast=r['receipts']['cast']['receipt'];xp=json.loads((root/'docs/evidence/t974-moving-actual02/root-review.json').read_text())['server_experience_B6']
assert o['status']=='observed_normal_entry_and_close'and o['ended_offline']and o['normal_close_verified']and o['zero_business_intents']and not o['errors']and not o.get('cleanup_error')and o['source_hashes_stable']
assert [q['path']for q in o['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']
assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in o['source_sha256'].items());assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==o['raw_sha256']
rows=[json.loads(x)for x in (src/'packets.ndjson').read_text().splitlines()];base=_assets(before['world']);last=before;reviews=[]
for x in o['steps']:
 if x['step']not in ('fresh_entry','recovered','final_assets'):continue
 s=x['state'];_scope(s);w=s['world'];assert w['map']=='003'and w['player']['cell']==[40,180]
 assert {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1}
 proof=w['owner_motion_eligibility'];assert proof['kind']=='entry'and proof['confirmed']is False and proof['target']is None and proof['motion_revision']is None and proof['epoch']==s['epoch']and proof['entry_generation']==w['map_collision']['entry_generation']and proof['generation']>beforecast['world']['owner_motion_eligibility']['generation']
 assert w['skill_operation']==dict(cast,prior_session=True)
 entries=[map_entry(bytes.fromhex(row['data']),0)for row in rows if row['epoch']==s['epoch']and bytes.fromhex(row['data'])[0]==0x66];assert len(entries)==1 and entries[0]['player']['experience']==w['player']['experience']==xp['3'] and entries[0]['player']['cell']==[40,180]
 actual=_assets(w);rawdiff=differences(base,actual);elapsed=(s['bridge_ms']-initial['bridge_ms'])/1000;assert 0<=elapsed<=1800
 vitals=[];timers=[];pet_timers=[]
 for key,old,new,previous in [('owner',base['player'],actual['player'],last['world']['player'])]+[(k,base['pets'][k],actual['pets'][k],last['world']['pets'][k])for k in base['pets']if k.startswith('0:')]:
  for index in (10,11):
   value=new['stats'][index];assert type(value)is int and 0<=value<=new['stats'][index+2];vitals.append(dict(actor=key,index=index,previous=previous['stats'][index],current=value,accepted_as_persistence=False));new['stats'][index]=old['stats'][index]
  if key=='owner':new['hp']=old['hp']
 for group,items in actual['inventory'].items():
  for slot,item in items.items():
   old=base['inventory'][group][slot];assert old['duration']==initial['world']['inventory'][group][slot]['duration'];recent=_assets(last['world'])['inventory'][group][slot]
   if item['duration']==old['duration']:continue
   assert(group,old['item'])in EXISTING_TIMERS and 0<item['duration']<=recent['duration']<=old['duration']and old['duration']-item['duration']<=elapsed+5
   timers.append(dict(group=group,slot=slot,before=old['duration'],after=item['duration']));item['duration']=old['duration']
 for key in ('0:1','0:2'):
  raw=origin_bytes(w['pets'][key]);assert any(raw in bytes.fromhex(row['data']) for row in rows if row['epoch']==s['epoch'] and bytes.fromhex(row['data'])[0]==0x67);assert int.from_bytes(raw[37:45],'little')==int(xp[key[-1]])and str(int.from_bytes(raw[37:45],'little'))==actual['pets'][key]['experience']
  oldbytes=bytes.fromhex(base['active_origin_stable'][key][0]);newbytes=bytes.fromhex(actual['active_origin_stable'][key][0]);assert oldbytes[:2]+oldbytes[10:]==newbytes[:2]+newbytes[10:];assert int.from_bytes(oldbytes[2:10],'little')+300==int.from_bytes(newbytes[2:10],'little')
  actual['active_origin_stable'][key][0]=base['active_origin_stable'][key][0]
 for key,pet in actual['pets'].items():
  old=base['pets'][key];previous=_assets(last['world'])['pets'][key]
  if pet['equipment_durations']==old['equipment_durations']==previous['equipment_durations']:continue
  raw=origin_bytes(w['pets'][key]);assert key=='0:0'and raw[:2]==b'\x00\x00'and raw[101]==3
  assert all(v['resource']==543 and v['equipment_slots']==3 and v['equipment_items']==[3709,3709,3709]for v in(old,previous,pet))
  assert s['epoch']!=last['epoch']or(raw==origin_bytes(last['world']['pets'][key])and pet['equipment_durations']==previous['equipment_durations'])
  for slot,(a,b,c)in enumerate(zip(old['equipment_durations'],previous['equipment_durations'],pet['equipment_durations'])):
   assert 0<c<=b<=a and a-c<=elapsed+5 and int.from_bytes(raw[102+6*slot:104+6*slot],'little')==3709 and int.from_bytes(raw[104+6*slot:108+6*slot],'little')==c
   pet_timers.append(dict(actor=key,slot=slot,before=a,after=c,raw67_verified=True))
  pet['equipment_durations']=old['equipment_durations']
 delta=differences(base,actual);assert not delta,delta
 reviews.append(dict(step=x['step'],epoch=s['epoch'],raw_differences=rawdiff,protected_differences=delta,old_motion_revoked=True,old_receipt_prior_session_only=True,exact_B6_experience_and_fresh67_match=True,timers=timers,pet_equipment_timers=pet_timers,vitals_unaccepted=vitals));last=s
state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline'and state['world']is None and state['pending']is None and state['transport']['zone_connections']==0
lease=root/'var/t974-observe-lease-01.json';l=json.loads(lease.read_text());assert l['status']=='held';l.update(status='released',ended_offline_epoch=state['epoch'],released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='607 fresh/608 recovery protection+exactB6 XP/raw67 loaded, entry proofs not confirmed and prior605 receipt history only; normaloffline609; petMP845→731 unresolved');lease.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
out=root/'docs/evidence/t974-moving-observe01';out.mkdir(exist_ok=False)
for p in src.glob('*.png'):shutil.copy2(p,out/p.name)
for a,b in [(src/'packets.ndjson','packets.ndjson'),(lease,'lease.json'),(Path(__file__),'root-review-script.py')]:shutil.copy2(a,out/b)
for name,data in [('report.json',o),('asset-reviews.json',reviews)]:
 with gzip.GzipFile(filename=str(out/(name+'.gz')),mode='wb',mtime=0)as f:f.write(json.dumps(data,ensure_ascii=False).encode())
review=dict(status='accepted_zero_business_loading_and_motion_revocation',epochs=[x['epoch']for x in reviews],normal_offline=state['epoch'],protected_assets_match=True,exact_B6_saved_experience=True,fresh67_experience_bytes_match=True,old_motion_revoked=True,zero_business_intents=True,pet_vitals_persistence=False,limits=['Pet1/2 MP845→731 rollback remains unresolved','No SQL/full-save/Windows/numeric-damage/random-outcome acceptance'])
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');(out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(out.iterdir())if p.is_file()},indent=2)+'\n');print(json.dumps(review,ensure_ascii=False))
