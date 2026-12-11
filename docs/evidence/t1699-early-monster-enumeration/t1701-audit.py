"""Independent finite actual937 audit. Pure reducers only; no root wrapper import."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import sys,json,hashlib,tarfile,importlib.util
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1701';sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import slot2_route023_assets as route
from single7_assets import _protect
from fireball_prerequisite_growth import current_target
from test_pet_target_live import preparation_lifecycle
from protocol import decode_update
sha=lambda p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
read=lambda p:json.loads((ROOT/p).read_text())
case='var/t1699-growth01';r=read(case+'/report.json');rows=[json.loads(v)for v in(ROOT/case/'packets.ndjson').read_text().splitlines()if v.strip()];lease=read('var/t1699-lease01-active.json');runtime=read('var/t1699-runtime01.json')
assert r['status']=='failed' and r['failure']['message']=='No current living197; no approach or summon'
assert r['actual_game_server']is True and r['synthetic_events']is False
assert len(r['source_sha256'])==615 and sha(case+'/packets.ndjson')==r['raw_sha256']
archive=ROOT/case/'execution-sources.tar.gz'
with tarfile.open(archive,'r:gz')as tf:
 members=tf.getmembers();assert len(members)==615 and len({m.name for m in members})==615
 assert {m.name for m in members}==set(r['source_sha256'])
 for member in members:
  assert member.isfile();assert hashlib.sha256(tf.extractfile(member).read()).hexdigest()==r['source_sha256'][member.name]
for p,h in r['opaque_evidence_sha256'].items():
 assert p not in r['source_sha256']and sha(p)==h,p
# Bind current pure reducers to the original execution, not to a changed root wrapper.
verified_current=[]
for p,h in r['source_sha256'].items():
 if p.startswith(('gateway/','tests/browser/')) or p in ('var/t1698/reentry_assets.py','var/t1698/pins.json'):
  assert sha(p)==h,p;verified_current.append(p)
assert sha('var/t1699-lease01-active.json')==r['root_lease_sha256']
assert sha('var/t1699-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['source_sha256']['var/t1699/growth_root.py']==r['root_script_sha256']
assert runtime['driver_source_sha256']==r['source_sha256'] and lease['runtime_sha256']==sha('var/t1699-runtime01.json')
assert lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2 and lease['character']=='1707120702'
assert lease['before_offline_epoch']==936 and lease['before_last_close']=={'epoch':935,'complete':True,'roles':['login','manager','zone']}
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout'] and all(q['http_status']==200 for q in r['requests'])
assert r['requests'][0]['body']=={'select_character':True} and r['requests'][1]['body']=={'epoch':937,'selection_id':14,'slot':2,'name':'1707120702'} and r['requests'][2]['body']=={}
checks=r['root_asset_checks'];assert len(checks)==2 and [v['stage']for v in checks]==['fresh','root_failed_current'];fresh,last=[deepcopy(v['state'])for v in checks]
for s in(fresh,last):
 assert s['epoch']==937 and s['phase']=='online' and s['ready']is True and s['connected']is True and s['world']['map']=='023'
 assert s['world']['player']['cell']==[177,140] and s['latest'][0]['cell']==s['latest'][0]['target']==[177,140]
 assert s['transport']['zone_connections']==1 and s['transport']['zone_port']==20168 and s['transport']['handoffs']==[]
 assert s['transport']['last_close']==lease['before_last_close']
assert not any(k in r for k in ('dispatch_moves','dispatch_business','growth_cycles','route_proofs'))
spec=importlib.util.spec_from_file_location('t1701_fixed935_bridge',ROOT/'var/t1698/reentry_assets.py');bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)
mapping=bridge.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
g=route.Route023Assets(fresh,rows,allow_terminal_interior=True);replayed=[]
for saved in checks:
 proof=g.observe(saved['state'],rows);assert route.c.raw_equal(proof,saved['proof']);replayed.append(proof)
(OUT/'replayed.json').write_text(json.dumps({'mapping':mapping,'root_checks':replayed},ensure_ascii=False,indent=2)+'\n')
_protect(fresh,last);assert fresh['world']['player']==last['world']['player'] and fresh['world']['pets']==last['world']['pets'] and fresh['world']['inventory']==last['world']['inventory']
life=preparation_lifecycle(last,rows);assert len(life.snapshot()['records'])==6
assert len(last['world']['inventory']['pocket'])==18
assert fresh['world']['entities']=={} and len(last['world']['entities'])==14
current197=[current_target(last,k,map_id='023')for k,e in last['world']['entities'].items()if e['resource']==197]
assert {b['entity']['key']for b in current197}=={'4:176','4:171','4:160'}
assert not any(k in r for k in ('approach_initial_targets','pet_path_planning_hints','approach_hint'))
logical=route.c.logical_rows(rows);counts=Counter(int(q['data'][:2],16)for q in logical)
assert len(rows)==30 and len(logical)==29 and all(q['epoch']==937 for q in rows)
t=r['terminal_state'];rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')}
assert {op:rx.get(op,0)-counts.get(op,0)for op in set(rx)|set(counts)if rx.get(op,0)!=counts.get(op,0)}=={0x65:1,0xce:1}
zone_writes={k:v for k,v in t['packet_counts'].items()if k.startswith('zone:send:')}
assert zone_writes=={'zone:send:100':1,'zone:send:105':1}
assert not(set(counts)&{0x75,0x76,0x8f,0x8e,0x7b,0xb6,0xb8,0xbe,0x85,0x99})
tail=[q for q in rows if q['received_ms']>last['bridge_ms']]
assert [v['data']for v in tail]==['78e68002ba87b9845aa31720','78d08002bb83b687b4a31720','78d48002bb90c296b4a31720']
visible=route.old.remote_visibility(937,rows)
assert visible['proved78']==tail
assert t['epoch']==938 and t['phase']=='offline' and t['world']is None and t['latest']==[] and t['pending']is None and t['ready']is False and t['connected']is False and t['retry']==last['retry']
assert t['transport']==dict(last_close=dict(epoch=937,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert r['normal_close_verified']is True and r['ended_offline']is True and not r['root_action_required'] and r['source_hashes_stable']is True and not r['errors']
auth=r['authentication_boundaries'];assert len(auth)==1 and auth[0]['context']==dict(epoch=937,retry=last['retry'],last_close=lease['before_last_close']) and auth[0]['selection_id']==14 and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0
from datetime import datetime
utc=lambda v:datetime.fromisoformat(v)
assert utc(lease['issued_at_utc'])<=utc(r['clock_start']['utc'])<=utc(r['clock_end']['utc'])<utc(lease['expires_at_utc'])
elapsed=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'];assert 0<elapsed<600000
sources=list(r['opaque_evidence_sha256'])+[case+'/report.json',case+'/packets.ndjson',case+'/execution-sources.tar.gz','var/t1699-lease01-active.json','var/t1699-runtime01.json','var/t1698/reentry_assets.py','var/t1698/pins.json']
audit=dict(status='independent_actual937_zero_business_reentry_verified',original_status=r['status'],original_failure=r['failure']['message'],source_sha256={p:sha(p)for p in sources},archive_members_verified=615,opaque_evidence_external_only=r['opaque_evidence_sha256'],current_reducer_files_verified=len(verified_current),actual_http_count=3,all_http200=True,explicit_moves=0,summons=0,attacks=0,raw_rows=30,logical_rows=29,raw_opcode_counts={hex(k):v for k,v in sorted(counts.items())},uncaptured_receive_counters={'0x65':1,'0xce':1},root_checks_exactly_replayed=2,actual935_to937_bridge_equal=True,previous_accepted_target=[177,140],actual_new66_cell=[177,140],six_pets_full120B_protected=True,inventory_rows=18,inventory_durations_exact=True,owner=dict(level=last['world']['player']['level'],gold=last['world']['player']['gold'],experience=last['world']['player']['experience'],skill_points=last['world']['skill_points'],stats=last['world']['player']['stats']),current197_keys=[b['entity']['key']for b in current197],fresh_entities_empty=True,last_entities_count=14,target_snapshot_gap_ms=last['bridge_ms']-fresh['bridge_ms'],no_197_claim=False,tail=tail,tail_visibility_proved78=visible['proved78'],full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=938,close_attempt=937,elapsed_ms=elapsed,release_verified=False,lease_scope='Original active lease verified; root release pending at this audit',future_target_claim=False,complete_growth_passed=False,sql_persistence_verified=False,global_vital_rollback_resolved=False)
(OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n');print(json.dumps(audit,ensure_ascii=False,indent=2))
