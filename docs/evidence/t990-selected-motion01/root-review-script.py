from pathlib import Path
import sys,json,hashlib,gzip,shutil,datetime,urllib.request
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from owner_weaken_assets import check
from entry import map_entry
src=root/'var/t990-selected-motion01';r=json.loads((src/'report.json').read_text());states={x['step']:x['state']for x in r['steps']if'state'in x};initial=states['fresh_entry'];current=states['failed_current']
assert r['status']=='stopped_requires_root_review'and r['failure']['type']=='KeyError'and r['ended_offline']and not r['errors']and not r.get('cleanup_error')
assert [x['path']for x in r['requests']]==['/api/login','/api/characters/select','/api/logout']
assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items())
assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
review=check(initial,initial,current,prepared=True,skill=9);assert review['safe']and not review['requires_root_review']
rows=[json.loads(x)for x in (src/'packets.ndjson').read_text().splitlines()];entries=[map_entry(bytes.fromhex(x['data']),0)for x in rows if x['epoch']==621 and bytes.fromhex(x['data'])[0]==0x66];assert len(entries)==1
assert entries[0]['player']['effects']==[dict(kind=29,slot=14)]and entries[0]['player']['budget']==7
assert 'status'not in initial['world']['player']and initial['world']['player']['hp']>0
s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert s['phase']=='offline'and s['epoch']==622 and s['world']is None and s['pending']is None and s['transport']['zone_connections']==0
p=root/'var/t990-selected-motion-lease01.json';l=json.loads(p.read_text());assert l['status']=='held';l.update(status='released',ended_offline_epoch=622,released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='Normal entry omits alive status; driver KeyError before any movement. Raw66 still29:14 andbudget7; no expiry inferred from wall time. Protected assets unchanged.')
p.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
out=root/'docs/evidence/t990-selected-motion01';out.mkdir()
for p,n in [(root/l['script'],'run.py'),(src/'packets.ndjson','packets.ndjson'),(root/'var/t990-selected-motion-lease01.json','lease.json'),(Path(__file__),'root-review-script.py'),(root/'var/t990-selected-motion01.log','run.log')]:shutil.copy2(p,out/n)
for name,obj in [('report.json',r),('asset-review.json',review)]:(out/(name+'.gz')).write_bytes(gzip.compress(json.dumps(obj,ensure_ascii=False).encode(),mtime=0))
record=dict(status='accepted_zero_business_harness_stop',epoch=621,offline=622,source_hashes_match=True,protected_assets_match=True,zero_move_cast_economy=True,cause='Driver indexed optional normal-live player.status; real entry omits status for alive owner',secondary_unreached_bad_assumption='Expected no active effect; actual fresh66 contains29:14 andbudget7. Wall time does not authorize clearing effects.',original66_effect29_14=True,original66_budget=7,actual_move_accepted=False)
(out/'root-review.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');(out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in out.iterdir()if p.is_file()},indent=2)+'\n');print(json.dumps(record))
