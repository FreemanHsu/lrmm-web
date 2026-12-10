"""T1362 read-only actual evidence reconstruction; no wrapper/transport imports."""
import sys,json,hashlib,tarfile,subprocess,collections
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'var/t1362'; A=ROOT/'var/t1360-learning01'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
r=read(A/'report.json'); rows=[json.loads(x) for x in (A/'packets.ndjson').read_text().splitlines()]; members=read(A/'execution-source-members.json')
assert len(members)==len(r['source_sha256'])==581
assert sha(A/'packets.ndjson')==r['raw_sha256']
assert {x['path']:x['sha256'] for x in members}==r['source_sha256']
with tarfile.open(A/'execution-sources.tar.gz') as tf:
 mm=tf.getmembers(); assert len(mm)==581 and all(x.isfile() and not x.name.startswith('/') and '..' not in Path(x.name).parts for x in mm)
 assert set(x.name for x in mm)==set(r['source_sha256'])
 for x in mm:
  data=tf.extractfile(x).read(); declared=next(v for v in members if v['path']==x.name)
  assert len(data)==declared['bytes'] and hashlib.sha256(data).hexdigest()==declared['sha256']
assert all((ROOT/p).is_file() and sha(ROOT/p)==h for p,h in r['source_sha256'].items())
# Independent Git tracked source binding; archive remains authority for var/evidence absent in commit.
commit=r['source_commit']; tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines())
matched=[]; archived_only=[]
for p,h in r['source_sha256'].items():
 if p not in tracked:archived_only.append(p);continue
 data=subprocess.check_output(['git','show',commit+':'+p],cwd=ROOT)
 assert hashlib.sha256(data).hexdigest()==h,p
 matched.append(p)
sys.path.insert(0,str(ROOT/'tests/browser'))
import counter_learning_assets as h
steps={x['step']:x['state'] for x in r['steps']}; fresh=steps['fresh_entry']; learned=steps['learning_result_3']; recovered=steps['recovered']; rec=r['root_learning_receipt']
counter=r['counter_learning_receipt']
assert all(counter[k]==rec[k] for k in ('body','after','receipt','raw'))
assert h.learning_proof(counter['before'],counter['after'],counter['body'],rows)==counter
assert h.learning_proof(rec['before'],rec['after'],rec['body'],rows)==rec
# Independent packet arithmetic and local model replay (ordinal is not actual RX sequence).
logical=[]; dup=[]
for i,row in enumerate(rows):
 if i and row['data'].startswith('46') and {k:v for k,v in rows[i-1].items() if k!='redactions'}==row and rows[i-1].get('redactions')==[]:
  dup.append([i,i+1]);continue
 logical.append((i+1,row))
assert len(dup)==3 and len(logical)==67
business=[(i,x) for i,x in logical if x['epoch']==848 and rec['before']['bridge_ms']<x['received_ms']<=rec['after']['bridge_ms']]
assert [x['data'][:2] for _,x in business]==['46','be','49','a7']
assert h.skill_points(bytes.fromhex(business[0][1]['data']))==8
assert int.from_bytes(bytes.fromhex(business[1][1]['data'])[1:],'little')==7982824
assert bytes.fromhex(business[2][1]['data'])==bytes.fromhex('490300000000000000')
intent=h.SkillLearningIntent(rec['body']['request_id'],3,rec['body']['expected'],h.profile(3),sequence=0)
for seq,(_,x) in enumerate(business,1):intent.observe(bytes.fromhex(x['data']),sequence=seq)
op=intent.public();op.update(epoch=848,npc_key=rec['body']['npc_key'],revision=rec['body']['revision'])
assert op==rec['receipt'] and op['status']=='confirmed'
# Check all recorded complete states, not only final booleans.
checker=h.CounterLearningAssets(fresh,rows); checks=[]
for x in r['steps']:
 s=x['state']
 if s['bridge_ms']<fresh['bridge_ms']:continue
 if s['bridge_ms']>=rec['after']['bridge_ms']:checker.receipt=deepcopy(rec)
 proof=checker.observe(s,rows,requests=r['requests']);checks.append({'step':x['step'],'epoch':s['epoch'],'raw_count':proof['raw_count']})
# Independent full stable-asset comparison: only gold and one skill row differ.
def stable(s):return h.stable_assets(s['world'])
base=stable(fresh); expect=deepcopy(base);expect['player']['gold']-=4000;expect['skills'].append({'skill':3,'level':0,'allocated_sp':0});expect['skills'].sort(key=lambda v:v['skill'])
for s in [learned,steps['counter_learning_reloaded'],recovered]:
 actual=stable(s);actual['skills'].sort(key=lambda v:v['skill']);assert actual==expect
pet_deltas={}
for key,p in fresh['world']['pets'].items():
 assert p==learned['world']['pets'][key]
 a=bytes.fromhex(p['record_hex']);b=bytes.fromhex(recovered['world']['pets'][key]['record_hex']);assert len(a)==len(b)==120
 diffs=[i for i,(aa,bb) in enumerate(zip(a,b)) if aa!=bb];assert set(diffs)<=set(range(96,100));pet_deltas[key]=diffs
