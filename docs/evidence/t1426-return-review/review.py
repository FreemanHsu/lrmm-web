"""T1426 offline actual audit. No root wrapper import/attest or live transport."""
from pathlib import Path
import ast,copy,gzip,hashlib,importlib.util,io,json,subprocess,sys,tarfile
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1426';ARC=ROOT/'docs/evidence/t1422-return-actual01';ACT=ROOT/'var/t1422-return01'
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(p.read_text())
canon=lambda v:json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))
require=lambda v,m:None if v else (_ for _ in ()).throw(AssertionError(m))
r=read(ACT/'report.json');rows=[json.loads(l)for l in (ACT/'packets.ndjson').read_text().splitlines()if l]
require(r['status']=='observed_return057_requires_root_review' and r['errors']==[] and 'failure' not in r and r['normal_close_verified'] is True and r['ended_offline'] is True and r['source_hashes_stable'] is True,'Original run result')
require(sha((ACT/'packets.ndjson').read_bytes())==r['raw_sha256'],'Original raw SHA')
require(gzip.decompress((ARC/'report.json.gz').read_bytes())==(ACT/'report.json').read_bytes(),'Archived report bytes')
for name in ('packets.ndjson','root-audit.json'):require((ARC/name).read_bytes()==(ACT/name).read_bytes(),'Archived actual differs '+name)
require(read(ARC/'source-sha256.json')==r['source_sha256'],'Archive member manifest')
source=r['source_sha256'];overlay=OUT/'execution';overlay.mkdir(exist_ok=True)
with tarfile.open(ARC/'execution-sources.tar.gz')as archive:
 members=archive.getmembers();require(len(members)==len(source)==574 and len({x.name for x in members})==574,'Exact574 members')
 require({x.name for x in members}==set(source),'Exact source membership')
 for member in members:
  name=member.name;require(member.isfile() and not Path(name).is_absolute() and '..' not in Path(name).parts,'Regular bounded source member')
  require(not any(v in name.lower() for v in ('system.dat','credentials.json','.env','saved_login')),'No private file may be materialized')
  data=archive.extractfile(member).read();require(sha(data)==source[name],'Source member SHA '+name)
  dest=overlay/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
# Source commit, not current edited HEAD, anchors tracked members.
tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
names=sorted(set(source)&tracked)
batch=subprocess.run(['git','cat-file','--batch'],cwd=ROOT,input=''.join(r['source_commit']+':'+p+'\n'for p in names).encode(),stdout=subprocess.PIPE,check=True).stdout
stream=io.BytesIO(batch)
for name in names:
 header=stream.readline().decode().split();require(len(header)==3 and header[1]=='blob','Git blob header '+name)
 data=stream.read(int(header[2]));require(stream.read(1)==b'\n'and sha(data)==source[name],'Tracked execution blob '+name)
require(not stream.read(),'No extra Git objects')
(OUT/'source-audit.json').write_text(json.dumps({'source_commit':r['source_commit'],'members':574,'tracked_git_blobs':len(names),'untracked_archive_bound':len(source)-len(names),'archive_sha256':sha((ARC/'execution-sources.tar.gz').read_bytes()),'source_sha256':source},indent=2)+'\n')
# Non-secret tracked static protocol table is outside the Python source tar;
# bind this auxiliary offline import dependency to the actual runtime pin.
rt=read(ARC/'t1422-return01-runtime.json')
static_path='gateway/cipher-table.json'
static_bytes=subprocess.check_output(['git','show',r['source_commit']+':'+static_path],cwd=ROOT)
def find_pin(v):
 if isinstance(v,dict):
  if static_path in v:return v[static_path]
  for x in v.values():
   found=find_pin(x)
   if found:return found
 return None
