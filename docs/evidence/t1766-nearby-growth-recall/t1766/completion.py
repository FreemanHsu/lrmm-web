from collections import Counter
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
same=route.c.raw_equal;last=state('growth_before_close');w=last['world'];terminal=r['terminal_state']
assert r['status']=='observed_requires_root_review'and not r.get('failure')and not r['errors']and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert last['epoch']==fresh['epoch']==972 and len(rows)==323 and len(members)==615
assert len(r['growth_cycles'])==2 and [q['attack_count']for q in r['growth_cycles']]==[1,0]and all(q['status']=='business_segment_observed'and q['candidate_max_distance']==8 for q in r['growth_cycles'])
assert r['growth_cycles'][1]['no_current_reachable_target']is True and all(not q['diagnostic']['candidates']for q in r['growth_cycles'][1]['candidate_wait'])
assert r['growth_batch']==dict(cycles=2,moves=2,attacks=1,settled=1,reached=False,poisoned=False)
assert prewrite_count==10 and len(r['root_growth_checks'])==30 and len(r['root_settlement_checks'])==1 and len(r['cycle_checkpoints'])==1
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move','/api/move','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/pets/recall','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert o.batch_budget.attacks==o.batch_budget.settled==1 and o.batch_budget.moves==2 and o.batch_budget.pending is None and not o.batch_budget.poisoned
proof=o.growth.check('complete',o.growth.initial,last,None,rows,[e for e in events if e['id']<=last['last_event_id']]);assert proof['full_assets_verified']and proof['motion']['full_motion_verified']and o.growth.recall is not None and o.growth.attack is None
assert w['player']['level']==21 and w['player']['experience']=='85439'and w['player']['gold']==14542653 and w['skill_points']==4
assert set(w['pets'])=={f'1:{i}'for i in range(6)}and w['pets']['1:1']['experience']=='93269'and w['pets']['1:1']['stats'][10:14]==[196,60,196,60]
assert last['latest'][0]['target']==[196,135]and w['player']['cell']==[187,130]
assert len(r['attack_geometry_candidates'])==2
for item,actual in zip(r['attack_geometry_candidates'],[q for q in r['business_prewrite_checks']if q['kind']=='attack']):
 assert all(same(item[k],actual[k])for k in('cycle_index','dispatch','before','body'))and same(item['diagnostic'],actual['geometry'])
 d=item['diagnostic'];assert len(d['candidates'])==1 and all(not q['action']and not q['route']and q['segment']is None for q in d['actors'])
 assert all(0<=v<=8 for v in d['candidates'][0]['distances'])and len(d['candidates'][0]['distances'])==4
boundary=r['growth_journal_boundary'];assert boundary['epoch']==972 and boundary['through_id']==last['last_event_id']and not boundary['unknown']and boundary['offset']==r['authentication_journal_offset']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256'];indexed={e['id']:e for e in map(json.loads,data.splitlines())if e.get('epoch')==972 and e.get('id',0)<=last['last_event_id']}
for e in events:assert same(e,indexed[e['id']])
root=module('actual972_root','var/t1766/growth_root.py');nav=[e for e in indexed.values()if e['type']in('request','attack_stopped')]
navproof=root.nav_events.validate_navigation_prefix(r['navigation_boundary'],nav,r['dispatch_moves'],r['route_proofs'],r['requests'],rows,max_moves=4);assert same(navproof,r['growth_navigation_boundary'])
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,972,row);tailproof.append(pf)
assert terminal['epoch']==973 and terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and not terminal['connected']and not terminal['ready']
assert terminal['transport']==dict(last_close=dict(epoch=972,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert command_writes(terminal)=={'zone:send:100':1,'zone:send:105':1,'zone:send:114':2,'zone:send:141':2,'zone:send:122':1,'zone:send:140':2}
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1766-lease01-active.json').read_text());runtime=json.loads((R/'var/t1766-runtime01.json').read_text());assert sha('var/t1766-lease01-active.json')==r['root_lease_sha256']and sha('var/t1766-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1766/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual972_bounded_growth_and_no_target_recall_verified',original_status=r['status'],report_sha256=sha('var/t1766-growth01/report.json'),raw_sha256=sha('var/t1766-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1766-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),root_growth_proofs=30,prewrite_proofs=10,settlement_proofs=1,checkpoints=1,http_count=10,full_assets_verified=True,full_motion_verified=True,normal_recall_performed=True,complete_six_pockets=True,prior970_saved_fields_verified=True,owner_xp=[84139,85439],pet_xp=[91969,93269],gold=[14032594,14542653],pet_HP=196,pet_MP=60,owner_level=21,SP=4,cycles=2,moves=2,attacks=1,summons=2,recalls=2,geometry_samples=2,candidate_max_distance=8,last_cycle_no_current_reachable_target=True,navigation=navproof,last75=moves[-1]['raw75'],expected_saved_cell=[196,135],server_arrival_verified=False,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=973,original_attempt=972,latest972_persistence_verified=False,global_vital_rollback_resolved=False,historical961_missing_BA_preserved=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],settlement=o.report['root_settlement_checks'],checkpoints=o.report['cycle_checkpoints'],registration=o.report['motion_http_registration'],last_full_proof=proof,route_checks=r['root_asset_checks'],moves=moves,navigation=navproof),indent=2)+'\n');(R/'var/t1766/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','raw_count','moves','attacks','owner_xp','pet_xp','gold','offline_epoch')}))
