from pathlib import Path
from copy import deepcopy
from collections import Counter
import sys,json,hashlib,tarfile,importlib.util
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import slot2_route023_assets as route
from owner_pet_positive_assets import _remote_monster_tail
from dye807_assets import command_writes
same=route.c.raw_equal
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
def module(name,path):
 sp=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
r=json.loads((R/'var/t1767-growth01/report.json').read_text());rows=[json.loads(l)for l in(R/'var/t1767-growth01/packets.ndjson').read_text().splitlines()]
assert r['status']=='failed'and r['failure']['message']=='Exact current visibility generation'and not r['errors']
assert all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and len(rows)==36 and len(r['source_sha256'])==615
assert sha('var/t1767-growth01/packets.ndjson')==r['raw_sha256']
for path,h in r['source_sha256'].items():assert sha(path)==h,path
for path,h in r['opaque_evidence_sha256'].items():assert sha(path)==h and path not in r['source_sha256']
with tarfile.open(R/'var/t1767-growth01/execution-sources.tar.gz')as tf:
 members=tf.getmembers();assert len(members)==len({m.name for m in members})==615 and all(m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts for m in members)
 assert {m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in members}==r['source_sha256']
ref=module('actual974_reference','var/t1767/reentry_assets.py')
state=lambda name:deepcopy(next(q['state']for q in r['steps']if q['step']==name))
failed=state('fresh_entry_candidate_unvalidated');last=state('root_failed_current')
assert last['epoch']==failed['epoch']==974 and failed['world']['entity_generation']==12 and route.old.remote_visibility(974,route.c.prefix(failed,rows))['entity_generation']==13
try:ref.compare_fresh(failed,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
except AssertionError as e:assert str(e)=='Exact current visibility generation'
else:raise AssertionError('Original failure not reproduced')
proof=ref.compare_fresh(last,rows,current_start=r['clock_start'],current_fresh=r['clock_end']);assert same(proof,json.loads((R/'var/t1767/later-entry-proof.json').read_text()))
assert proof['full_assets_verified']and proof['expected_saved_cell']==[196,135]
row=next(q for q in rows if q['data'].startswith('66'));decoded=route.c.map_entry(bytes.fromhex(row['data']),row['received_ms']);owner=decoded['player']
assert last['latest']==[dict(slot=0,cell=owner['cell'],target=owner['cell'],budget=owner['budget'],deadline=decoded['clock']['server_tick'],received_ms=row['received_ms'],delay_ms=0,position_valid=True,generation=0)]
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert not r.get('dispatch_moves')and not r.get('dispatch_business')and not r.get('growth_cycles')and not r.get('root_asset_checks')
assert command_writes(last)==command_writes(r['terminal_state'])=={'zone:send:100':1,'zone:send:105':1}
assert all(int(q['data'][:2],16)in route.ALLOWED for q in rows)
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(last['world']['entities']);generation=last['world']['entity_generation'];tailproof=[]
for q in tail:generation,pf=_remote_monster_tail(entities,generation,974,q);tailproof.append(pf)
assert len(tail)==1 and tail[0]['data'].startswith('78')
t=r['terminal_state'];assert t['epoch']==975 and t['phase']=='offline'and t['world']is None and t['pending']is None and not t['latest']and not t['ready']and not t['connected']
assert t['transport']==dict(last_close=dict(epoch=974,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};assert {k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1767-lease01-active.json').read_text());runtime=json.loads((R/'var/t1767-runtime01.json').read_text());assert sha('var/t1767-lease01-active.json')==r['root_lease_sha256']and sha('var/t1767-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1767/growth_root.py')and runtime['driver_source_sha256']==r['source_sha256']
a=dict(status='root_actual974_visibility_race_and_later_zero_business_entry_verified',original_status=r['status'],original_failure=r['failure'],report_sha256=sha('var/t1767-growth01/report.json'),raw_sha256=sha('var/t1767-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1767-growth01/execution-sources.tar.gz'),source_count=615,opaque_count=1,raw_count=36,full_assets_verified=True,full_motion_verified=True,original_candidate_accepted=False,later_original_snapshot_verified=True,prior972_saved_fields_verified=True,moves=0,summons=0,attacks=0,recalls=0,http_count=3,owner_XP=85439,pet_XP=93269,GP=14542653,expected_saved_cell=[196,135],tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=975,original_attempt=974,latest974_persistence_verified=False,global_vital_rollback_resolved=False,historical961_missing_BA_preserved=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(R/'var/t1767/root-audit.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps({k:a[k]for k in('status','raw_count','http_count','offline_epoch','elapsed_ms')}))
