import sys,json,gzip,hashlib,shutil,datetime,urllib.request
from pathlib import Path
from copy import deepcopy
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from owner_weaken_assets import _assets,_scope
from test_pet_target_live import origin_bytes
from test_fireball_live import differences
from test_self_effect_family_live import EXISTING_TIMERS
from test_pet_heal_live import writes
from entry import map_entry
actual=root/'var/t995-snatcher-actual05';observed=root/'var/t995-snatcher-observe01'
r=json.loads((actual/'report.json').read_text());o=json.loads((observed/'report.json').read_text())
assert r['status']=='observed_snatcher_confirmed' and r['ended_offline'] and r['hard_refresh_zero_POST'] and r['cancel_zero_POST'] and not r['errors']
assert o['status']=='observed_normal_entry_and_close' and o['ended_offline'] and o['zero_business_intents'] and not o['errors'] and not o.get('cleanup_error')
for report,src in ((r,actual),(o,observed)):
 assert report['source_hashes_stable'] and all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in report['source_sha256'].items())
 assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==report['raw_sha256']
assert [v['path']for v in r['requests']]==['/api/login','/api/characters/select','/api/skill/owner-snatcher','/api/logout']
assert [v['path']for v in o['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']
by={v['step']:v['state']for v in r['steps']};before=by['before_snatcher_cast'];final=by['snatcher_before_close'];op=r['cast_receipt']
assert op['epoch']==641 and op['status']=='confirmed' and op['damage']==16 and op['raw_result']==1 and op['expected']==dict(mp=915,cost=80,hp=39543,max_hp=39543) and op['hp_after']==39543
assert writes(by['snatcher_cast_result'])==writes(before)|{'zone:send:152':1}
raw=[bytes.fromhex(v['data'])for v in map(json.loads,(actual/'packets.ndjson').read_text().splitlines())if v['epoch']==641]
assert raw.count(bytes.fromhex('bd030b4303'))==1 and raw.count(bytes.fromhex('bd030a779a'))>=1
alarms=[p for p in raw if p[0]==0x99];assert len(alarms)==1 and alarms[0]==bytes.fromhex('9903700105001000'),[p.hex()for p in alarms]
assert before['world']['entities']['4:3']['hp']==17 and by['snatcher_cast_result']['world']['entities']['4:3']['hp']==1
assert all(x['report']['safe'] and not x['report']['protected_differences'] and not x['report']['experience']for x in r['asset_checks'])
checks={};packets=[json.loads(line)for line in (observed/'packets.ndjson').read_text().splitlines()];previous=final
for item in o['steps']:
 if item['step']not in ('fresh_entry','recovered','final_assets'):continue
 s=item['state'];_scope(s);w=s['world'];assert w['map']=='003' and w['player']['cell']==[35,168]
 assert w['skill_operation']==op|{'prior_session':True}
 assert writes(s)=={'zone:send:100':1,'zone:send:105':1}
 entries=[map_entry(bytes.fromhex(v['data']),0)for v in packets if v['epoch']==s['epoch']and bytes.fromhex(v['data'])[0]==0x66]
 assert len(entries)==1 and entries[0]['player']['cell']==[35,168] and entries[0]['player']['effects']==w['player']['effects']
 assert w['owner_motion_eligibility']['confirmed'] is False and w['owner_motion_eligibility']['kind']=='entry'
 a=_assets(final['world']);b=_assets(w);rawdiff=differences(a,b);a['player'].pop('effects');b['player'].pop('effects');vitals=[];timers=[]
 elapsed=(s['bridge_ms']-final['bridge_ms'])/1000;assert 0<=elapsed<=1800
 for key,old,new,prev in [('owner',a['player'],b['player'],previous['world']['player'])]+[(k,a['pets'][k],b['pets'][k],previous['world']['pets'][k])for k in a['pets']if k.startswith('0:')]:
  for idx in (10,11):
   value=new['stats'][idx];assert type(value)is int and 0<=value<=new['stats'][idx+2]
   vitals.append(dict(actor=key,index=idx,previous=prev['stats'][idx],current=value,accepted_as_persistence=False));new['stats'][idx]=old['stats'][idx]
  if key=='owner':new['hp']=old['hp']
 for group,items in b['inventory'].items():
  for slot,item2 in items.items():
   old=a['inventory'].get(group,{}).get(slot)
   if old is None or item2['duration']==old['duration']:continue
   assert(group,old['item'])in EXISTING_TIMERS and 0<item2['duration']<=old['duration']and old['duration']-item2['duration']<=elapsed+5
   timers.append(dict(group=group,slot=slot,before=old['duration'],after=item2['duration']));item2['duration']=old['duration']
 pet_timers=[]
 for key,pet in b['pets'].items():
  old=a['pets'][key];last=_assets(previous['world'])['pets'][key]
  if pet['equipment_durations']==old['equipment_durations']==last['equipment_durations']:continue
  rawpet=origin_bytes(w['pets'][key]);assert key=='0:0' and rawpet[:2]==b'\x00\x00' and rawpet[101]==3
  assert all(v['resource']==543 and v['equipment_slots']==3 and v['equipment_items']==[3709]*3 for v in (old,last,pet))
  assert s['epoch']!=previous['epoch'] or (pet['equipment_durations']==last['equipment_durations']and rawpet==origin_bytes(previous['world']['pets'][key]))
  for slot,(start,recent,value)in enumerate(zip(old['equipment_durations'],last['equipment_durations'],pet['equipment_durations'])):
   assert all(type(v)is int for v in(start,recent,value))and 0<value<=recent<=start and start-value<=elapsed+5
   assert int.from_bytes(rawpet[102+6*slot:104+6*slot],'little')==3709 and int.from_bytes(rawpet[104+6*slot:108+6*slot],'little')==value
   pet_timers.append(dict(actor=key,slot=slot,item=3709,before=start,previous=recent,after=value,raw67_agrees=True))
  pet['equipment_durations']=deepcopy(old['equipment_durations'])
 protected=differences(a,b);assert not protected,protected
 checks[item['step']]=dict(epoch=s['epoch'],full_differences=rawdiff,protected_differences=protected,vitals_unaccepted=vitals,timers=timers,pet_equipment_timers=pet_timers,raw66_matches=True,old_receipt_prior_session_only=True)
 previous=s
s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state'));assert s['phase']=='offline'and s['epoch']==646 and s['world']is None and s['pending']is None and s['transport']['zone_connections']==0
lease=root/'var/t995-snatcher-observe-lease01.json';l=json.loads(lease.read_text());assert l['status']=='held';l.update(status='released',ended_offline_epoch=646,released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='644 fresh/645 resync raw66+67 protected assets match, old641 receipt prior_session only, zero business; owner/pet HPMP observations explicitly not full persistence proof');lease.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
for src,leasepath in ((actual,root/'var/t995-snatcher-lease05.json'),(observed,lease)):
 out=root/'docs/evidence'/src.name;out.mkdir()
 for p in src.iterdir():
  if p.suffix in ('.json','.ndjson'):(out/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0))
  elif p.suffix=='.png':shutil.copy2(p,out/p.name)
 shutil.copy2(leasepath,out/'lease.json')
 if src==observed:
  (out/'asset-reviews.json.gz').write_bytes(gzip.compress(json.dumps(checks,ensure_ascii=False).encode(),mtime=0));shutil.copy2(__file__,out/'root-review-script.py')
 review=dict(status='accepted_finite_real5_and_independent_protected_loading',actual_epoch=641,observer_epochs=[644,645],normal_offline=646,unique5_success=True,nominal_damage=16,owner_mp=[915,835],owner_hp=[39543,39543],target_hp_projection=[17,1],target_hp_independent_BD=False,full_hp_cap_sample=True,positive_heal_amount=False,actual_success_target_moving=False,previous_moving_target_result3=True,protected_assets_match=True,zero_refresh_POST=True,independent_zero_business=True,pet_vitals_persistence=False,limits=['Static6A target success; moving target actual04 only range rejection, not moving-target success.','Owner HP cap same-value BD; no positive healing sample or random probability/0/14 sample.','Target1HP is nominal99 projection, no separate targetHP packet; no attack or XP gain.','No SQL/full save/Windows or live audio phase acceptance; petHPMP rollback remains.'])
 (out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');(out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in out.iterdir()if p.is_file()},indent=2)+'\n')
print(json.dumps(review,ensure_ascii=False))
