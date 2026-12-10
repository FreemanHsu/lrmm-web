"""T1681 independent offline actual review; no root envelope import or live call."""
from pathlib import Path,PurePosixPath
from copy import deepcopy
from collections import Counter
import hashlib,json,tarfile,sys,importlib.util
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2];O=Path(__file__).parent;P=R/'var/t1678-growth01'
h=lambda b:hashlib.sha256(b).hexdigest();eq=lambda a,b:json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
r=json.loads((P/'report.json').read_text());raw=(P/'packets.ndjson').read_bytes();rows=[json.loads(x)for x in raw.splitlines()]
assert h(raw)==r['raw_sha256'] and r['status']=='failed' and r['failure']['message']=='Bounded300s search'
assert not r['errors'] and r['actual_game_server']is True and r['synthetic_events']is False
members={}
with tarfile.open(P/'execution-sources.tar.gz')as t:
 for v in t:
  assert v.isfile() and not PurePosixPath(v.name).is_absolute() and '..'not in PurePosixPath(v.name).parts and v.name not in members
  b=t.extractfile(v).read();assert len(b)==v.size;members[v.name]={'sha256':h(b),'bytes':len(b)}
assert set(members)==set(r['source_sha256'])
assert all(v['sha256']==r['source_sha256'][k]for k,v in members.items())
drift={k for k,v in r['source_sha256'].items()if not(R/k).is_file()or h((R/k).read_bytes())!=v}
assert not drift,drift
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import slot2_route023_assets as d
from owner_pet_positive_assets import _remote_monster_tail
c=d.c
checks=r['root_asset_checks'];fresh=checks[0]['state'];last=checks[-1]['state']
# Reprove only write boundaries and endpoint, independently of the root's272-poll replay.
g=d.Route023Assets(fresh,rows,allow_terminal_interior=True);proofs=[];gate_records=[]
for i,(dispatch,claimed)in enumerate(zip(r['dispatch_moves'],r['route_proofs'])):
 before=dispatch['before'];g.observe(before,rows)
 found=[q for q in checks if eq(q['proof'],claimed)];assert len(found)==1
 after=found[0]['state'];p=g.accept_move(after,dispatch['body'],r['requests'],rows,dispatch['geometry'],final_gate=dispatch['final_gate'])
 assert eq(p,claimed);proofs.append(p)
 req=[q for q in r['requests']if q['path']=='/api/move'and eq(q['body'],dispatch['body'])];assert len(req)==1 and type(req[0]['http_status'])is int and req[0]['http_status']==200
 matching=[m for m in r['moves']if eq(m['plan']['body'],dispatch['body'])];assert len(matching)<=1
 if dispatch['final_gate']:
  gate_records.append({'index':i+1,'before_epoch':before['epoch'],'after_epoch':after['epoch'],'before_map':before['world']['map'],'after_map':after['world']['map'],'proof':p})
 else:
  assert eq(after['latest'][0]['target'],dispatch['body']['actors'][0]['target'])
  if matching:assert after['latest'][0]['request_id']==matching[0]['reply']['request_id']
