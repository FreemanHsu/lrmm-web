"""Independent local metadata/archive/continuity supplement; no live imports."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import ast,hashlib,json,sys,tarfile,subprocess
from datetime import datetime
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1404';ACT=ROOT/'var/t1400-dye808-actual01'
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from live_owned_session import stable_assets
from storage_pet import matches_transfer_record
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
canon=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def require(v,m):
 if not v:raise AssertionError(m)
r=read(ACT/'report.json');out=read(OUT/'replay01.json');rows=[json.loads(x)for x in (ACT/'packets.ndjson').read_text().splitlines()]
assert out['report_sha256']==sha(ACT/'report.json') and out['raw_sha256']==sha(ACT/'packets.ndjson')
steps={q['step']:q['state']for q in r['steps']};fresh=steps['dye808_fresh'];final=steps['root_final808'];terminal=r['terminal_state']
# Pin all archive members directly to the ORIGINAL report source map, not root audit.
archive=ACT/'execution-sources.tar.gz';members=read(ACT/'execution-source-members.json');declared={x['path']:x for x in members}
assert len(declared)==len(members)==len(r['source_sha256'])==593
with tarfile.open(archive,'r:gz')as tf:
 entries=tf.getmembers();assert len(entries)==593 and len({x.name for x in entries})==593
 assert {x.name for x in entries}==set(r['source_sha256'])==set(declared)
 assert sum(x.size for x in entries)<128*1024*1024
 for e in entries:
  assert e.isfile() and not Path(e.name).is_absolute() and '..'not in Path(e.name).parts
  data=tf.extractfile(e).read();assert len(data)==declared[e.name]['bytes']==e.size
  assert hashlib.sha256(data).hexdigest()==r['source_sha256'][e.name]==declared[e.name]['sha256']
# Read-only tracked source relation to the execution commit; untracked evidence bound by tar/SHA.
tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
tracked_names=sorted(set(r['source_sha256'])&tracked)
proc=subprocess.run(['git','cat-file','--batch'],cwd=ROOT,input=''.join(r['source_commit']+':'+p+'\n'for p in tracked_names).encode(),capture_output=True,check=True)
data=proc.stdout;offset=0
for p in tracked_names:
 end=data.index(b'\n',offset);header=data[offset:end].split();assert header[1]==b'blob';size=int(header[2]);blob=data[end+1:end+1+size];offset=end+size+2
 assert hashlib.sha256(blob).hexdigest()==r['source_sha256'][p],p
assert offset==len(data)
# Independently compare prior successful 807 final assets to this fresh 808 entry.
prior_path=ROOT/'var/t1387-dye807-prepared01/report.json'
assert sha(prior_path)=='5b88ba733e8bd43786385b18e7ca7935dc8a2ad2fa01494b5290d5691c7fb670'
prior=read(prior_path);assert prior['status']=='passed'
before=next(q['state'] for q in prior['steps'] if q['step']=='root_final807')
assert canon(stable_assets(before['world']))==canon(stable_assets(fresh['world']))
assert before['world']['synthesis_techniques']==fresh['world']['synthesis_techniques']
assert before['world']['player']['stats']==fresh['world']['player']['stats'] and before['world']['player']['budget']==fresh['world']['player']['budget']
assert before['latest'][0]['target']==fresh['world']['player']['cell']
assert all(matches_transfer_record(v['record_hex'],fresh['world']['pets'][k]['record_hex']) for k,v in before['world']['pets'].items())
assert sha(ROOT/'var/t1377-dye807-actual01/report.json')=='abc0c97a08c9196bda44a638be6459b03f34d4ea001c9a4e4946fe57c70c3517'
assert read(ROOT/'var/t1377-dye807-actual01/report.json')['status']=='failed'
# Actual captured packet detail, before/after entry full replay was done by audit_prepared.
business=[q for q in rows if q['data'][:2]in ('85','be','fc')];assert [q['data']for q in business]==['850d01280301000000000000000000','be20ce7900','fc00a056','850d00']
assert all(q['epoch']==fresh['epoch']for q in business)
assert fresh['packet_counts'].get('zone:send:132',0)==0 and steps['dye808_reloaded']['packet_counts']['zone:send:132']==1 and not final['packet_counts'].get('zone:send:132',0)
# Bounded read of existing sanitized event journal; retain only auth metadata.
journal=ROOT/'var/standalone-events.ndjson';offset=r['authentication_journal_offset'];size=journal.stat().st_size
assert 0<=size-offset<=16*1024*1024
allowed=('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes','selection')
metadata=[]
with journal.open('rb')as f:
 f.seek(offset)
 for line in f:
  v=json.loads(line)
  if v.get('id',0)>terminal['last_event_id']:break
  if v.get('type')in ('phase','protocol','login_status','character_selection'):
   assert v['bridge_ms']<=terminal['bridge_ms']
   safe={k:v[k]for k in allowed if k in v}
   if isinstance(safe.get('selection'),dict):safe['selection']={k:safe['selection'][k]for k in ('epoch','selection_id','status')}
   metadata.append(safe)
assert all(metadata[i]['id']<metadata[i+1]['id']for i in range(len(metadata)-1))
byid={e['id']:e for e in metadata}
for boundary in r['authentication_boundaries']:
 assert boundary['context']['epoch']==859 and boundary['context']['retry']==0 and not boundary['cleanup_only']
 for event in boundary['events']:assert all(byid[event['id']].get(k)==v for k,v in event.items())
 assert any(e['type']=='login_status'and e.get('stage')=='manager_auth'and e.get('shape')=='valid'and e.get('result')==1 for e in boundary['events'])
# Extract only existing pure auth_progress; do not import any execution wrapper.
source=(ROOT/'tests/browser/test_quest2_return_submit_live.py').read_text();node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='auth_progress')
ns=dict(require=require,deepcopy=deepcopy);exec(compile(ast.Module(body=[node],type_ignores=[]),'<pure auth_progress>','exec'),ns)
bounds={q['stage']:q for q in r['dye807_boundary_states']};pre=bounds['resync_before']['after'];after=bounds['recovered']['after'];record=r['root_boundaries'][0]
events=[v for v in metadata if pre['last_event_id']<v['id']<=after['last_event_id'] and v['type']in ('phase','protocol','login_status')]
proof=ns['auth_progress'](after,events,{},start_epoch=pre['epoch']+1,start_retry=pre['retry']+1,origin_close=record['origin_close'],expected_map='111',expected_character='1707120702')
assert canon(proof)==canon(record['proof'])
assert any(e['type']=='phase'and e.get('phase')=='offline'and e['epoch']==861 for e in metadata)
(OUT/'filtered-auth-metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
# Runtime/lease/offline are read-only actual originals; no attestation function is invoked.
rt=read(ROOT/'var/t1400-runtime01.json');active=read(ROOT/'var/t1400-lease01-active.json');release=read(ROOT/'var/t1400-lease01.json');offline=read(ROOT/'var/t1400-offline-after01.json')
assert sha(ROOT/'var/t1400-runtime01.json')==r['root_runtime_sha256']==active['runtime_sha256']
assert sha(ROOT/'var/t1400-lease01-active.json')==r['root_lease_sha256']
assert active['wrapper_sha256']==r['root_script_sha256']==r['source_sha256']['var/t1400_dye808_root.py']
assert active['source_commit']==rt['execution_source_commit']==r['source_commit']
assert rt['driver_source_sha256']==r['source_sha256']
assert rt['offline_state']['epoch']==active['before_offline_epoch']==858
assert rt['offline_state']['phase']=='offline' and not rt['offline_state']['world']
deploy=read(ROOT/'var/t1400-deployment01.json');startup=read(ROOT/'var/t1400-startup01.json');stop=read(ROOT/'var/t1400-stop-after.json');stopbefore=read(ROOT/'var/t1400-stop-before.json')
assert rt['deployment_sha256']==sha(ROOT/'var/t1400-deployment01.json')
assert deploy['startup_record_sha256']==rt['startup_record_sha256']==sha(ROOT/'var/t1400-startup01.json')
assert {k:v for k,v in deploy['offline_state'].items() if k!='bridge_ms'}=={k:v for k,v in rt['offline_state'].items() if k!='bridge_ms'}
assert deploy['offline_state']['bridge_ms']<rt['offline_state']['bridge_ms']
assert startup['predecessor_stop_sha256']==deploy['predecessor_stop_sha256']==sha(ROOT/'var/t1400-stop-after.json')
assert stop['before_sha256']==sha(ROOT/'var/t1400-stop-before.json')
assert stopbefore['offline_state']['epoch']==prior['terminal_state']['epoch']==857
assert stopbefore['offline_state']['transport']==prior['terminal_state']['transport']
assert rt['gateway_pid']==active['gateway_pid']==r['gateway_pid_attested']
assert (active['slot'],active['character'],active['max_seconds'],active['max_moves'],active['max_purchase'],active['max_dye'],active['max_gp'],active['max_resync'])==(2,'1707120702',300,12,1,1,500,1)
issued=datetime.fromisoformat(active['issued_at_utc']);expires=datetime.fromisoformat(active['expires_at_utc'])
assert active['status']=='active' and active['phase']=='dye808' and (expires-issued).total_seconds()==300
assert issued<=datetime.fromisoformat(r['observed_start_utc'])<datetime.fromisoformat(r['observed_end_utc'])<=expires
assert release['actual_purchase_count']==release['actual_dye_count']==release['actual_resync_count']==1 and release['actual_gp_spent']==100
for k,v in active.items():
 if k!='status':assert release[k]==v

assert release['status']=='released' and release['report_sha256']==out['report_sha256'] and release['raw_sha256']==out['raw_sha256'] and release['normal_close_verified'] is True
for k in ('mode','phase','epoch','retry','entry_generation','ready','connected','world','latest','pending','transport'):assert offline[k]==terminal[k]
assert offline['epoch']==release['offline_epoch']==861
assert sha(archive)=='a873bacf049e397902393c7665713bc7bf1184e1f81a755866ca262efe7847c0'
assert r['source_commit']=='04c9e6cea16483b7b15a5ee2e72ac6931734b8fc'
out.update(status='independent808_actual_verified',archive_sha256=sha(archive),source_count=593,archive_members_verified=593,git_tracked_members_verified=len(tracked_names),untracked_members_bound_by_archive=593-len(tracked_names),lease_released=True,source_archive_verified_here=True,lease_release_verified_here=True,actual_business_raw=business,prior_failed_preserved=True,prior_fresh_mapping_verified=True,authentication_recomputed=proof,filtered_metadata_sha256=sha(OUT/'filtered-auth-metadata.json'),runtime_sha256=sha(ROOT/'var/t1400-runtime01.json'),active_lease_sha256=sha(ROOT/'var/t1400-lease01-active.json'),release_sha256=sha(ROOT/'var/t1400-lease01.json'),offline_after_sha256=sha(ROOT/'var/t1400-offline-after01.json'),visual_review_here=False)
out['limitations']=['Original packet/model and captured public snapshot evidence, no independent network capture.','Authentication recomputed from filtered local original metadata; credentials never read.','Zero POST follows actual guarded request journal/counts, not an independent browser network recording.','Root separately inspected PNGs; this audit does not claim visual inspection.','No SQL selected-save observation or global active-pet vital persistence claim.']
assert sha(ACT/'report.json')==out['report_sha256'];assert sha(ACT/'packets.ndjson')==out['raw_sha256']
(OUT/'audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k]for k in ('status','report_sha256','raw_sha256','archive_sha256','source_count','git_tracked_members_verified','offline_epoch','lease_released')},ensure_ascii=False))
