"""Independent bounded offline actual7 replay. No wrapper/main/transport executed."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import ast,hashlib,importlib,json,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1427';D=ROOT/'var/t1422-learning01'
sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=read(D/'report.json');rows=[json.loads(x)for x in(D/'packets.ndjson').read_text().splitlines()];runtime=read(ROOT/'var/t1422-runtime01.json');lease=read(ROOT/'var/t1422-lease01.json');active=read(ROOT/'var/t1422-lease01-active.json');rootaudit=read(D/'root-audit.json')
assert r['status']=='passed' and r['actual_game_server']is True and r['synthetic_events']is False and not r['errors'] and not r.get('failure')
assert sha(D/'packets.ndjson')==r['raw_sha256'];source=r['source_sha256'];assert source==runtime['driver_source_sha256'] and len(source)==583
manifest=read(D/'execution-source-members.json');assert len(manifest)==len(source) and {v['path']:v['sha256']for v in manifest}==source
archived={}
with tarfile.open(D/'execution-sources.tar.gz','r:gz')as t:
 members=t.getmembers();assert len(members)==len(source)and len({m.name for m in members})==len(source)
 assert sum(m.size for m in members)<128*1024*1024
 for m in members:
  assert m.isfile() and m.name in source and not Path(m.name).is_absolute() and '..'not in Path(m.name).parts
  data=t.extractfile(m).read();assert hashlib.sha256(data).hexdigest()==source[m.name]
  assert next(v['bytes']for v in manifest if v['path']==m.name)==len(data);archived[m.name]=data
# Git binding: every tracked blob present in execution source matches that commit.
tracked={}
for line in subprocess.check_output(['git','ls-tree','-r',r['source_commit']],cwd=ROOT).decode().splitlines():
 meta,name=line.split('\t',1);mode,typ,oid=meta.split()
 if name in source and typ=='blob':tracked[name]=oid
for name,oid in tracked.items():
 data=archived[name];assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid
assert r['source_commit']==runtime['execution_source_commit']==active['source_commit']==lease['source_commit']
# Import only pure replay modules, with actual execution bytes pinned.
for name in ('tests/browser/counter_learning_assets.py','gateway/skill_learning.py','gateway/skill_learning_profiles.py','tests/browser/live_owned_session.py'):
 assert sha(ROOT/name)==source[name]
import counter_learning_assets as a
from skill_learning import SkillLearningIntent
from skill_learning_profiles import profile
from npc import npc_dialog
one=lambda name:next(x['state']for x in r['steps']if x['step']==name)
fresh,before,result,reload,pre,recovered=map(one,('fresh_entry','before_learning_7','learning_result_7','counter_learning_reloaded','before_recovery','recovered'))
requests=r['requests'];paths=['/api/login','/api/characters/select','/api/npc/open']+['/api/npc/select']*4+['/api/skills/learn','/api/npc/close','/api/resync','/api/logout']
assert [q['path']for q in requests]==paths and all(type(q['http_status'])is int and q['http_status']==200 for q in requests)
assert requests[1]['body']['slot']==2 and requests[1]['body']['name']=='1707120702'
assert [q['body']['choice']for q in requests if q['path']=='/api/npc/select']==[53,72,88,121]
body=requests[7]['body'];assert body['skill']==7
# Raw menus independently decode to each corresponding actual public dialog.
menu=[];last=fresh['bridge_ms'];npcid=None
for label in ['npc_choice_1','npc_choice_53','npc_choice_72','npc_choice_88','npc_choice_121']:
 s=one(label);found=[q for q in a.prefix(s,rows)if q['received_ms']>last and q['data'].startswith('a7')];assert len(found)==1
 parsed=npc_dialog(bytes.fromhex(found[0]['data']));d=s['npc_session']['dialog'];assert all(a.equal(d[k],v)for k,v in parsed.items());assert d['resource']==267
 if npcid is None:npcid=d['npc']
 assert d['npc']==npcid;menu.append(dict(step=label,npc=npcid,revision=d['revision'],options=[v['id']for v in parsed['options']]));last=s['bridge_ms']
for i,q in enumerate(requests[3:7]):
 assert q['body']['npc_key']=='5:'+str(npcid) and q['body']['expected_resource']==267 and q['body']['choice']in menu[i]['options'] and q['body']['revision']==menu[i]['revision']
assert body['npc_key']=='5:'+str(npcid)and body['revision']==menu[-1]['revision'] and 201 in menu[-1]['options']
interval=[q for q in a.prefix(result,rows)if q['received_ms']>before['bridge_ms']]
business=[q for q in a.logical_rows(interval)if int(q['data'][:2],16)in (0x46,0xbe,0x49,0xa7)]
assert [int(q['data'][:2],16)for q in business]==[0x46,0xbe,0x49,0xa7]
model=SkillLearningIntent(body['request_id'],7,body['expected'],profile(7),sequence=0)
for i,q in enumerate(business,1):model.observe(bytes.fromhex(q['data']),sequence=i)
assert model.public()['status']=='confirmed';assert a.equal(dict(model.public(),epoch=871,npc_key=body['npc_key'],revision=body['revision']),result['skill_learning']['operation'])
proof=a.learning_proof(before,result,body,rows,skill=7);rootproof=a.learning_proof(r['root_learning_receipt']['before'],result,body,rows,skill=7)
assert a.raw_equal(proof,r['counter_learning_receipt']) and a.raw_equal(rootproof,r['root_learning_receipt'])
g=a.CounterLearningAssets(fresh,rows,skill=7);checks=[]
for step in r['steps']:
 s=step.get('state');name=step['step']
 if not s or s.get('world')is None or s['bridge_ms']<fresh['bridge_ms']:continue
 if name=='learning_result_7':g.receipt=rootproof
 checks.append(dict(step=name,proof=g.observe(s,rows,requests)))
assert fresh['epoch']==before['epoch']==result['epoch']==reload['epoch']==871 and recovered['epoch']==872
assert fresh['world']['player']['gold']==7982624 and recovered['world']['player']['gold']==7978624 and recovered['world']['skill_points']==fresh['world']['skill_points']==8
assert [x for x in recovered['world']['skills']if x not in fresh['world']['skills']]==[dict(skill=7,level=0,allocated_sp=0)]
assert recovered['skill_learning']['operation']['prior_session']is True
assert result['packet_counts']==reload['packet_counts']
assert sum(q['data'].startswith('49')for q in rows)==1 and not any(q['data'].startswith(('85','47','98','99'))for q in rows)
assert r['actual_moves']==0 and r['learning_cancel_zero_POST']is True and r['counter_learning_reload_zero_POST']is True
# Real return predecessor binds all actual referenced bytes; no live wrapper import.
ref=read(ROOT/'var/t1422-learning-reference.json');assert all(sha(ROOT/n)==h for n,h in ref['source_sha256'].items())
ret=read(ROOT/'var/t1422-return01/report.json');ra=read(ROOT/'var/t1422-return01/root-audit.json');rl=read(ROOT/'var/t1422-return01-lease.json')
assert ra['status']=='root_return_precondition_verified'and rl['status']=='released'and ra['report_sha256']==rl['report_sha256']==sha(ROOT/'var/t1422-return01/report.json')and ra['raw_sha256']==ret['raw_sha256']==sha(ROOT/'var/t1422-return01/packets.ndjson')
# Frozen wrapper pure prior mapping, which rechecks all pins and full assets.
tree=ast.parse(archived['var/t1422_learning.py']);nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('prior_reference','prior_fresh','predecessor_offline')]
from types import SimpleNamespace
from live_owned_session import require,stable_assets
from storage_pet import matches_transfer_record
env=dict(ROOT=ROOT,PRIOR_PINS=ref['source_sha256'],REFERENCE=ROOT/'var/t1422-learning-reference.json',PRIOR='var/t1422-return01/report.json',sha=sha,read=read,require=require,m=SimpleNamespace(CHARACTER='1707120702'),strict_equal=a.equal,stable_assets=stable_assets,matches_transfer_record=matches_transfer_record)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'frozen-pure-prior','exec'),env)
assert env['prior_fresh'](fresh)==r['prior_slot2_mapping'];env['predecessor_offline'](runtime['offline_state'])
# Auth metadata retained by root, not authentication secret bytes.
auth=r['authentication_boundaries'];assert len(auth)==1 and auth[0]['context']['epoch']==871 and auth[0]['context']['retry']==fresh['retry']
events=auth[0]['events'];assert all(events[i]['id']<events[i+1]['id']for i in range(len(events)-1))
assert any(e['type']=='login_status'and e['result']==1 and e['stage']=='manager_auth'for e in events)
assert requests[1]['body']['selection_id']==auth[0]['selection_id']
rb=r['root_boundaries'];assert len(rb)==1 and rb[0]['stage']=='post_resync' and rb[0]['proof']['accepted']is True and rb[0]['proof']['epoch']==872 and rb[0]['proof']['retry']==recovered['retry']
assert rb[0]['origin_close']==rb[0]['proof']['predecessor_close']==dict(epoch=871,complete=True,roles=['login','manager','zone'])
assert r['recovery_observations'][-1]['proof']==rb[0]['proof'] and r['recovery_observations'][-1]['transport']==recovered['transport']
t=r['terminal_state'];assert t['epoch']==873 and t['phase']=='offline' and t['world']is None and t['latest']==[] and not t['ready'] and not t['connected'] and t['pending']is None and t['retry']==recovered['retry']
assert t['transport']==dict(manager_login_result=None,zone_connections=0,zone_port=None,handoffs=[],last_close=dict(epoch=872,complete=True,roles=['login','manager','zone']))
assert not[q for q in rows if q['received_ms']>recovered['bridge_ms']]
assert r['normal_close_verified']is True and r['ended_offline']is True and r['root_action_required']is False
assert lease['status']=='released' and lease['normal_close_verified']is True and lease['offline_epoch']==873 and lease['report_sha256']==sha(D/'report.json')and lease['raw_sha256']==sha(D/'packets.ndjson')and lease['audit_sha256']==sha(D/'root-audit.json')
assert active['status']=='active'and all(lease[k]==v for k,v in active.items()if k!='status')
assert r['root_lease_sha256']==sha(ROOT/'var/t1422-lease01-active.json')and r['root_runtime_sha256']==sha(ROOT/'var/t1422-runtime01.json')and r['root_script_sha256']==source['var/t1422_learning.py']
assert rootaudit['report_sha256']==sha(D/'report.json')and rootaudit['raw_sha256']==sha(D/'packets.ndjson')and rootaudit['execution_source_archive_sha256']==sha(D/'execution-sources.tar.gz')
# Every imported file represented in source map remains byte-identical at replay.
imported=[]
for mod in list(sys.modules.values()):
 p=getattr(mod,'__file__',None)
 if p:
  try:name=str(Path(p).relative_to(ROOT))
  except ValueError:continue
  if name in source:assert sha(ROOT/name)==source[name];imported.append(name)
summary=dict(status='independent_single7_actual_verified',report_sha256=sha(D/'report.json'),raw_sha256=sha(D/'packets.ndjson'),archive_sha256=sha(D/'execution-sources.tar.gz'),source_count=len(source),lease_released=True,offline_epoch=873,source_commit=r['source_commit'],git_tracked_sources_verified=len(tracked),archive_only_source_count=len(source)-len(tracked),imported_pinned_source_count=len(set(imported)),raw_count=len(rows),logical_raw_count=len(a.logical_rows(rows)),requests=len(requests),moves=0,fresh_epoch=871,recovered_epoch=872,dynamic_npc_id=npcid,forward_choices=[1,53,72,88,121],gold_before=7982624,gold_after=7978624,sp_before=8,sp_after=8,new_skill=dict(skill=7,level=0,allocated_sp=0),full_snapshots_replayed=len(checks),raw_business=[dict(opcode=q['data'][:2],received_ms=q['received_ms'],data=q['data'])for q in business],complete_six_pet_assets=True,close_tail_rows=0,selected_save='not_observed_in_this_audit',skill_cast='not_performed',active_pet_vital_fixed=False,authentication_scope='retained metadata and transport boundaries checked; raw auth secret bytes intentionally unavailable')
(OUT/'replayed-proofs.json').write_text(json.dumps(dict(snapshots=checks,model_public=model.public(),menus=menu),ensure_ascii=False,indent=2)+'\n')
(OUT/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:summary[k]for k in ('status','report_sha256','raw_sha256','archive_sha256','source_count','git_tracked_sources_verified','full_snapshots_replayed','lease_released','offline_epoch')},indent=2))
