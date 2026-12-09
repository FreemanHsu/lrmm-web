from pathlib import Path
import sys,json,hashlib,gzip,shutil,datetime,urllib.request
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from owner_weaken_assets import check
from test_pet_heal_live import writes
from protocol import decode_update
from entry import map_entry
src=root/'var/t990-selected-motion02';r=json.loads((src/'report.json').read_text());states={x['step']:x['state']for x in r['steps']if'state'in x};initial=states['fresh_entry'];assert r['status']=='passed'and r['ended_offline']and r['source_hashes_stable']and not r['errors']and not r.get('cleanup_error')
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move-actor','/api/move-actor','/api/logout'];assert len(r['asset_checks'])==6
assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items());assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
rows=[json.loads(x)for x in (src/'packets.ndjson').read_text().splitlines()];raw=[bytes.fromhex(x['data'])for x in rows if x['epoch']==623];entry=[map_entry(b,0)for b in raw if b[0]==0x66];assert len(entry)==1 and entry[0]['player']['effects']==[dict(kind=29,slot=14)]and entry[0]['player']['budget']==7
base=writes(initial);prev=initial;checks={}
for name,pet,owner in [('fresh_entry',0,0),('before_member_1',0,0),('after_member_1',1,0),('before_member_0',1,0),('after_member_0',1,1),('hard_refreshed',1,1)]:
 s=states[name];c=check(initial,prev,s,prepared=True,skill=9);assert c['safe']and not c['requires_root_review'];checks[name]=c;prev=s
 expected=base|({'zone:send:116':base.get('zone:send:116',0)+pet}if pet else{})|({'zone:send:115':base.get('zone:send:115',0)+owner}if owner else{});assert writes(s)==expected
 assert s['world']['player']['effects']==[dict(kind=29,slot=14)]and s['world']['player']['budget']==7 and next(u['budget']for u in s['latest']if u['slot']==0)==7
for slot,target,packethex in [(1,[41,180],'760728b429b487982818'),(0,[40,181],'7528b428b53c9b2818')]:
 packets=[b for b in raw if(d:=decode_update(b))and d['slot']==slot and d['target']==target];assert packets==[bytes.fromhex(packethex)]
 d=decode_update(packets[0]);assert d['cell']==[40,180]and (slot==0 or d['budget']==7)
 before=states[f'before_member_{slot}'];after=states[f'after_member_{slot}']
 for a in before['latest']:
  b=next(x for x in after['latest']if x['slot']==a['slot'])
  if a['slot']!=slot:assert all(a[k]==b[k]for k in ('cell','target','generation'))
 assert after['epoch']==623
s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert s['phase']=='offline'and s['epoch']==624 and s['world']is None and s['pending']is None and s['transport']['zone_connections']==0
p=root/'var/t990-selected-motion-lease02.json';lease=json.loads(p.read_text());assert lease['status']=='held';assert hashlib.sha256((root/lease['script']).read_bytes()).hexdigest()==lease['script_sha256'];lease.update(status='released',ended_offline_epoch=624,released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='Unique real74 and73, matching original76/75, six full protected assets, unselected C/T/generation unchanged, hard refresh zero replay; current29 budget7 real movement, no recast');p.write_text(json.dumps(lease,indent=2)+'\n')
out=root/'docs/evidence/t990-selected-motion02';out.mkdir()
for p,n in [(root/lease['script'],'run.py'),(src/'packets.ndjson','packets.ndjson'),(root/'var/t990-selected-motion-lease02.json','lease.json'),(Path(__file__),'root-review-script.py'),(root/'var/t990-selected-motion02.log','run.log'),(root/'var/t990-preflight-replay.json','preflight-replay.json')]:shutil.copy2(p,out/n)
for p in src.glob('*.png'):shutil.copy2(p,out/p.name)
for name,obj in [('report.json',r),('asset-reviews.json',checks)]:(out/(name+'.gz')).write_bytes(gzip.compress(json.dumps(obj,ensure_ascii=False).encode(),mtime=0))
replay=root/'var/t987-member-browser-current621';d=out/'offline-preflight-replay';d.mkdir()
for p in replay.iterdir():
 if p.suffix=='.json':(d/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0))
 elif p.suffix=='.png':shutil.copy2(p,d/p.name)
record=dict(status='accepted_first_real_single_member_moves',epoch=623,offline=624,pet=dict(slot=1,active_slot=0,target=[41,180],original76='760728b429b487982818',budget=7),owner=dict(slot=0,target=[40,181],original75='7528b428b53c9b2818',authoritative_budget=7),protected_assets_checks=6,all_unselected_reported_motion_unchanged=True,hard_refresh_zero_POST=True,source_hashes_match=True,root_screenshot_review=True,haste29_actual_movement=True,no_recast=True,limits=['Actual selected ordinary attack not performed in this run; underlying attack API existing evidence separate','75/76 are original movement-start C/T, local endpoint reached is not a new server arrival packet','No exact rate/duration/29 expiry or Windows claim','Independent entry/recovery comparison pending; pet vital persistence debt remains'])
(out/'root-review.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');(out/'manifest.json').write_text(json.dumps({str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest()for p in out.rglob('*')if p.is_file()},indent=2)+'\n');print(json.dumps(record))
