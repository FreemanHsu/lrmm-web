from collections import Counter
from pet_growth import parse_pet_growth
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
import fireball_growth_assets as ga
same=route.c.raw_equal;last=state('root_failed_current_candidate_unvalidated');w=last['world'];t=r['terminal_state'];before=r['growth_cycles'][0]['attack']['before'];body=r['growth_cycles'][0]['attack']['body']
assert last['epoch']==986 and last['last_event_id']==3403 and len(rows)==96 and len(members)==616
assert r['status']=='failed'and r['failure']['message']=='Unreviewed current event type; metadata retained, no further business'and not r['errors']and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert len(r['root_growth_checks'])==10 and prewrite_count==4 and not r.get('root_settlement_checks')and not r.get('cycle_checkpoints')and len(r['growth_cycles'])==1 and r['growth_cycles'][0]['status']=='failed_no_retry'
boundary=r['growth_journal_boundary'];assert boundary['through_id']==last['last_event_id']and boundary['epoch']==986 and boundary['unknown']==[dict(type='level_alarm_ignored',id=3393,epoch=986,bridge_ms=2392395421.852208)]
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256']
indexed={e['id']:e for e in map(json.loads,data.splitlines())if e.get('epoch')==986 and e.get('id',0)<=last['last_event_id']}
for e in events:assert same(e,indexed[e['id']])
ignored=indexed[3393];assert set(ignored)=={'type','id','epoch','bridge_ms','opcode','bytes'}and ignored['opcode']==0xba and ignored['bytes']==4
# No body, actor-kind, or reason for the ignored frame can be reconstructed.
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1,0xba:1}
try:o.growth._raw(last,rows,events)
except AssertionError as error:assert str(error)=='Every cumulative RX needs exact captured body: 0xba'
else:raise AssertionError('Missing BA silently accepted')
raw=route.c.prefix(last,rows);logical=route.c.logical_rows(raw);es=ga._events(last,events);o.growth._context(last)
wire=ga._wire_events(last,es,logical,o.growth.initial['bridge_ms']);health=ga._health(o.growth.initial,last,logical);progress=ga.progress_prefix(o.growth.initial,last,logical)
reference=deepcopy(o.growth.reference);reference.update(_battle_binding=o.growth.attack['binding'],_battle_floor=before['last_event_id'])
health_stop=ga.g.growth_health(reference,last,es);assert health_stop=='pet_half_health_or_death_stop'
assets=ga.g.growth_assets(reference,last,es);assert same(assets,{k:w[k]for k in ga.g.FIELDS})
batch=ga.growth.settlement_batch(last,es,binding=o.growth.attack['binding'],floor=before['last_event_id'],initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points'],map_id='023');assert batch['complete']
threshold=ga.growth.threshold_proof(before,last,rows,map_id='023');pet_xp=ga.positive_pet_experience(before,last,rows)
motion=o.motion.check('attack_observation',before,last,body,rows,es);assert motion['full_motion_verified']and o.growth.recall is None and o.batch_budget.pending is not None and o.batch_budget.settled==0
assert w['player']['level']==21 and w['player']['experience']=='94539'and w['player']['gold']==17973959 and w['player']['stats'][10:14]==[76,15,76,15]and w['skill_points']==4
pet=w['pets']['0:0'];assert pet['level']==22 and pet['experience']=='102369'and pet['stats'][10:14]==[79,17,211,62]and pet['next_experience']=='127144'
assert set(w['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'}
updates=[]
for row in logical:
 b=bytes.fromhex(row['data'])
 if row['received_ms']>before['bridge_ms']and b[0]in(0xb8,0xbc,0xbd)and b[1]==0:
  updates.append(dict(raw=row,parsed=parse_pet_growth(b)if b[0]==0xb8 else None))
# B8 and following BC are actual full payloads; retain their complete originals.
assert any(q['raw']['data'].startswith('b8001600')for q in updates)and any(q['raw']['data'].startswith('bc00')for q in updates)
assert command_writes(last)==command_writes(t)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':1,'zone:send:122':1}
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,986,row);tailproof.append(pf)
assert len(tail)==2 and all(q['data'].startswith('78')for q in tail)
assert t['epoch']==987 and t['phase']=='offline'and t['world']is None and not t['latest']and t['pending']is None and not t['connected']and not t['ready']and t['transport']==dict(last_close=dict(epoch=986,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
lease=json.loads((R/'var/t1772-lease01-active.json').read_text());runtime=json.loads((R/'var/t1772-runtime01.json').read_text());assert sha('var/t1772-lease01-active.json')==r['root_lease_sha256']and sha('var/t1772-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1772/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual986_pet22_observed_with_missing_ignored_BA',original_status=r['status'],report_sha256=sha('var/t1772-growth01/report.json'),raw_sha256=sha('var/t1772-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1772-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),recorded_proofs=10,prewrite_proofs=4,settlement_proofs=0,checkpoints=0,http_count=5,full_assets_verified=False,captured_mutation_projection_verified=True,full_motion_verified=True,full_RX_payload_coverage=False,missing_payload_counts=gaps,ignored_alarm_metadata=ignored,BA_payload_reconstructed=False,prior984_saved_fields_verified=True,normal_recall_count=0,complete_six_pockets=False,attack_sent=True,captured_settlement_fields_verified=True,cycle_accepted=False,unresolved_budget_not_reused=True,owner_XP=94539,pet_XP=102369,GP=17973959,owner_level=21,SP=4,pet_level=22,pet_HP=79,pet_MP=17,pet_max_HP=211,pet_max_MP=62,health_stop=health_stop,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=987,original_attempt=986,latest986_persistence_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'postfailure-replayed.json').write_text(json.dumps(dict(wire=wire,health=health,progress=progress,motion=motion,captured_settlement=batch,threshold=threshold,pet_xp=pet_xp,pet_updates=updates,tail=tailproof,full_RX_payload_coverage=False),indent=2)+'\n');(R/'var/t1772/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','raw_count','owner_XP','pet_level','pet_HP','pet_MP','offline_epoch')}))
