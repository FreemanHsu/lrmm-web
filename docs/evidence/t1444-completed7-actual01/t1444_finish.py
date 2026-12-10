from pathlib import Path
import datetime as dt,hashlib,importlib.util,json,sys,tarfile
R=Path('/Users/jun/Repos/lrmm-web');D=R/'var/t1444-completed01';sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('root_completed_finish',R/'var/t1444_completed.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
read=m.read;sha=m.sha;put=m.put
r=read(D/'report.json');rows=[json.loads(x)for x in(D/'packets.ndjson').read_text().splitlines()]
assert r['status']=='passed'and not r['errors']and not r.get('failure')and r['actual_game_server']is True and r['synthetic_events']is False
assert all(r[k]is True for k in ('normal_close_verified','ended_offline','source_hashes_stable','completed_reentry_verified','completed_recovery_verified','completed_refresh_zero_POST','zero_business'))
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert r['raw_sha256']==sha(D/'packets.ndjson')and m.sources()[1]==r['source_sha256']
with tarfile.open(D/'execution-sources.tar.gz','x:gz')as t:
 for n,h in sorted(r['source_sha256'].items()):
  assert not Path(n).is_absolute()and '..'not in Path(n).parts and sha(R/n)==h;t.add(R/n,arcname=n,recursive=False)
with tarfile.open(D/'execution-sources.tar.gz','r:gz')as t:
 members=t.getmembers();assert len(members)==len(r['source_sha256'])and {x.name for x in members}==set(r['source_sha256'])
 for x in members:assert x.isfile()and hashlib.sha256(t.extractfile(x).read()).hexdigest()==r['source_sha256'][x.name]
put(D/'execution-source-members.json',r['source_sha256'])
prior,last,oldrows=m.prior_reference();asset=m.module('completed_finish_assets',m.ASSET)
fresh=next(q['state']for q in r['steps']if q['step']=='fresh_entry');g=asset.CompletedSevenAssets(last,oldrows,fresh,rows);out=[]
for q in r['steps']:
 s=q['state']
 if s['epoch']<fresh['epoch']or not s.get('world')or s['bridge_ms']<fresh['bridge_ms']:continue
 out.append(dict(step=q['step'],proof=g.observe(s,rows,r['requests'][:2 if s['epoch']==fresh['epoch']else 3])))
final=r['steps'][-1]['state'];assert r['steps'][-1]['step']=='completed_before_close'and g.recovery_epoch==final['epoch']==fresh['epoch']+1
assert not [q for q in rows if q['epoch']==final['epoch']and q['received_ms']>final['bridge_ms']]
assert final['world']['player']['gold']==7978624 and final['world']['skill_points']==3 and [q for q in final['world']['skills']if q['skill']==7]==[dict(skill=7,level=1,allocated_sp=5)]
s=m.attest(read(m.DEPLOY));assert all(s[k]==r['terminal_state'][k]for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
assert s['epoch']==final['epoch']+1 and s['transport']['last_close']==dict(epoch=final['epoch'],complete=True,roles=['login','manager','zone'])
assert m.sources()[1]==r['source_sha256'];put(D/'offline-after.json',s);put(D/'root-replayed-assets.json',out)
a=dict(status='root_completed7_reentry_recovery_verified',report_sha256=sha(D/'report.json'),raw_sha256=sha(D/'packets.ndjson'),archive_sha256=sha(D/'execution-sources.tar.gz'),source_count=len(r['source_sha256']),raw_count=len(rows),fresh_epoch=fresh['epoch'],recovered_epoch=final['epoch'],offline_epoch=s['epoch'],full_assets=True,zero_business=True,hard_refresh_no_replay=True,completed_recovery=True,normal_close_verified=True,selected_save=False,active_pet_vital_fixed=False)
put(D/'root-audit.json',a)
l=read(m.LEASE);assert l['status']=='active'and r['root_lease_sha256']==sha(m.LEASE)
l.update(status='released',report_sha256=a['report_sha256'],raw_sha256=a['raw_sha256'],audit_sha256=sha(D/'root-audit.json'),normal_close_verified=True,offline_epoch=s['epoch'],ended_utc=dt.datetime.now(dt.timezone.utc).isoformat());put(R/'var/t1444-lease01.json',l)
print(json.dumps(a))
