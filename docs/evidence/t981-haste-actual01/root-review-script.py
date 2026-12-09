import sys,json,hashlib,datetime,urllib.request,gzip,shutil
from pathlib import Path
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
import test_self_effect_family_live as d
src=root/'var/t981/actual01';r=json.loads((src/'report.json').read_text());assert r['status']=='passed'and r['ended_offline']and r['normal_close_verified']and r['source_hashes_stable']and not r['errors']and not r.get('cleanup_error')
assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items());assert hashlib.sha256((src/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256'];assert [q['path']for q in r['requests']]==list(d.SPEED_POSTS)
steps={x['step']:x['state']for x in r['steps']};initial=steps['fresh_entry'];before=steps['before_cast'];raw=[json.loads(l)for l in(src/'packets.ndjson').read_text().splitlines()];assert initial['epoch']==611
post=[x for x in raw if x['epoch']==611 and x['received_ms']>=before['bridge_ms']];packet=[bytes.fromhex(x['data'])for x in post]
proof=d.speed_receipt(steps['before_close'],r['cast_receipt']['request_id'],915,packet,611,haste=True)
assert proof['consumed_stats']==['bd030b4d03']and proof['success99']==['99166c011d000000']and proof['start45']==['4503160000011d0e']
bcs=[d.haste_bc(p)for p in packet if p[:2]==b'\xbc\x03'];assert len(bcs)==1 and bcs[0]['stats'][11]==845 and bcs[0]['budget']==7
checks=[];previous=initial
for label in ('fresh_entry','cancelled','before_cast','cast_result','hard_refreshed','before_close'):
 s=steps[label];after=label in('cast_result','hard_refreshed','before_close');rows=[bytes.fromhex(x['data'])for x in post if x['received_ms']<=s['bridge_ms']]
 p=d.haste_proofs(rows,s['world']['player']['entity_id'],915)if after else None
 c=d.speed_assets(initial,previous,s,proof=p,spent=label=='cast_result',rows=rows,haste=True);assert c['safe'];checks.append(dict(step=label,report=c))
 w=s['world'];assert w['player']['gold']==4169084835 and w['skill_points']==80 and w['inventory']['pocket']['1']['count']==94
 assert next(v for v in w['skills']if v['skill']==29)==dict(skill=29,level=2,allocated_sp=65)
 previous=s
s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert s['phase']=='offline'and s['epoch']==612 and s['world']is None and s['pending']is None and s['transport']['zone_connections']==0
p=root/'var/t981-haste-lease01.json';l=json.loads(p.read_text());assert l['status']=='held';l.update(status='released',ended_offline_epoch=612,released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),review='Unique real29/70MP/99/45/BC5to7 and six independent assets checks; normaloffline612. RawBC stats separately decoded; diagnostic list alias issue recorded, no cast replay.');p.write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
out=root/'docs/evidence/t981-haste-actual01';out.mkdir()
for p in src.glob('*.png'):shutil.copy2(p,out/p.name)
for p,n in [(src/'packets.ndjson','packets.ndjson'),(root/'var/t981-haste-lease01.json','lease.json'),(Path(__file__),'root-review-script.py')]:shutil.copy2(p,out/n)
for n,data in [('report.json',r),('asset-reviews.json',checks)]: (out/(n+'.gz')).write_bytes(gzip.compress(json.dumps(data,ensure_ascii=False).encode(),mtime=0))
review=dict(status='accepted_first_real29_self_cast_refresh_and_budget',source_commit=r['source_commit'],epoch=611,normal_offline=612,unique29_mp_debit=[915,845],original99=proof['success99'],original45=proof['start45'],original_bc=bcs,authoritative_budget=[5,7],protected_asset_checks=6,cancel_zero_POST=True,hard_refresh_zero_POST=True,diagnostic_issue='haste_authority stored BC stats list aliased final BD replay: final report can show MP867 beside rawBC845. Raw bytes and actual snapshot correct; strict original fields checked before mutation. Root separately decoded immutable BC above; fix pending, no resend.',limits=['No real movement segment, natural expiry, precise480000ms, failure0/14 or Windows acceptance','Independent fresh/recovery still pending','Pet vital persistence unresolved'])
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');(out/'manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in out.iterdir()if p.is_file()},indent=2)+'\n');print(json.dumps({k:review[k]for k in ('status','epoch','normal_offline','authoritative_budget','protected_asset_checks')},ensure_ascii=False))
