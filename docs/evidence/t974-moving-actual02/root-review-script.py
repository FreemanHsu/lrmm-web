import sys,json,gzip,hashlib,shutil,datetime,urllib.request
from pathlib import Path
from copy import deepcopy
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from owner_weaken_assets import check
from test_owner_weaken_live import cast_receipt,cast_intent
from owner_motion_envelope import motion_envelope
src=root/'var/t937-weaken-actual09';r=json.loads((src/'report.json').read_text());assert r['status']=='stopped_requires_root_review'and r['failure']['message']=='Protected assets changed; root review required'
assert r['ended_offline']and r['normal_close_verified']and not r['errors']and not r.get('cleanup_error')and not r.get('final_check_error')and r['source_hashes_stable']
assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items());assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move','/api/move','/api/skill/owner-weaken','/api/logout']
steps={x['step']:x['state']for x in r['steps']};fresh=steps['fresh_entry'];before=steps['before_cast'];after=steps['cast_result'];body=next(q['body']for q in r['requests']if q['path']=='/api/skill/owner-weaken');rid=body['request_id'];rows=[json.loads(x)for x in (src/'packets.ndjson').read_text().splitlines()]
assert body|{}==dict(cast_intent(before,9,moving=True),request_id=rid)
castrows=[x for x in rows if x['received_ms']>=before['bridge_ms']];proof=cast_receipt(after,body,rid,castrows,9);assert proof==r['receipts']['cast']and proof['exact_initial_debit']
assert len(r['moving_selections'])==4 and all(x['owner']['cell']!=x['owner']['target']and x['command']['confirmed']for x in r['moving_selections'])
assert r['zero_post_cancels']==['weaken-preview']and after['packet_counts']['zone:send:152']==1
packet=lambda x:bytes.fromhex(x['data']);growth=[x for x in castrows if packet(x)[0]==0xb6];assert len(growth)==3 and {packet(x)[1]for x in growth}=={1,2,3}
exp={packet(x)[1]:str(int.from_bytes(packet(x)[2:10],'little'))for x in growth};deaths=[x['data']for x in castrows if packet(x)[0]==0x6e and int.from_bytes(packet(x)[1:3],'little')==(4<<13)|50];assert deaths==['6e32800126b00000000000']
base_xp={3:fresh['world']['player']['experience'],1:fresh['world']['pets']['0:1']['experience'],2:fresh['world']['pets']['0:2']['experience']};assert all(int(exp[k])-int(base_xp[k])==300 for k in exp)
updates=proof['owner_mp_updates'];assert sum(v['before']>v['after']for v in updates)==1 and updates[0]['before']==915 and updates[0]['after']==875 and all(0<=v['after']<=915 for v in updates)
reviews=[];previous=deepcopy(fresh)
for x in r['steps']:
 s=x['state']
 if s['epoch']!=605 or not s.get('ready'):continue
 cur=deepcopy(s);actual_mp=fresh['world']['player']['stats'][11]
 for row in rows:
  b=packet(row)
  if fresh['bridge_ms']<row['received_ms']<=s['bridge_ms'] and len(b)==5 and b[:3]==b'\xbd\x03\x0b':actual_mp=int.from_bytes(b[3:5],'little')
 assert s['world']['player']['stats'][11]==actual_mp,(x['step'],actual_mp)
 for actor in (3,1,2):
  entity=cur['world']['player']if actor==3 else cur['world']['pets']['0:'+str(actor)]
  observed=[row for row in growth if packet(row)[1]==actor and row['received_ms']<=s['bridge_ms']]
  assert entity['experience']==(exp[actor]if observed else base_xp[actor]);entity['experience']=base_xp[actor]
 c=check(fresh,previous,cur,prepared=True,skill=9,cast=True);assert c['safe']and not c['protected_differences']
 assert set(c['requires_root_review'])<=set(['owner:owner_cast_mp_requires_root_review'])
 assert s['world']['player']['gold']==4169084835 and s['world']['skill_points']==80 and s['world']['inventory']['pocket']['1']['count']==94
 reviews.append(dict(step=x['step'],asset_review_after_exact_B6=c,owner_mp_matches_current_raw_BD=True,original_experience={3:s['world']['player']['experience'],1:s['world']['pets']['0:1']['experience'],2:s['world']['pets']['0:2']['experience']}));previous=cur
state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline'and state['world']is None and state['pending']is None and state['transport']['zone_connections']==0
lease=root/'var/t974-moving-lease-02.json';l=json.loads(lease.read_text());assert l['status']=='held';l.update(status='released',ended_offline_epoch=state['epoch'],released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='605 two actual moves incl1cell current C!=T, one9/40MP/99(1)/currenttargetdeath; three exactB6+300, full protected assets match; normaloffline606; recovery pending');lease.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
out=root/'docs/evidence/t974-moving-actual02';out.mkdir(exist_ok=False)
for p in src.glob('*.png'):shutil.copy2(p,out/p.name)
for a,b in [(src/'packets.ndjson','packets.ndjson'),(lease,'lease.json'),(Path(__file__),'root-review-script.py')]:shutil.copy2(a,out/b)
for name,data in [('report.json',r),('asset-reviews.json',reviews)]:
 with gzip.GzipFile(filename=str(out/(name+'.gz')),mode='wb',mtime=0)as f:f.write(json.dumps(data,ensure_ascii=False).encode())
review=dict(status='accepted_real_move_then9_cast_recovery_pending',source_commit=r['source_commit'],epoch=605,normal_offline_epoch=state['epoch'],actual_owner_motion=before['latest'][0],command=before['world']['owner_motion_eligibility'],target=body['target'],normal_moves=2,one98=True,cast_proof=proof,target_deaths6E=deaths,server_experience_B6=exp,experience_delta=300,protected_assets_match=True,root_asset_reviews=len(reviews),original_driver_failure=r['failure'],limits=['Original driver stopped on actual XP and post-debit recovery; never rewrite it as passed','Separate zero-business entry/recovery required','No numeric damage, surviving45end,0/14,Windows or pet vital persistence acceptance'])
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');(out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(out.iterdir())if p.is_file()},indent=2)+'\n');print(json.dumps({k:v for k,v in review.items()if k not in ('actual_owner_motion','cast_proof')},ensure_ascii=False))
