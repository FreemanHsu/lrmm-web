import sys,json,hashlib,shutil,datetime,gzip
from pathlib import Path
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from owner_weaken_assets import check
r=json.loads((root/'var/t983-haste-motion02/report.json').read_text());src=root/'var/t983-haste-motion02'
assert r['status']=='stopped_requires_root_review' and r['failure']['type']=='TimeoutError' and r['ended_offline'] and not r['errors'] and not r.get('cleanup_error')
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']
assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items())
assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
states={q['step']:q['state']for q in r['steps']if'state'in q};initial=states['fresh_entry'];checks={}
for name in ('failed_current',):
 s=states[name];c=check(initial,initial,s,prepared=True,skill=9);assert c['safe']and not c['requires_root_review'],c;checks[name]=c
 assert s['world']['player']['cell']==initial['world']['player']['cell']==[40,180]
 assert all(not key.startswith('zone:send:')or key in ('zone:send:100','zone:send:105') for key in s['packet_counts'])
terminal=r['terminal_state'];assert terminal['phase']=='offline'and terminal['epoch']==619 and terminal['transport']['zone_connections']==0 and terminal['world']is None and terminal['pending']is None
lease=root/'var/t983-haste-motion-lease02.json';l=json.loads(lease.read_text());assert l['status']=='held';assert hashlib.sha256((root/l['script']).read_bytes()).hexdigest()==l['script_sha256'];l.update(status='released',ended_offline_epoch=619,released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='Zero movement/cast/economy; failed_current complete protected assets unchanged; driver read wrong collision.current.epoch instead of collision.current.projection.epoch')
lease.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
out=root/'docs/evidence/t983-haste-motion02';out.mkdir()
for p,n in [(root/l['script'],'run.py'),(lease,'lease.json'),(src/'packets.ndjson','packets.ndjson'),(Path(__file__),'root-review-script.py'),(root/'var/t983-haste-motion02.log','run.log')]:shutil.copy2(p,out/n)
for name,obj in [('report.json',r),('asset-reviews.json',checks)]: (out/(name+'.gz')).write_bytes(gzip.compress(json.dumps(obj,ensure_ascii=False).encode(),mtime=0))
review=dict(status='accepted_harness_timeout_zero_business',epoch=618,offline=619,protected_assets_match=True,source_hashes_match=True,zero_move_cast_economy=True,not_product_acceptance=True,cause='Harness readiness used collision.current.epoch; real Store.current has projection.epoch',limits=['No third run or recast authorized by this review','Actual29 movement/expiry and pet vital persistence remain open'])
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
(out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in out.iterdir()if p.is_file()},indent=2)+'\n');print(json.dumps(review))
