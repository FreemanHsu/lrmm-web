from collections import Counter
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
same=route.c.raw_equal;last=state('growth_before_close');w=last['world'];terminal=r['terminal_state'];epoch=last['epoch'];offline=terminal['epoch']
assert r['status']=='observed_requires_root_review'and not r.get('failure')and not r['errors']and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert epoch==fresh['epoch']==984 and offline==985 and len(members)==616 and len(r['opaque_evidence_sha256'])==1
assert len(r['growth_cycles'])==3 and [q['attack_count']for q in r['growth_cycles']]==[1,1,1]and all(q['status']=='business_segment_observed'and q['candidate_max_distance']==16 for q in r['growth_cycles'])
assert r['growth_batch']==dict(cycles=3,moves=0,attacks=3,settled=3,reached=False,poisoned=False)
assert prewrite_count==18 and len(r['root_settlement_checks'])==3 and len(r['cycle_checkpoints'])==2
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select',*(['/api/pets/summon','/api/attack','/api/pets/recall']*3),'/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert o.batch_budget.attacks==o.batch_budget.settled==3 and o.batch_budget.moves==0 and o.batch_budget.pending is None and not o.batch_budget.poisoned
proof=o.growth.check('complete',o.growth.initial,last,None,rows,[e for e in events if e['id']<=last['last_event_id']]);assert proof['full_assets_verified']and proof['motion']['full_motion_verified']and o.growth.recall is not None and o.growth.attack is not None and o.growth.settled is True and proof['settlement_complete'] is True
assert w['player']['level']==21 and w['player']['experience']=='93239'and w['skill_points']==4 and w['player']['stats'][10:14]==[76,15,76,15]
assert set(w['pets'])=={f'1:{i}'for i in range(6)}and w['pets']['1:1']['experience']=='101069'and w['pets']['1:1']['stats'][10:14]==[196,60,196,60]
assert last['latest'][0]['cell']==last['latest'][0]['target']==w['player']['cell']==[196,135]
assert len(r['attack_geometry_candidates'])==6
for item,actual in zip(r['attack_geometry_candidates'],[q for q in r['business_prewrite_checks']if q['kind']=='attack']):
 assert all(same(item[k],actual[k])for k in('cycle_index','dispatch','before','body'))and same(item['diagnostic'],actual['geometry'])
 d=item['diagnostic'];assert len(d['candidates'])==1 and all(not q['action']and not q['route']and q['segment']is None for q in d['actors'])
 assert all(0<=v<=16 for v in d['candidates'][0]['distances'])and len(d['candidates'][0]['distances'])==4
boundary=r['growth_journal_boundary'];assert boundary['epoch']==epoch and boundary['through_id']==last['last_event_id']and not boundary['unknown']and boundary['offset']==r['authentication_journal_offset']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256'];indexed={e['id']:e for e in map(json.loads,data.splitlines())if e.get('epoch')==epoch and e.get('id',0)<=last['last_event_id']}
for e in events:assert same(e,indexed[e['id']])
root=module('actual984_root','var/t1771/growth_root.py');nav=[e for e in indexed.values()if e['type']in('request','attack_stopped')]
navproof=root.nav_events.validate_navigation_prefix(r['navigation_boundary'],nav,[],[],r['requests'],rows,max_moves=4);assert same(navproof,r['growth_navigation_boundary'])
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,epoch,row);tailproof.append(pf)
assert terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and not terminal['connected']and not terminal['ready']
assert terminal['transport']==dict(last_close=dict(epoch=epoch,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert command_writes(terminal)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':3,'zone:send:122':3,'zone:send:140':3}
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1771-lease01-active.json').read_text());runtime=json.loads((R/'var/t1771-runtime01.json').read_text());assert sha('var/t1771-lease01-active.json')==r['root_lease_sha256']and sha('var/t1771-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1771/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual984_three_growth_cycles_verified',original_status=r['status'],report_sha256=sha('var/t1771-growth01/report.json'),raw_sha256=sha('var/t1771-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1771-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),root_growth_proofs=len(r['root_growth_checks']),prewrite_proofs=prewrite_count,settlement_proofs=3,checkpoints=2,http_count=len(r['requests']),full_assets_verified=True,full_motion_verified=True,normal_recall_performed=True,complete_six_pockets=True,prior982_saved_fields_verified=True,owner_xp=[int(fresh['world']['player']['experience']),int(w['player']['experience'])],pet_xp=[int(fresh['world']['pets']['1:1']['experience']),int(w['pets']['1:1']['experience'])],gold=[fresh['world']['player']['gold'],w['player']['gold']],pet_HP=196,pet_MP=60,owner_level=21,SP=4,cycles=3,moves=0,attacks=3,summons=3,recalls=3,geometry_samples=6,candidate_max_distance=16,navigation=navproof,expected_saved_cell=[196,135],tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=offline,original_attempt=epoch,latest984_persistence_verified=False,global_vital_rollback_resolved=False,historical961_missing_BA_preserved=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],settlement=o.report['root_settlement_checks'],checkpoints=o.report['cycle_checkpoints'],registration=o.report['motion_http_registration'],last_full_proof=proof,route_checks=r['root_asset_checks'],moves=moves,navigation=navproof),indent=2)+'\n');(R/'var/t1771/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','raw_count','moves','attacks','owner_xp','pet_xp','gold','offline_epoch')}))
