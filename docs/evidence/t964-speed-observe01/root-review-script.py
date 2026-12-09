import sys,json,gzip,hashlib,shutil,datetime,urllib.request
from pathlib import Path
from copy import deepcopy
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
import test_self_effect_family_live as driver
from owner_weaken_assets import _assets,_scope
from test_pet_target_live import origin_bytes
from test_fireball_live import differences
from entry import map_entry
r=json.loads((root/'var/t964/actual01/report.json').read_text());o=json.loads((root/'var/t964-speed-observe01/report.json').read_text())
assert r['status']=='passed'and r['ended_offline']and not r['errors']and not r.get('cleanup_error')
assert o['status']=='observed_normal_entry_and_close'and o['ended_offline']and o['zero_business_intents']and not o['errors']and not o.get('cleanup_error')
for record,src in ((r,root/'var/t964/actual01'),(o,root/'var/t964-speed-observe01')):
 assert record['source_hashes_stable'] and all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in record['source_sha256'].items())
 assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==record['raw_sha256']
assert [q['path']for q in r['requests']]==list(driver.SPEED_POSTS)
assert [q['path']for q in o['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']
initial=next(x['state']for x in r['steps']if x['step']=='fresh_entry');beforeclose=next(x['state']for x in r['steps']if x['step']=='before_close')
checks={};rows=[json.loads(line)for line in (root/'var/t964-speed-observe01/packets.ndjson').read_text().splitlines()];previous=beforeclose
for x in o['steps']:
 if x['step']not in('fresh_entry','recovered','final_assets'):continue
 s=x['state'];_scope(s);w=s['world'];assert w['map']=='003'and w['player']['cell']==initial['world']['player']['cell']
 assert w['player']['effects']==[dict(kind=28,slot=13)] and w['skill_effects']['effects']==[dict(skill=28,effect=13)] and w['skill_effects']['complete']
 op=w['skill_operation'];assert op['prior_session']is True and op['request_id']==r['cast_receipt']['request_id'] and op['epoch']==595
 entries=[map_entry(bytes.fromhex(row['data']),0)for row in rows if row['epoch']==s['epoch']and bytes.fromhex(row['data'])[0]==0x66]
 assert len(entries)==1 and entries[0]['player']['effects']==w['player']['effects']and entries[0]['player']['entity_id']==w['player']['entity_id']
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
 checks[x['step']]=dict(epoch=s['epoch'],elapsed_seconds=elapsed,full_differences=rawdiff,protected_differences=protected,selected_protected_assets_match=True,authoritative66_speed_effect=True,old_receipt_stays_prior_session=True,vitals_unaccepted=vitals,timers=timers,pet_equipment_timers=pet_timers)
 previous=s
state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline'and state['world']is None and state['pending']is None and state['transport']['zone_connections']==0
lease=root/'var/t964-speed-observe-lease-01.json';v=json.loads(lease.read_text());assert v['status']=='held';v.update(status='released',ended_offline_epoch=state['epoch'],released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='zero-business fresh597/recover598; current66 retains28/13; full protected assets match; pet vital persistence explicitly unaccepted');lease.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
review=dict(status='accepted_first_real28lv3_cast_refresh_and_selected_reentry',source_commit=r['source_commit'],epoch=595,normal_offline_after_cast=596,cast_receipt=r['cast_receipt'],raw_proofs=r['raw_proofs'],protected_asset_checks=6,preview_cancel_zero_POST=True,hard_refresh_zero_POST=True,observation=dict(fresh_epoch=597,recovered_epoch=598,normal_offline=state['epoch'],zero_business_intents=True,authoritative66_effect28_13=True,protected_assets_match=True),limits=['UI receipt28 mixed with reset dropdown1 discovered in actual screenshot; T966 repair pending, no recast needed','Pet HPMP persistence unresolved; vital deltas retained separately','No natural45end, actual failure14/0, cancellation/overwrite mechanic, attack interval, original28 visual or Windows acceptance','No SQL save query; selected reentry loading only'])
for src,out,leasefile in [(root/'var/t964/actual01',root/'docs/evidence/t964-speed-actual01',root/'var/t964-speed-lease-01.json'),(root/'var/t964-speed-observe01',root/'docs/evidence/t964-speed-observe01',lease)]:
 out.mkdir(exist_ok=False)
 with gzip.GzipFile(filename=str(out/'report.json.gz'),mode='wb',mtime=0)as f:f.write((src/'report.json').read_bytes())
 for p in src.glob('*.png'):shutil.copy2(p,out/p.name)
 shutil.copy2(src/'packets.ndjson',out/'packets.ndjson');shutil.copy2(leasefile,out/'lease.json')
 (out/'root-review.json').write_text(json.dumps(review if 'actual01'in str(out)else review['observation'],ensure_ascii=False,indent=2)+'\n')
 if 'observe01'in str(out):
  with gzip.GzipFile(filename=str(out/'asset-reviews.json.gz'),mode='wb',mtime=0)as f:f.write(json.dumps(checks,ensure_ascii=False,indent=2).encode())
 (out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(out.iterdir())if p.is_file()},indent=2)+'\n')
print('First28 real cast and independent current66 loading reviewed; offline',state['epoch'],'all leases released')
