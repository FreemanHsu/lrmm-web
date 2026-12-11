# Appended to chronological replay after a complete observed batch; not live code.
from collections import Counter
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
from player_growth import player_growth_notice
same=route.c.raw_equal
last=state('growth_before_close');fresh=state('fresh_entry');terminal=r['terminal_state']
assert r['status']=='observed_requires_root_review'and not r.get('failure')and not r['errors']and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert fresh['epoch']==last['epoch']==961 and len(members)==615 and len(r['opaque_evidence_sha256'])==1
assert prewrite_count==18 and len(r['root_settlement_checks'])==3 and len(r['cycle_checkpoints'])==2
assert o.batch_budget.attacks==o.batch_budget.settled==3 and o.batch_budget.pending is None and not o.batch_budget.poisoned
assert r['growth_batch']==dict(cycles=3,moves=0,attacks=3,settled=3,reached=False,poisoned=False)
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select']+['/api/pets/summon','/api/attack','/api/pets/recall']*3+['/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert len(r['attack_geometry_candidates'])==6
for item,actual in zip(r['attack_geometry_candidates'],[q for q in r['business_prewrite_checks']if q['kind']=='attack']):
 assert all(same(item[k],actual[k])for k in('cycle_index','dispatch','before','body'))and same(item['diagnostic'],actual['geometry'])
 d=item['diagnostic'];assert len(d['candidates'])==1 and all(not q['action']and not q['route']and q['segment']is None for q in d['actors'])
for cycle in r['growth_cycles']:
 assert cycle['status']=='business_segment_observed'and cycle['attack_count']==1 and cycle['passive_recovery_status']=='full_from_server'
 obs=cycle['passive_recovery_observations'];assert obs and all(0<=q['elapsed_ms']<=150000 for q in obs)
 assert obs[-1]['state']['world']['pets']['0:0']['stats'][10:14]==[196,60,196,60]
 assert 0<=cycle['summon']['before']['bridge_ms']-r['clock_start']['monotonic_ms']<360000
proof=o.growth.check('complete',o.growth.initial,last,None,rows,[e for e in events if e['id']<=last['last_event_id']]);assert proof['full_assets_verified']and proof['motion']['full_motion_verified']and o.growth.recall is not None
w=last['world'];fw=fresh['world']
assert set(w['pets'])=={f'1:{i}'for i in range(6)}and w['player']['level']==21 and w['player']['experience']=='84139'and w['skill_points']==4
pet=w['pets']['1:1'];assert pet['level']==21 and pet['experience']=='91969'and pet['stats'][10:14]==[196,60,196,60]
assert fw['player']['experience']=='80239'and fw['player']['gold']==12641524 and fw['pets']['1:1']['experience']=='88069'and fw['pets']['1:1']['stats'][10:14]==[196,60,196,60]
level_rows=[q for q in rows if q['data'].startswith('b803')];assert len(level_rows)==1
level=player_growth_notice(bytes.fromhex(level_rows[0]['data']));assert level['level']==21 and level['next_experience']=='102368'
sp_rows=[q for q in rows if q['data'].startswith('46')];assert any(bytes.fromhex(q['data'])==bytes.fromhex('460400')for q in sp_rows)
boundary=r['growth_journal_boundary'];assert boundary['epoch']==961 and boundary['through_id']==last['last_event_id']and not boundary['unknown']and boundary['offset']==r['authentication_journal_offset']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256'];indexed={e['id']:e for e in map(json.loads,data.splitlines())if e.get('epoch')==961 and e.get('id',0)<=last['last_event_id']}
for e in events:assert same(e,indexed[e['id']])
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,961,row);tailproof.append(pf)
assert terminal['epoch']==962 and terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and not terminal['connected']and not terminal['ready']
assert terminal['transport']==dict(last_close=dict(epoch=961,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert command_writes(terminal)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':3,'zone:send:122':3,'zone:send:140':3}
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1754-lease01-active.json').read_text());runtime=json.loads((R/'var/t1754-runtime01.json').read_text());assert sha('var/t1754-lease01-active.json')==r['root_lease_sha256']and sha('var/t1754-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1754/growth_root.py')and runtime['driver_source_sha256']==members
from datetime import datetime
end=datetime.fromisoformat(r['clock_end']['utc']);expires=datetime.fromisoformat(lease['expires_at_utc']);assert end<expires
result=dict(status='root_actual961_owner_level21_three_growth_cycles_verified',original_status=r['status'],report_sha256=sha('var/t1754-growth01/report.json'),raw_sha256=sha('var/t1754-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1754-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),root_growth_proofs=len(r['root_growth_checks']),prewrite_proofs=prewrite_count,settlement_proofs=3,checkpoints=2,http_count=12,full_assets_verified=True,full_motion_verified=True,normal_recall_performed=True,complete_six_pockets=True,prior959_saved_fields_verified=True,owner_xp=[80239,84139],pet_xp=[88069,91969],gold=[12641524,w['player']['gold']],pet_HP=196,pet_MP=60,owner_level=21,SP=4,owner_level_notice=level,owner_level_raw=level_rows[0],own_hit_damage=[[q['damage']for q in v['proof']['settlement']['own_hits']]for v in r['root_settlement_checks']],cycles=3,moves=0,attacks=3,summons=3,recalls=3,geometry_samples=6,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=962,original_attempt=961,latest961_persistence_verified=False,global_vital_rollback_resolved=False,historical_opaque_rehashed=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],settlement=o.report['root_settlement_checks'],checkpoints=o.report['cycle_checkpoints'],registration=o.report['motion_http_registration'],last_full_proof=proof),indent=2)+'\n');(R/'var/t1754/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','source_count','raw_count','owner_xp','pet_xp','gold','offline_epoch')}))
