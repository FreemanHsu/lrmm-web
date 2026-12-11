from collections import Counter
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
same=route.c.raw_equal;last=state('growth_before_close');w=last['world'];terminal=r['terminal_state'];cycle=r['growth_cycles'][0]
assert r['status']=='observed_requires_root_review'and not r.get('failure')and not r['errors']and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert last['epoch']==fresh['epoch']==970 and len(rows)==143 and len(members)==615
assert len(r['growth_cycles'])==1 and cycle['status']=='business_segment_observed'and cycle['attack_count']==0 and cycle['no_current_reachable_target']is True and cycle['candidate_max_distance']==8
assert all(not q['diagnostic']['candidates']for q in cycle['candidate_wait'])and len(cycle['candidate_wait'])==6
assert r['growth_batch']==dict(cycles=1,moves=2,attacks=0,settled=0,reached=False,poisoned=False)
assert prewrite_count==4 and len(r['root_growth_checks'])==17 and not r.get('root_settlement_checks')and not r.get('cycle_checkpoints')
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move','/api/move','/api/pets/summon','/api/pets/recall','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert o.batch_budget.attacks==o.batch_budget.settled==0 and o.batch_budget.moves==2 and o.batch_budget.pending is None and not o.batch_budget.poisoned
proof=o.growth.check('complete',o.growth.initial,last,None,rows,[e for e in events if e['id']<=last['last_event_id']]);assert proof['full_assets_verified']and proof['motion']['full_motion_verified']and o.growth.recall is not None and o.growth.attack is None
assert w['player']['level']==21 and w['player']['experience']=='84139'and w['player']['gold']==14032594 and w['skill_points']==4
assert set(w['pets'])=={f'1:{i}'for i in range(6)}and w['pets']['1:1']['experience']=='91969'and w['pets']['1:1']['stats'][10:14]==[196,60,196,60]
from single7_assets import _protect
_protect(fresh,last);assert same(fresh['world']['player'],w['player'])
assert last['latest'][0]['target']==[187,130]and w['player']['cell']==[177,140]
boundary=r['growth_journal_boundary'];assert boundary['epoch']==970 and boundary['through_id']==last['last_event_id']and not boundary['unknown']and boundary['offset']==r['authentication_journal_offset']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256'];indexed={e['id']:e for e in map(json.loads,data.splitlines())if e.get('epoch')==970 and e.get('id',0)<=last['last_event_id']}
for e in events:assert same(e,indexed[e['id']])
root=module('actual970_root','var/t1764/growth_root.py')
nav=[e for e in indexed.values()if e['type']in('request','attack_stopped')]
navproof=root.nav_events.validate_navigation_prefix(r['navigation_boundary'],nav,r['dispatch_moves'],r['route_proofs'],r['requests'],rows,max_moves=4)
assert same(navproof,r['growth_navigation_boundary'])
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,970,row);tailproof.append(pf)
assert terminal['epoch']==971 and terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and not terminal['connected']and not terminal['ready']
assert terminal['transport']==dict(last_close=dict(epoch=970,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert command_writes(terminal)=={'zone:send:100':1,'zone:send:105':1,'zone:send:114':2,'zone:send:141':1,'zone:send:140':1}
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1764-lease01-active.json').read_text());runtime=json.loads((R/'var/t1764-runtime01.json').read_text());assert sha('var/t1764-lease01-active.json')==r['root_lease_sha256']and sha('var/t1764-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1764/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual970_bounded_approach_no_target_normal_recall_verified',original_status=r['status'],report_sha256=sha('var/t1764-growth01/report.json'),raw_sha256=sha('var/t1764-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1764-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),root_growth_proofs=17,prewrite_proofs=4,settlement_proofs=0,checkpoints=0,http_count=7,full_assets_verified=True,full_motion_verified=True,normal_recall_performed=True,complete_six_pockets=True,prior968_saved_fields_verified=True,owner_xp=[84139,84139],pet_xp=[91969,91969],gold=[14032594,14032594],pet_HP=196,pet_MP=60,owner_level=21,SP=4,cycles=1,moves=2,attacks=0,summons=1,recalls=1,geometry_samples=0,candidate_max_distance=8,no_current_reachable_target=True,navigation=navproof,last75=moves[-1]['raw75'],expected_saved_cell=[187,130],server_arrival_verified=False,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=971,original_attempt=970,latest970_persistence_verified=False,global_vital_rollback_resolved=False,historical961_missing_BA_preserved=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],settlement=[],checkpoints=[],registration=o.report['motion_http_registration'],last_full_proof=proof,route_checks=r['root_asset_checks'],moves=moves,navigation=navproof),indent=2)+'\n');(R/'var/t1764/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','raw_count','moves','attacks','offline_epoch')}))
