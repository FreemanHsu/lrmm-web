"""Finite local audit; no root main, network, browser, service or game actions."""
import gzip,sys,json,hashlib,importlib.util,struct,collections,datetime,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import pet_equipment_flow as flow
from test_quest2_return_submit_live import auth_progress
from pet_summon_session import strict_equal

def loadmod(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
assets=loadmod('review_assets','var/t1149_root_assets.py')
metadata=loadmod('review_metadata','var/t1091_metadata.py').metadata
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads((ROOT/p).read_text())
canon=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
r=read('var/t1149-actual01/report.json');rawpath=ROOT/'var/t1149-actual01/packets.ndjson';raw=flow.packet_rows(rawpath,0,rawpath.stat().st_size)
refs=['var/t1149-actual01/report.json','var/t1149-actual01/packets.ndjson','var/t1149-actual01/root-audit.json','var/t1149-runtime01.json','var/t1149-lease01-active.json','var/t1149-lease01.json','var/t1149-offline-after01.json','var/t1149_audit01.py','var/t1149-source-freeze01.json','var/t1149_root_runner01.py','var/t1149_root_assets.py','var/t1150-deployment01.json']
input_sha={p:sha(ROOT/p) for p in refs}
s=lambda name:next(x['state'] for x in r['steps'] if x['step']=='pet_unequip_'+name)
f,b,c,rec,last=[s(n) for n in ['fresh','before_confirm','confirmed','recovered','before_close']]
assert r['status']=='observed_pet_unequip_recovery_requires_root_review' and not r['errors'] and not r['root_action_required']
assert sha(rawpath)==r['raw_sha256'] and len(r['source_sha256'])==344
source_mismatch=[p for p,h in r['source_sha256'].items() if sha(ROOT/p)!=h];assert not source_mismatch
runtime=read('var/t1149-runtime01.json');active=read('var/t1149-lease01-active.json');lease=read('var/t1149-lease01.json');offline=read('var/t1149-offline-after01.json')
assert runtime['driver_source_sha256']==r['source_sha256']
assert r['source_commit']==runtime['execution_source_commit']==active['source_commit']=='b0ee2b6dc2549160e04e55e96a6c702aa3777ead'
# Exact tracked execution bytes vs the named commit, without invoking any service.
tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
commit_checked=[];untracked=[]
for p,h in r['source_sha256'].items():
 if p in tracked:
  data=subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT);assert hashlib.sha256(data).hexdigest()==h,p;commit_checked.append(p)
 else:untracked.append(p)
assert len(commit_checked)==328 and len(untracked)==16
freeze=read('var/t1149-source-freeze01.json');assert freeze==dict(head=r['source_commit'],source_count=344,tracked_head_identical=328,all_disk_identical=True)
assert r['root_runtime_sha256']==active['runtime_sha256']==sha(ROOT/'var/t1149-runtime01.json')
assert r['root_lease_sha256']==sha(ROOT/'var/t1149-lease01-active.json')
assert r['root_script_sha256']==active['wrapper_sha256']==r['source_sha256']['var/t1149_root_runner01.py']
assert runtime['deployment_sha256']==sha(ROOT/'var/t1150-deployment01.json')
assert active['status']=='active' and lease['status']=='released' and all(lease[k]==v for k,v in active.items() if k!='status')
assert lease['report_sha256']==input_sha['var/t1149-actual01/report.json'] and lease['ended_offline_epoch']==794
assert active['phase']=='equipment' and active['slot']==0 and active['character']=='arlen1707' and active['gateway_pid']==runtime['gateway_pid']==r['gateway_pid_attested']
dt=datetime.datetime.fromisoformat
issued,expires,start,end,released=map(dt,[active['issued_at_utc'],active['expires_at_utc'],r['observed_start_utc'],r['observed_end_utc'],lease['released_at_utc']])
assert (expires-issued).total_seconds()==600 and issued<=start<end<released<expires
assert active['issued_at_utc']==runtime['attested_at_utc']
assert runtime['offline_state']['epoch']==active['before_offline_epoch']==791
paths=[x['path'] for x in r['requests']]
assert paths==['/api/login','/api/characters/select',flow.UNEQUIP_PATH,'/api/resync','/api/logout'] and all(x['http_status']==200 for x in r['requests'])
body=r['requests'][2]['body'];proof=flow.unequip_receipt_proof(b,c,body,raw,r['pet_unequip_events'])
assert canon(proof)==canon(r['pet_unequip_proof'])
entry=[flow.entry_proof(raw,x) for x in [f,rec]]
assert canon(entry[0])==canon(r['pet_unequip_fresh_raw']) and canon(entry[1])==canon(r['pet_unequip_recovery_raw'])
known_path=ROOT/'docs/evidence/t1137-equipment-actual01/actual/report.json.gz'
assert sha(known_path)=='d934341ae83f48bdf36801402bddd66b0d839681e180a1b40ba2cc21fe7b502f'
known=json.loads(gzip.decompress(known_path.read_bytes()))['pet_equipment_proof']['receipt']
checks=[];previous=f;receipt=None
for name in ['fresh','cancelled','before_confirm','confirmed','reloaded','before_resync','recovered','before_close']:
 state=s(name)
 if name=='confirmed':receipt=proof['receipt']
 flow.lifecycle(state,raw)
 checks.append(dict(stage=name,assets=assets.asset_observation(f,previous,state,receipt,known_equip_receipt=known)))
 previous=state
