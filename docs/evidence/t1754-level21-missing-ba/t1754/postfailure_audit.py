# Supplemental root review. Does not waive _raw or change recorded failed result.
from collections import Counter
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
import fireball_growth_assets as ga
same=route.c.raw_equal
post=R/'var/t1754/post-failure-review';extended=json.loads((post/'growth-safe-events.json').read_text());collection=json.loads((post/'collection.json').read_text());boundary=json.loads((post/'growth_journal_boundary.json').read_text())
last=state('root_failed_current_candidate_unvalidated');fresh=state('fresh_entry');w=last['world'];t=r['terminal_state']
assert last['epoch']==961 and last['last_event_id']==8476 and len(rows)==419
assert extended[:len(events)]==events and len(extended)==430 and len(events)==423
assert collection['original_report_sha256']==sha('var/t1754-growth01/report.json')and collection['original_events_sha256']==sha('var/t1754-growth01/growth-safe-events.json')and collection['synthetic_events']is False
assert not boundary['unknown']and boundary['through_id']==last['last_event_id']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256']
indexed={e['id']:e for e in map(json.loads,data.splitlines())if e.get('epoch')==961 and e.get('id',0)<=last['last_event_id']}
for e in extended:assert same(e,indexed[e['id']])
assert r['status']=='failed'and r['failure']['type']=='AssertionError'and r['failure']['message']=='Every cumulative RX needs exact captured body: 0xba'and not r['errors']
assert all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/attack','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert command_writes(last)==command_writes(t)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':2,'zone:send:122':2,'zone:send:140':1}
assert prewrite_count==10 and len(r['root_growth_checks'])==24 and len(r['root_settlement_checks'])==1 and len(r['cycle_checkpoints'])==1
assert len(r['growth_cycles'])==2 and r['growth_cycles'][0]['status']=='business_segment_observed'and r['growth_cycles'][1]['status']=='failed_no_retry'
# Preserve exact missing-payload count; no synthetic BA and no counter edits.
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1,0xba:1}
try:o.growth._raw(last,rows,extended)
except AssertionError as e:assert str(e)=='Every cumulative RX needs exact captured body: 0xba'
else:raise AssertionError('Original raw completeness failure disappeared')
raw=route.c.prefix(last,rows);logical=route.c.logical_rows(raw);es=ga._events(last,extended)
o.growth._context(last)
wire=ga._wire_events(last,es,logical,o.growth.initial['bridge_ms'])
health=ga._health(o.growth.initial,last,logical);progress=ga.progress_prefix(o.growth.initial,last,logical)
reference=deepcopy(o.growth.reference);reference.update(_battle_binding=o.growth.attack['binding'],_battle_floor=o.growth.attack['before']['last_event_id'])
assert ga.g.growth_health(reference,last,es)is None
assets=ga.g.growth_assets(reference,last,es)
assert same(assets,{k:w[k]for k in ga.g.FIELDS})
batch=ga.growth.settlement_batch(last,es,binding=o.growth.attack['binding'],floor=o.growth.attack['before']['last_event_id'],initial_gold=o.growth.initial['world']['player']['gold'],initial_sp=o.growth.initial['world']['skill_points'],map_id='023');assert batch['complete']
threshold=ga.growth.threshold_proof(o.growth.attack['before'],last,rows,map_id='023')
pet_xp=ga.positive_pet_experience(o.growth.attack['before'],last,rows)
# HTTP registration is a supplemental audit operation, not an original run proof.
d=next(v for v in r['dispatch_business']if v['cycle_index']==1 and v['kind']=='attack');ops=r['growth_cycles'][1]['attack'];q=next(q for q in r['requests']if q['path']=='/api/attack'and same(q['body'],d['body']))
assert same(d['body'],ops['body'])
registration=o.motion.register('attack',d['before'],d['body'],ops['reply'],http_status=q['http_status'])
motion=o.motion.check('attack_observation',ops['before'],last,ops['body'],rows,es)
assert motion['full_motion_verified']and o.growth.recall is None and o.batch_budget.pending is not None
assert w['player']['level']==21 and w['player']['experience']=='82839'and w['player']['gold']==13476166 and w['player']['stats'][10:14]==[76,15,76,15]and w['player']['free_points']==79 and w['skill_points']==4
assert threshold['level']==21 and threshold['available_sp']==4 and len(threshold['levels'])==1 and threshold['levels'][0]['value']['next_experience']=='102368'
assert set(w['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'}and w['pets']['0:0']['experience']=='90669'and w['pets']['0:0']['stats'][10:14]==[196,60,196,60]
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,961,row);tailproof.append(pf)
assert t['epoch']==962 and t['phase']=='offline'and t['world']is None and not t['latest']and t['pending']is None and not t['ready']and not t['connected']and t['transport']==dict(last_close=dict(epoch=961,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
lease=json.loads((R/'var/t1754-lease01-active.json').read_text());runtime=json.loads((R/'var/t1754-runtime01.json').read_text());assert sha('var/t1754-lease01-active.json')==r['root_lease_sha256']and sha('var/t1754-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1754/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual961_level21_observed_with_missing_BA_payload',original_status='failed',report_sha256=sha('var/t1754-growth01/report.json'),raw_sha256=sha('var/t1754-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1754-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),recorded_proofs=24,prewrite_proofs=10,settlement_proofs=1,checkpoints=1,http_count=8,full_assets_verified=False,captured_mutation_projection_verified=True,full_motion_verified=True,full_RX_payload_coverage=False,missing_payload_counts=gaps,BA_payload_reconstructed=False,prior959_saved_fields_verified=True,normal_recall_count=1,complete_six_pockets=False,second_attack_sent=True,second_settlement_captured_fields_verified=True,second_cycle_accepted=False,unresolved_budget_not_reused=True,owner_XP=82839,pet_XP=90669,GP=13476166,owner_level=21,SP=4,pet_HP=196,pet_MP=60,owner_level_proof=threshold,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=962,original_attempt=961,latest961_persistence_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'postfailure-replayed.json').write_text(json.dumps(dict(wire=wire,health=health,progress=progress,motion=motion,registration=registration,second_captured_settlement=batch,threshold=threshold,pet_xp=pet_xp,tail=tailproof,full_RX_payload_coverage=False),indent=2)+'\n');(R/'var/t1754/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','source_count','raw_count','owner_level','SP','GP','offline_epoch')}))
