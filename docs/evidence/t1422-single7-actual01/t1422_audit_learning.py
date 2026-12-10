"""Root read-only audit of the completed single7 actual, no game/SQL writes."""
from pathlib import Path
import hashlib,importlib.util,json,sys,tarfile,io,subprocess
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from counter_learning_assets import CounterLearningAssets,learning_proof,raw_equal
from live_owned_session import source_hashes
out=ROOT/'var/t1422-learning01';read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=read(out/'report.json');runtime=read(ROOT/'var/t1422-runtime01.json');rows=[json.loads(x) for x in (out/'packets.ndjson').read_text().splitlines()]
assert r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False and r['normal_close_verified'] is True and r['ended_offline'] is True and r['source_hashes_stable'] is True and not r['errors'] and not r.get('failure')
assert sha(out/'packets.ndjson')==r['raw_sha256']
source=r['source_sha256'];assert source==runtime['driver_source_sha256']
assert all(sha(ROOT/p)==h for p,h in source.items())
def one(name):
 v=[x['state'] for x in r['steps'] if x['step']==name];assert len(v)==1;return v[0]
fresh,before,result,reload,recovered=[one(n) for n in ['fresh_entry','before_learning_7','learning_result_7','counter_learning_reloaded','recovered']]
requests=r['requests'];expected=['/api/login','/api/characters/select','/api/npc/open']+['/api/npc/select']*4+['/api/skills/learn','/api/npc/close','/api/resync','/api/logout']
assert [q['path'] for q in requests]==expected and all(q['http_status']==200 for q in requests)
assert [q['body']['choice'] for q in requests if q['path']=='/api/npc/select']==[53,72,88,121]
body=next(q['body'] for q in requests if q['path']=='/api/skills/learn');assert body['skill']==7
proof=learning_proof(r['root_learning_receipt']['before'],result,body,rows,skill=7)
assert raw_equal(proof,r['root_learning_receipt'])
flow_proof=learning_proof(before,result,body,rows,skill=7);assert raw_equal(flow_proof,r['counter_learning_receipt'])
g=CounterLearningAssets(fresh,rows,skill=7);g.observe(before,rows,requests);g.receipt=proof
for name,s in [('result',result),('reload',reload),('recovered',recovered)]:g.observe(s,rows,requests)
assert fresh['epoch']==result['epoch']==reload['epoch']==871 and recovered['epoch']==872
assert all(s['world']['player']['gold']==fresh['world']['player']['gold']-4000 for s in [result,reload,recovered])
assert all(s['world']['skill_points']==fresh['world']['skill_points'] for s in [result,reload,recovered])
assert r['learning_cancel_zero_POST'] is True and r['counter_learning_reload_zero_POST'] is True and r['recovery_verified'] is True
terminal=r['terminal_state'];assert terminal['phase']=='offline' and terminal['epoch']==873 and terminal['world'] is None and not terminal['connected'] and terminal['pending'] is None and not terminal['latest']
assert terminal['transport']==dict(manager_login_result=None,zone_connections=0,zone_port=None,handoffs=[],last_close=dict(epoch=872,complete=True,roles=['login','manager','zone']))
tail=[q for q in rows if q['received_ms']>recovered['bridge_ms']]
assert tail==[],'Unreviewed close tail'
archive=out/'execution-sources.tar.gz';assert not archive.exists()
files=[]
with tarfile.open(archive,'w:gz') as tar:
 for name,h in sorted(source.items()):
  data=(ROOT/name).read_bytes();assert hashlib.sha256(data).hexdigest()==h
  info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o600;info.mtime=0;tar.addfile(info,io.BytesIO(data));files.append(dict(path=name,bytes=len(data),sha256=h))
assert all(sha(ROOT/p)==h for p,h in source.items())
(out/'execution-source-members.json').write_text(json.dumps(files,indent=2)+'\n')
audit=dict(status='root_single7_actual_verified',report_sha256=sha(out/'report.json'),raw_sha256=sha(out/'packets.ndjson'),source_count=len(files),execution_source_archive_sha256=sha(archive),raw_count=len(rows),request_count=len(requests),fresh_epoch=871,recovered_epoch=872,offline_epoch=873,gold_before=fresh['world']['player']['gold'],gold_after=recovered['world']['player']['gold'],sp_unchanged=recovered['world']['skill_points'],new_skill=dict(skill=7,level=0,allocated_sp=0),normal_close_verified=True,one_learning=True,hard_refresh_no_replay=True,recovery_no_replay=True,complete_six_pocket_assets=True,close_tail_empty=True,selected_save='not_yet_observed',active_pet_vital_fixed=False)
assert not (out/'root-audit.json').exists()
(out/'root-audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(audit))