assert canon(checks)==canon(read('var/t1149-actual01/root-audit.json')['checks'])
# Independent original byte decode, preserving both identical BC captures.
packets=[x for x in raw if x['epoch']==792 and x['data'][:2] in ('85','4c','bc')]
assert len(packets)==4
p85,bc1,p4c,bc2=[bytes.fromhex(x['data']) for x in packets]
assert len(p85)==15 and p85[:3]==bytes([0x85,17,1])
assert struct.unpack('<HHBBIBB',p85[3:])==(3709,1,0,0,36000,0,0)
assert p4c==bytes.fromhex('4c01050000') and len(bc1)==31 and bc1==bc2
assert bc1[:2]==bytes([0xbc,15]);stats=list(struct.unpack('<14H',bc1[2:30]));synergy=bc1[30]
assert stats==f['world']['pets']['1:5']['stats']==c['world']['pets']['1:5']['stats'] and synergy==0
assert [proof['receipt']['observations'][k]['sequence'] for k in ['inventory','stats_before','removal','stats_after']]==[16,17,18,19]
assert [x['sequence'] for x in proof['sse_bindings'][1:]]==[17,18,19]
assert c['world']['pets']['1:5']['origin']==f['world']['pets']['1:5']['origin'] and c['world']['pets']['1:5']['record_hex']==f['world']['pets']['1:5']['record_hex']
assert proof['sse_bindings'][1]['pets']['1:5']['equipment_items'][0]==3709
assert proof['sse_bindings'][2]['pets']['1:5']['equipment_items'][0]==0
assert body['expected_bag_slot']==next(i for i in range(80) if str(i) not in f['world']['inventory']['pocket'])==17
assert proof['receipt']['hidden_source_fields_verified'] is False
# Full inventory differs only by returned slot17 and the exact nine timer durations.
timers={(row['group'],str(row['slot'])) for row in checks[-1]['assets']['timers']}
assert len(timers)==9
inventory_differences=[]
for group in ('pocket','equipment'):
 initial=f['world']['inventory'][group];final=last['world']['inventory'][group]
 assert set(final)==set(initial)|({'17'} if group=='pocket' else set())
 for slot,item in initial.items():
  changes={k:(item[k],final[slot][k]) for k in item if item[k]!=final[slot][k]}
  if changes:
   assert (group,slot) in timers and set(changes)=={'duration'}
   assert changes['duration'][0]-changes['duration'][1] in (4,5)
   inventory_differences.append(dict(group=group,slot=slot,changes=changes))
assert len(inventory_differences)==9
assert last['world']['inventory']['pocket']['17']==dict(slot=17,item=3709,count=1,option=0,option_level=0,duration=36000,synergy=0,synergy_level=0)
raw_deltas={}
for key in f['world']['pets']:
 a=bytes.fromhex(f['world']['pets'][key]['record_hex']);z=bytes.fromhex(rec['world']['pets'][key]['record_hex']);assert len(a)==len(z)==120
 changed=[i for i in range(120) if a[i]!=z[i]];raw_deltas[key]=dict(changed_offsets=changed,before_sha256=hashlib.sha256(a).hexdigest(),after_sha256=hashlib.sha256(z).hexdigest())
 assert changed==([102,103,104,105] if key=='1:5' else [])