assert len(pet_deltas)==6
# Full entry proofs bind all role/quest/inventory/skills/pet bytes, with no recovery learning response.
entry_counts={str(e):dict(collections.Counter(x['data'][:2] for _,x in logical if x['epoch']==e)) for e in (848,849)}
assert not any(x['data'][:2] in ['49','be'] for _,x in logical if x['epoch']==849)
assert not any(x['received_ms']>recovered['bridge_ms'] for x in rows)
req=r['requests'];assert all(x['http_status']==200 for x in req)
assert [x['path'] for x in req]==['/api/login','/api/characters/select','/api/npc/open']+['/api/npc/select']*4+['/api/skills/learn','/api/npc/close','/api/resync','/api/logout']
assert [x['body']['choice'] for x in req if x['path']=='/api/npc/select']==[53,72,84,121]
assert next(x['body'] for x in req if x['path']=='/api/skills/learn')==rec['body']
assert learned['packet_counts']==steps['counter_learning_reloaded']['packet_counts']
assert learned['packet_counts']['zone:send:166']==6
assert recovered['packet_counts'].get('zone:send:166',0)==0
assert all(x['state']['packet_counts'].get('zone:send:116',0)==0 for x in r['steps'])
assert r['counter_learning_reload_zero_POST'] is True and r['learning_cancel_zero_POST'] is True
assert recovered['skill_learning']['operation']==dict(op,prior_session=True)
# Terminal transport is compared as the actual complete dict, retaining manager_login_result=None.
terminal=r['terminal_state']; offline=read(ROOT/'var/t1360-offline-after01.json')
for s in (terminal,offline):
 assert s['epoch']==850 and s['phase']=='offline' and not s['ready'] and not s['connected'] and s['world'] is None and s['pending'] is None and s['latest']==[]
 assert s['transport']=={'last_close':{'epoch':849,'complete':True,'roles':['login','manager','zone']},'manager_login_result':None,'zone_port':None,'zone_connections':0,'handoffs':[]}
rb=r['root_boundaries'];assert len(rb)==1 and rb[0]['stage']=='post_resync';proof=rb[0]['proof'];assert proof['accepted'] is True and proof['epoch']==849 and proof['retry']==1 and not proof['extra_used']
assert proof['actual_closes']=={'848':{'epoch':848,'complete':True,'roles':['login','manager','zone']}}
assert proof['manager_results']==[{'epoch':849,'id':190,'result':1}]
lease=read(ROOT/'var/t1360-lease01.json');active=read(ROOT/'var/t1360-lease01-active.json');runtime=read(ROOT/'var/t1360-runtime01.json')
from datetime import datetime
assert datetime.fromisoformat(active['issued_at_utc'])<=datetime.fromisoformat(r['observed_start_utc'])<datetime.fromisoformat(r['observed_end_utc'])<=datetime.fromisoformat(active['expires_at_utc'])
assert datetime.fromisoformat(lease['released_at_utc'])>=datetime.fromisoformat(r['observed_end_utc'])
assert active['slot']==2 and active['character']=='1707120702' and active['before_offline_epoch']==847
assert active['status']=='active' and lease['status']=='released' and lease['offline_epoch']==850
for k,v in active.items():
 if k!='status':assert lease[k]==v,k
for k,p in [('report_sha256',A/'report.json'),('raw_sha256',A/'packets.ndjson'),('root_audit_sha256',A/'root-audit.json')]:assert lease[k]==sha(p)
assert r['root_lease_sha256']==sha(ROOT/'var/t1360-lease01-active.json') and r['root_runtime_sha256']==sha(ROOT/'var/t1360-runtime01.json')==lease['runtime_sha256']
assert runtime['execution_source_commit']==commit and runtime['source_commit'].startswith('bc78a243')
assert runtime['deployment_sha256']==sha(ROOT/'var/t1360-deployment01.json')
assert r['root_script_sha256']==lease['wrapper_sha256']==sha(ROOT/'var/t1360_counter_learning.py')
loaded=[]
for p,digest in runtime['source_sha256'].items():
 data=subprocess.check_output(['git','show',runtime['source_commit']+':'+p],cwd=ROOT)
 assert hashlib.sha256(data).hexdigest()==digest;loaded.append(p)
out={'status':'independent_local_evidence_verified','actual_report_status':r['status'],'report_sha256':sha(A/'report.json'),'raw_sha256':sha(A/'packets.ndjson'),'archive_sha256':sha(A/'execution-sources.tar.gz'),'members_sha256':sha(A/'execution-source-members.json'),'source_count':581,'git_execution_commit':commit,'tracked_git_matches':len(matched),'archive_only_paths':archived_only,'loaded_commit':runtime['source_commit'],'loaded_git_source_matches':len(loaded),'raw_rows':len(rows),'logical_packets':len(logical),'duplicate_46_line_pairs':dup,'business_proofs':[{'line':i,'epoch':x['epoch'],'received_ms':x['received_ms'],'opcode':x['data'][:2],'body_hex':x['data']} for i,x in business],'entry_opcode_counts':entry_counts,'checked_snapshots':checks,'pet_raw_changed_offsets':pet_deltas,'owner_stats_before':fresh['world']['player']['stats'],'owner_stats_after':recovered['world']['player']['stats'],'gp':[7986824,7982824],'sp':[8,8],'skill_added':{'skill':3,'level':0,'allocated_sp':0},'post_count':len(req),'moves':0,'tail_packets_after_recovered_snapshot':0,'offline_epoch':850,'last_closed_epoch':849,'lease_released':True,'selected_sql_save_observed':False,'global_active_vital_debt_resolved':False,'limitations':['Authentication/close evidence is filtered recorded metadata, not independent socket observation.','Raw capture is a whitelist, not all network bytes; 46 duplicate classification uses proven capture shape.','Cancel/reload zero POST derives recorded browser request journal, not a network capture.','Pure production parsers/model reused; full independent protocol implementation not attempted.']}
(OUT/'audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:out[k] for k in ['status','source_count','tracked_git_matches','loaded_git_source_matches','logical_packets','post_count','pet_raw_changed_offsets']},ensure_ascii=False))
