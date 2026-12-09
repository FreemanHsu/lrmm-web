import sys,json,gzip,hashlib,datetime,urllib.request,shutil
from pathlib import Path
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from owner_weaken_assets import _assets,_scope
from test_fireball_live import differences
from test_self_effect_family_live import EXISTING_TIMERS
from entry import map_entry
from skill_effects import skill_effects
src=root/'var/t968/actual01';r=json.loads((src/'report.json').read_text());fresh=next(x['state']for x in r['steps']if x['step']=='fresh_entry')
assert r['status']=='observed_natural_end' and r['ended_offline'] and r['normal_close_verified'] and r['zero_business_intents'] and not r['errors']
assert [x['path']for x in r['requests']]==['/api/login','/api/characters/select','/api/logout']
assert r['source_hashes_stable'] and all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items())
assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
rows=[json.loads(x)for x in (src/'packets.ndjson').read_text().splitlines()];packets=[bytes.fromhex(x['data'])for x in rows if x['epoch']==600]
entries=[map_entry(p,0)for p in packets if p[0]==0x66];assert len(entries)==1 and entries[0]['player']['effects']==[dict(kind=28,slot=13)]
ends=[skill_effects(p)for p in packets if p[0]==0x45];assert ends==[dict(kind=3,entity=22,action=1,effects=[dict(skill=28,effect=13)])],ends
base=_assets(fresh['world']);previous=fresh;checks=[];seen_end=False
for ob in r['observations']:
 raw=(src/ob['state_gzip']).read_bytes();assert hashlib.sha256(raw).hexdigest()==ob['sha256'];s=json.loads(gzip.decompress(raw));_scope(s)
 assert s['epoch']==600 and s['world']['map']=='003' and s['world']['player']['cell']==fresh['world']['player']['cell'] and s['pending']is None
 elapsed=(s['bridge_ms']-fresh['bridge_ms'])/1000;assert 0<=elapsed<=600
 actual=_assets(s['world']);diff=differences(base,actual);ef=s['world']['skill_effects'];assert ef['complete'] and ef['epoch']==600 and ef['entity']==22
 active=ef['effects']==[dict(skill=28,effect=13)];assert active or ef['effects']==[] and 13 in ef['known_absent'];assert not(seen_end and active);seen_end|=not active
 assert actual['player']['effects']==([dict(kind=28,slot=13)]if active else [])
 actual['player']['effects']=base['player']['effects'];vitals=[]
 for k,a,b,p in [('owner',base['player'],actual['player'],previous['world']['player'])]+[(k,base['pets'][k],actual['pets'][k],previous['world']['pets'][k])for k in base['pets']if k.startswith('0:')]:
  for idx in (10,11):
   v=b['stats'][idx];assert type(v)is int and p['stats'][idx]<=v<=b['stats'][idx+2]
   if v!=a['stats'][idx]:vitals.append(dict(actor=k,index=idx,before=a['stats'][idx],after=v,accepted_as_persistence=False))
   b['stats'][idx]=a['stats'][idx]
  if k=='owner':b['hp']=a['hp']
 for group,items in actual['inventory'].items():
  for slot,item in items.items():
   old=base['inventory'].get(group,{}).get(slot)
   if old and item['duration']!=old['duration']:
    assert(group,old['item'])in EXISTING_TIMERS and 0<item['duration']<=old['duration']and old['duration']-item['duration']<=elapsed+5
    item['duration']=old['duration']
 delta=differences(base,actual);assert not delta,(ob['step'],delta)
 checks.append(dict(step=ob['step'],elapsed_seconds=elapsed,full_differences=diff,protected_differences=delta,vitals_unaccepted=vitals,active=active));previous=s
assert seen_end and checks[-1]['step']==r['end_proof']['step'] and all(x['available']and not x['current']for x in r['presentation_checks'])
state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline'and state['world']is None and state['pending']is None and state['transport']['zone_connections']==0
review=dict(status='accepted_existing28_natural_end',source_commit=r['source_commit'],fresh_epoch=600,normal_offline_epoch=state['epoch'],raw45=r['end_proof']['raw45'],zero_business_intents=True,observations_reviewed=len(checks),protected_assets_match=True,finite_presentation_not_replayed=True,observed_wait_seconds=checks[-1]['elapsed_seconds'],limits=['Remaining duration at fresh entry unknown; no exact480000ms acceptance','No new cast, no failure0/14, no attack-interval or Windows acceptance','HPMP monotonic within this entry only; pet persistence unresolved'])
(root/'var/t968-root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
with gzip.GzipFile(filename=str(root/'var/t968-asset-reviews.json.gz'),mode='wb',mtime=0)as f:f.write(json.dumps(checks,ensure_ascii=False).encode())
lease=root/'var/t968-speed-end-lease-01.json';v=json.loads(lease.read_text());assert v['status']=='held';v.update(status='released',ended_offline_epoch=state['epoch'],released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='423 same-entry full protected asset checks; raw45end current600 owner22 28:13; normaloffline601; no business intents');lease.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(review,ensure_ascii=False))