require(sha(static_bytes)==find_pin(rt),'Runtime static protocol table SHA')
(overlay/static_path).write_bytes(static_bytes)
(OUT/'auxiliary-import-dependency.json').write_text(json.dumps({'path':static_path,'sha256':sha(static_bytes),'source':'recorded source_commit Git blob + archived actual runtime pin','not_a_tar_member':True},indent=2)+'\n')
# Import only bounded pure assets from verified execution files; never wrapper.
sys.dont_write_bytecode=True;sys.path[:0]=[str(overlay/'tests/browser'),str(overlay/'gateway')]
spec=importlib.util.spec_from_file_location('t1426_original_return_assets',overlay/'var/t1419/return_assets.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
def one(name):
 q=[v['state']for v in r['steps']if v['step']==name];require(len(q)==1,'Unique snapshot '+name);return q[0]
fresh,cancel,before,after,last=[one(n)for n in ('return_fresh','return_cancelled','return_before','return_candidate_unvalidated','return_final')]
requests=r['requests'];require([q['path']for q in requests]==['/api/login','/api/characters/select','/api/inventory/use-return-scroll','/api/logout']and all(q['http_status']==200 for q in requests),'Four exact POSTs')
require(requests[0]['body']=={'select_character':True}and requests[1]['body']['slot']==2 and requests[1]['body']['name']=='1707120702'and requests[3]['body']=={},'Selected role/normal close bodies')
fp=a.fresh_proof(fresh,rows);require(canon(fp)==canon(r['fresh_entry']),'Fresh full original entry')
oldr=read(overlay/'var/t1400-dye808-actual01/report.json');prior=next(v['state']for v in oldr['steps']if v['step']=='root_final808')
require(canon(a.prior_mapping(prior,fresh,rows))==canon(r['prior808_mapping']),'Complete808 prior mapping')
for x,y in ((fresh,cancel),(cancel,before),(after,last)):a.idle_proof(x,y,rows)
proof=a.return_proof(before,after,requests[2]['body'],rows)
require(canon(proof)==canon(r['return_assets']),'Full original actual return proof')
require(canon(proof['receipt'])==canon(r['return_receipt']),'Actual receipt')
require(canon(proof['return_raw'])==canon(r['return_raw']),'Actual raw proof')
require(fresh['epoch']==before['epoch']==868 and after['epoch']==last['epoch']==869 and after['world']['map']=='057'and after['world']['player']['cell']==[88,111],'Actual destination')
require(before['world']['inventory']['pocket']['1']['count']==98 and after['world']['inventory']['pocket']['1']['count']==97,'Only one source unit')
require(before['world']['inventory']['pocket']['0']==after['world']['inventory']['pocket']['0']and before['world']['inventory']['pocket']['0']['item']==8326,'Full8326 exact')
require(before['world']['player']['gold']==after['world']['player']['gold']==7982624 and before['world']['player']['color']==after['world']['player']['color']==22176,'GP/color')
require(before['world']['skills']==after['world']['skills']and before['world']['skill_points']==after['world']['skill_points']==8 and not any(s['skill']==7 for s in after['world']['skills']),'Full old skills/no7')
# Root transition proof recomputed from actual counters/transport; B0 has no retry.
old,new=before['transport'],after['transport'];delta=lambda k:after['packet_counts'].get(k,0)-before['packet_counts'].get(k,0)
b1=delta('zone:receive:177')
require(b1==0 and before['retry']==after['retry']and new==old,'Actual same-client same-zone B0')
require(delta('zone:receive:176')==1 and delta('zone:receive:103')==6 and all(delta(k)==1 for k in ('zone:receive:102','zone:receive:104','zone:receive:67','zone:send:105')),'Original B0/six67/entry counters')
require(delta('zone:send:100')==delta('zone:receive:101')==0,'No B1 handshake')
require(len(rows)==42 and not[q for q in rows if q['received_ms']>last['bridge_ms']],'Empty final raw tail')
require(a.entry.command_writes(fresh)==a.entry.command_writes(cancel)==a.entry.command_writes(before),'Cancel zero command')
require(not[q for q in rows if fresh['bridge_ms']<q['received_ms']<=cancel['bridge_ms'] and q['data'].startswith(('85','b0'))],'Cancel no source/transition')
t=r['terminal_state'];require(t['epoch']==870 and t['retry']==last['retry']and t['phase']=='offline'and t['connected']is False and t['world']is None and t['latest']==[] and t['ready']is False and t['pending']is None,'Final offline')
require(t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]and t['transport']['last_close']=={'epoch':868,'complete':True,'roles':['login','manager','zone']},'Original attempt868 complete close')
audit=read(ACT/'root-audit.json');lease=read(ROOT/'var/t1422-return01-lease.json')
require(audit['report_sha256']==lease['report_sha256']==sha((ACT/'report.json').read_bytes()) and audit['raw_sha256']==lease['raw_sha256']==r['raw_sha256'] and lease['audit_sha256']==sha((ACT/'root-audit.json').read_bytes()),'Root audit/release SHA')
require(audit['status']=='root_return_precondition_verified'and lease['status']=='released'and lease['normal_close_verified']is True and lease['offline_epoch']==870,'Root audit and release status')
require(canon(audit['return_assets'])==canon(proof),'Root audit proof independently matches')
# Preserve distinction: numeric strict_equal rejects float metadata by contract;
# canonical JSON compares actual original values exactly, no rounding/tolerance.
strict=a.common.equal
require(strict(proof,r['return_assets'])is False and canon(proof)==canon(r['return_assets']),'Reproduce root strict_equal/float assumption')
result={'status':'independent_return_precondition_verified','scope':'offline actual source/raw/assets/recorded close review, no live attest or SQL','report_sha256':sha((ACT/'report.json').read_bytes()),'raw_sha256':r['raw_sha256'],'actual_run_status':r['status'],'actual_run_errors':r['errors'],'root_audit_script_failure':'strict_equal rejected original finite float metadata; reproduced separately; actual run unchanged','source_archive_verified':574,'tracked_git_blob_verified':len(names),'untracked_archive_sha_bound':len(source)-len(names),'raw_count':42,'requests':4,'epochs':[868,869,870],'complete_close_attempt':868,'destination':{'map':'057','cell':[88,111]},'source_count_before':98,'source_count_after':97,'gold_before_after':7982624,'SP_before_after':8,'skills_unchanged':after['world']['skills'],'six_pet_wire_changes':proof['pet_wire_changes'],'inventory8326_exact':True,'cancel_zero_POST':'unique total return POST occurs after cancel; zero cancel packet/send delta','B1_observed':0,'tail':[],'selected_save_verified':False,'skill7_learned':False,'vital_rollback_fixed':False}
(OUT/'audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in result.items()if k!='six_pet_wire_changes'},indent=2,ensure_ascii=False))
