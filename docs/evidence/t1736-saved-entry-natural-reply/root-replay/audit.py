"""Actual950 zero-business inspection; candidate initial-BD correction only, no root import."""
from pathlib import Path
from copy import deepcopy
import importlib.util,json,hashlib,sys,tarfile
from collections import Counter
sys.dont_write_bytecode=True
R=Path.cwd();D=R/'var/t1736/root-replay';P=R/'var/t1736-growth01';sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
def load(name,path):
 sp=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_text().splitlines()]
with tarfile.open(P/'execution-sources.tar.gz')as tf:
 files=tf.getmembers();assert all(x.isfile()for x in files)and len(files)==len({x.name for x in files})==633
 sources={x.name:hashlib.sha256(tf.extractfile(x).read()).hexdigest()for x in files}
assert sources==r['source_sha256']and sha('var/t1736-growth01/packets.ndjson')==r['raw_sha256']
assert len(r['opaque_evidence_sha256'])==8
for p,h in r['opaque_evidence_sha256'].items():assert p not in sources and sha(p)==h
for p,h in sources.items():
 if True:assert sha(p)==h,p
old=load('old_saved948','var/t1735/reentry_assets.py');m=load('t1738_saved948','var/t1738/saved948_entry.py')
state=lambda n:deepcopy(next(x['state']for x in r['steps']if x['step']==n))
fresh=state('fresh_entry_candidate_unvalidated');last=state('root_failed_current_candidate_unvalidated')
try:old.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
except AssertionError as e:assert str(e)==r['failure']['message']=='Fixed actual948 active208 Lv21 HP75/MP17/XP82869'
else:raise AssertionError('Original guard did not fail')
proof=m.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert proof['prior_epoch']==948 and proof['fresh_epoch']==950 and proof['full_assets_verified']is True
assert fresh['world']['pets']['0:0']['stats'][10:14]==last['world']['pets']['0:0']['stats'][10:14]==[77,19,196,60]
assert proof['entry_proof']['initial_pets']['0:0']['stats'][10:14]==[75,17,196,60]
assert [x['raw']['data']for x in proof['initial_natural_pet_updates']]==['bd000a4d00','bd000b1300']
# Final actual snapshot reuses same actual start and a bounded observed endpoint, not a synthetic entry.
lastclock=dict(utc=r['clock_end']['utc'],monotonic_ms=r['clock_end']['monotonic_ms'])
lastproof=m.compare_fresh(last,rows,current_start=r['clock_start'],current_fresh=lastclock)
assert lastproof['full_assets_verified']is True
logical=m.c.logical_rows(rows);tail=[x for x in rows if x['received_ms']>last['bridge_ms']]
assert len(rows)==30 and not tail
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']and all(q['http_status']==200 for q in r['requests'])
t=r['terminal_state'];assert t['epoch']==951 and t['phase']=='offline'and t['world']is None and t['pending']is None and not t['ready']and not t['connected']and not t['latest']
assert t['transport']['last_close']==dict(epoch=950,complete=True,roles=['login','manager','zone'])and r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True
assert m.command_writes(t)=={'zone:send:100':1,'zone:send:105':1}
counts=Counter(int(x['data'][:2],16)for x in logical);rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1736-lease01-active.json').read_text());runtime=json.loads((R/'var/t1736-runtime01.json').read_text());assert sha('var/t1736-lease01-active.json')==r['root_lease_sha256']and sha('var/t1736-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1736/growth_root.py')and runtime['driver_source_sha256']==sources and lease['runtime_sha256']==sha('var/t1736-runtime01.json')
post=R/'var/t1736/post-failure-review';events=json.loads((post/'growth-safe-events.json').read_text());boundary=json.loads((post/'growth_journal_boundary.json').read_text());collection=json.loads((post/'collection.json').read_text())
assert collection['original_report_sha256']==sha('var/t1736-growth01/report.json')and collection['source_reader_sha256']==sha('var/t1736/growth_root.py')and collection['collector_sha256']==sha('var/t1736/collect_failed_events.py')and collection['synthetic_events']is False
assert boundary['epoch']==950 and boundary['through_id']==last['last_event_id'] and not boundary['unknown']
with (R/boundary['journal']).open('rb')as f:
 f.seek(boundary['offset']);journal_bytes=f.read(boundary['end']-boundary['offset'])
assert len(journal_bytes)==boundary['bytes']and hashlib.sha256(journal_bytes).hexdigest()==boundary['sha256']
life=m.PetLifecycle(950);seen=[]
for e in events:
 if e['type']!='owner_pets':continue
 matches=[x for x in logical if x['received_ms']==e.get('received_ms')];assert len(matches)==1
 row=matches[0];b=bytes.fromhex(row['data']);assert b[0]==e['opcode']
 life.apply(b,950,e['sequence']);assert m.equal(m._rows(life.snapshot()['records']),e['pets']);seen.append(row)
assert m.equal(m._rows(life.snapshot()['records']),last['world']['pets'])
# Pre66 BC is metadata-only before roster; every initial67/post67BD has a canonical publication.
expected=[x for x in logical if x['data'].startswith('67')or x['data'].startswith('bd00')]
assert m.equal(expected,seen)
inputs=['var/t1736-growth01/'+n for n in ('report.json','packets.ndjson','execution-sources.tar.gz')]+['var/t1736/growth_root.py','var/t1736-lease01-active.json','var/t1736-runtime01.json','var/t1738/saved948_entry.py','var/t1738/pins948.json']
inputs+=['var/t1736/post-failure-review/'+n for n in('growth-safe-events.json','collection.json','growth_journal_boundary.json')]+['var/t1736/collect_failed_events.py']
result=dict(status='root_actual950_zero_business_entry_verified',original_status=r['status'],original_failure_reproduced=True,source_count=633,opaque_external=r['opaque_evidence_sha256'],raw_count=30,logical_raw_count=len(logical),rx_payload_gaps={hex(k):v for k,v in gaps.items()},input_sha256={p:sha(p)for p in inputs},prior_epoch=948,fresh_epoch=950,strict_initial_active_stats=[75,17,196,60],current_active_stats=[77,19,196,60],full_assets_verified=True,canonical_raw_sse_lifecycle=True,bounded_journal_sha_verified=True,initial_natural_pet_updates=proof['initial_natural_pet_updates'],original_snapshots_modified=False,http_count=3,business_count=0,tail=[],offline_epoch=951,close_epoch=950,normal_close_verified=True,latest950_persistence_verified=False,global_vital_rollback_resolved=False,root_release_pending=True)
(D/'audit.json').write_text(json.dumps(result,indent=2)+'\n');(D/'replayed.json').write_text(json.dumps(dict(fresh=proof,last=lastproof),indent=2)+'\n');print(json.dumps(result,indent=2))
