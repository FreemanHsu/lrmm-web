import sys,json,gzip,hashlib,shutil,datetime,urllib.request
from pathlib import Path
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from owner_weaken_assets import check
from test_owner_weaken_live import reviewed_assets
src=root/'var/t937-weaken-actual08';r=json.loads((src/'report.json').read_text())
assert r['status']=='stopped_requires_root_review'and r['failure']['message']=='No bounded safe current short motion; no cast'
assert r['ended_offline']and r['normal_close_verified']and not r['errors']and not r.get('cleanup_error')and not r.get('final_check_error')and r['source_hashes_stable']
assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items())
assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move','/api/move','/api/logout']
fresh=next(x['state']for x in r['steps']if x['step']=='fresh_entry');previous=fresh;reviews=[]
for x in r['steps']:
 s=x['state']
 if s['epoch']!=fresh['epoch']or not s.get('ready'):continue
 c=check(fresh,previous,s,prepared=True,skill=9);assert reviewed_assets(c)==[]
 assert s['packet_counts'].get('zone:send:152',0)==0 and s['world']['player']['gold']==4169084835 and s['world']['skill_points']==80 and s['world']['inventory']['pocket']['1']['count']==94
 reviews.append(dict(step=x['step'],review=c));previous=s
packets=[bytes.fromhex(json.loads(x)['data'])for x in (src/'packets.ndjson').read_text().splitlines()];moves=[p for p in packets if p[0]==0x75];assert len(moves)==2
owner=next(m for m in previous['latest']if m['slot']==0);assert list(moves[-1][1:3])==owner['cell']and list(moves[-1][3:5])==owner['target']
state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline'and state['world']is None and state['pending']is None and state['transport']['zone_connections']==0
lease=root/'var/t974-moving-lease-01.json';l=json.loads(lease.read_text());assert l['status']=='held';l.update(status='released',ended_offline_epoch=state['epoch'],released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='603 normal two moves/2raw75; no current eligible static short target; zero98/economy, full protected assets checked; normaloffline604');lease.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
out=root/'docs/evidence/t974-moving-actual01';out.mkdir(exist_ok=False)
for p in src.glob('*.png'):shutil.copy2(p,out/p.name)
for a,b in [(src/'packets.ndjson','packets.ndjson'),(lease,'lease.json'),(Path(__file__),'root-review-script.py')]:shutil.copy2(a,out/b)
for name,data in [('report.json',r),('asset-reviews.json',reviews)]:
 with gzip.GzipFile(filename=str(out/(name+'.gz')),mode='wb',mtime=0)as f:f.write(json.dumps(data,ensure_ascii=False).encode())
review=dict(status='reviewed_zero_cast_precondition_stop',source_commit=r['source_commit'],epoch=603,normal_offline_epoch=state['epoch'],normal_moves=2,raw75=[p.hex()for p in moves],latest_owner_cell=owner['cell'],latest_owner_target=owner['target'],command=previous['world']['owner_motion_eligibility'],asset_reviews=len(reviews),protected_assets_match=True,zero98=True,zero_economy=True,reason=r['failure']['message'],limits=['No move-to-cast acceptance','No pet vital persistence acceptance','No further login or retry authorized by this record; next work needs fresh lease'])
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');(out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(out.iterdir())if p.is_file()},indent=2)+'\n');print(json.dumps(review,ensure_ascii=False))