finalproof=g.observe(last,rows);assert eq(finalproof,checks[-1]['proof'])
assert len(proofs)==len(r['dispatch_moves'])==56 and len(r['moves'])==37
assert [(p['before_map'],p['after_map'],p['after_epoch'],p['proof']['handoff'])for p in gate_records]==[('003','006',930,True),('006','023',931,False)]
assert Counter(q['path']for q in r['requests'])=={'/api/login':1,'/api/characters/select':1,'/api/move':56,'/api/logout':1}
assert all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests'])
assert [q['body']for q in r['requests']if q['path']=='/api/move']==[q['body']for q in r['dispatch_moves']]
assert len([q for q in rows if q['data'].startswith('75')])==56
assert len([q for q in rows if q['data']=='b0'])==2
assert not any(q['data'].startswith('b1')for q in rows) # B1 was counter/safe transport only.
# Prior927 actual saved-target bridge is pure; no root auth wrapper imported.
spec=importlib.util.spec_from_file_location('t1681_reference',R/'var/t1676/reentry_assets.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);assert eq(mapping,r['completed_predecessor_mapping'])
assert fresh['world']['player']['cell']==[116,142] and fresh['epoch']==929
# Distinct remote-only tail, never construct a complete synthetic after.
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];assert len(tail)==10 and all(q['epoch']==931 and q['data'][:2]in('6d','78')for q in tail)
v=d.old.remote_visibility(931,c.prefix(last,rows));entities=deepcopy(v['entities']);generation=v['entity_generation'];events=[]
for q in tail:generation,event=_remote_monster_tail(entities,generation,931,q);events.append(event)
t=r['terminal_state'];assert t['epoch']==932 and t['phase']=='offline'and not t['connected']and not t['ready']and t['world']is None and not t['latest']and t['pending']is None
assert t['transport']['last_close']==dict(epoch=929,complete=True,roles=['login','manager','zone','zone'])
assert r['normal_close_verified']is True and r['ended_offline']is True
assert max(q['received_ms']for q in tail)<=t['bridge_ms']<=r['clock_end']['monotonic_ms']
a,b=d._rx(last),d._rx(t);delta=Counter(bytes.fromhex(q['data'])[0]for q in tail)
assert all(b.get(k,0)-a.get(k,0)==delta.get(k,0)for k in set(a)|set(b)|set(delta))
assert d.old.command_writes(last)==d.old.command_writes(t);d.old.heartbeat_progress(last,t,limit=61)
assert last['world']['player']['experience']=='65939'and last['world']['player']['gold']==8004624 and last['world']['player']['stats'][10:14]==[73,15,73,15]
assert set(last['world']['pets'])=={f'1:{i}'for i in range(6)}and last['world']['player']['cell']==[32,172]
assert last['latest'][0]['cell']==[160,159]and last['latest'][0]['target']==[164,151]
obs=r['route_search']['observations'];assert len(obs)==18 and all(not q['geometry']['candidates']for q in obs)
lastobs=obs[-1]['state'];monsters=[e for e in last['world']['entities'].values()if e.get('kind')==4 and e.get('resource')==197]
assert len(monsters)==1
# Save only fields needed for an independent pure navigation replay.
geometry=[]
for label,s in [('last_recorded_diagnostic',lastobs),('last_complete_no_diagnostic',last)]:
 geometry.append(dict(label=label,epoch=s['epoch'],bridge_ms=s['bridge_ms'],latest=s['latest'][0],collision=s['world']['map_collision'],monsters=[e for e in s['world']['entities'].values()if e.get('kind')==4 and e.get('resource')==197]))
(O/'geometry-input.json').write_text(json.dumps(geometry)+'\n')
(O/'archive-members.json').write_text(json.dumps(members,indent=2)+'\n')
(O/'gates.json').write_text(json.dumps(gate_records,indent=2)+'\n')
(O/'tail.json').write_text(json.dumps(dict(raw=tail,events=events,derived_entity_generation=generation,full_after_constructed=False),indent=2)+'\n')
result=dict(status='independent_route_and_asset_boundaries_verified_original_search_failed',original_status=r['status'],original_failure=r['failure']['message'],source_commit=r['source_commit'],sources=len(members),archive_bytes=(P/'execution-sources.tar.gz').stat().st_size,archive_sha256=h((P/'execution-sources.tar.gz').read_bytes()),report_sha256=h((P/'report.json').read_bytes()),raw_sha256=h(raw),raw_count=len(rows),moves=len(proofs),gates=2,interior023_moves=sum(q['body']['epoch']==931 for q in r['dispatch_moves']),http_count=len(r['requests']),root272_proofs_not_individually_replayed=True,independent_write_boundaries_replayed=56,prior927_saved_cell_verified=[116,142],final_cached_cell=[32,172],final75_cell=[160,159],final75_target=[164,151],final_position_persistence_verified=False,tail_count=len(tail),normal_close=t['transport']['last_close'],offline_epoch=932,search_observations=len(obs),last_geometry_has_candidates=False,last_current197=monsters,last_observation_ms=lastobs['bridge_ms'],last_complete_ms=last['bridge_ms'],elapsed_seconds=(r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000,source_drift=[],root_release_fresh_performed_here=False)
(O/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','sources','raw_count','moves','interior023_moves','tail_count','offline_epoch')}))