assert f['world']['player']['gold']==last['world']['player']['gold']==4169084835
assert r['pet_unequip_cancel_zero_POST'] and r['pet_unequip_hard_reload_zero_POST']
assert f['packet_counts']==s('cancelled')['packet_counts'] and c['packet_counts']==s('reloaded')['packet_counts']
assert c['packet_counts']['zone:send:77']==1 and rec['packet_counts'].get('zone:send:77',0)==0
assert rec['pet_unequip_operation']==dict(proof['receipt'],prior_session=True) and rec['pet_unequip_operations']==[]
# Read only whitelisted metadata from fixed pre-login byte offset, no payload output.
meta=metadata(ROOT/'var/standalone-events.ndjson',r['authentication_journal_offset'],0,r['terminal_state'],max_bytes=16*1024*1024)
roster=next(x['state'] for x in r['steps'] if x['step']=='login_roster')
initial=auth_progress(roster,[e for e in meta if e['id']<=roster['last_event_id']],{},start_epoch=792,start_retry=0,goal='selecting',expected_map='111',expected_character='arlen1707')
origin=dict(epoch=792,complete=True,roles=['login','manager','zone'])
recover=auth_progress(rec,[e for e in meta if e['id']<=rec['last_event_id']],{},start_epoch=793,start_retry=1,origin_close=origin,expected_map='111',expected_character='arlen1707')
assert initial['accepted'] and canon(recover)==canon(r['root_boundaries'][0]['proof'])
# Business4D is accounted by actual send77 state counters, not auth-only protocol events.
zone_sends=[e for e in meta if e['type']=='protocol' and e.get('role')=='zone' and e.get('direction')=='send']
assert collections.Counter((e['epoch'],e['opcode']) for e in zone_sends)==collections.Counter({(792,100):1,(792,105):1,(793,100):1,(793,105):1})
tail=[e for e in meta if e['bridge_ms']>last['bridge_ms']]
assert not any(e['type']=='protocol' and e.get('direction')=='receive' for e in tail)
assert not [x for x in raw if x['received_ms']>last['bridge_ms']]
for terminal in [r['terminal_state'],offline]:
 assert terminal['epoch']==794 and terminal['retry']==1 and terminal['phase']=='offline' and terminal['world'] is None and terminal['pending'] is None and terminal['latest']==[] and terminal['ready'] is False and terminal['connected'] is False
 assert terminal['transport']['zone_connections']==0 and terminal['transport']['handoffs']==[] and terminal['transport']['last_close']==dict(epoch=793,complete=True,roles=['login','manager','zone'])
journal_events={}
with (ROOT/'var/standalone-events.ndjson').open('rb') as journal:
 journal.seek(r['authentication_journal_offset'])
 for line in journal:
  event=json.loads(line)
  if event.get('epoch')==792 and event.get('id') in {e['id'] for e in r['pet_unequip_events']}:
   journal_events[event['id']]=event
assert len(journal_events)==len(r['pet_unequip_events'])
assert all(all(canon(event[k])==canon(journal_events[event['id']][k]) for k in event) for event in r['pet_unequip_events'])
backend_verified=[]
for path,digest in runtime['source_sha256'].items():
 data=subprocess.check_output(['git','show',runtime['source_commit']+':'+path],cwd=ROOT)
 assert hashlib.sha256(data).hexdigest()==digest and sha(ROOT/path)==digest
 backend_verified.append(path)
assert len(backend_verified)==212
assert all(sha(ROOT/p)==h for p,h in input_sha.items())
out=dict(status='finite_actual_unequip_independently_verified',input_sha256=input_sha,execution_source_count=344,source_disk_matches=True,loaded_backend_commit_bytes_verified_count=len(backend_verified),saved_sse_matches_original_journal=True,source_commit=r['source_commit'],commit_bytes_verified_count=len(commit_checked),frozen_untracked_sources=untracked,loaded_backend_commit=runtime['source_commit'],requests=paths,epoch_chain=[791,792,793,794],execution_seconds=(end-start).total_seconds(),raw_rows=len(raw),raw_opcode_counts={str(epoch):dict(collections.Counter(x['data'][:2] for x in raw if x['epoch']==epoch)) for epoch in [792,793]},actual_packets=packets,inventory_differences=inventory_differences,full_rebuilt_proof=proof,raw_pet_deltas=raw_deltas,asset_checks=checks,initial_auth=initial,recovery_auth=recover,zone_send_metadata=zone_sends,tail_metadata=tail,normal_close_verified=True,released=True,canonical_full_proof_matches=True,limits=dict(raw_outbound_4D_captured=False,sql_verified=False,benefit_verified=False,complete_persistence_verified=False,vital_rollback_resolved=False))
(OUT/'audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
(OUT/'auth-metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ['status','execution_source_count','commit_bytes_verified_count','frozen_untracked_sources','epoch_chain','execution_seconds','raw_rows','tail_metadata']},ensure_ascii=False,indent=2))
