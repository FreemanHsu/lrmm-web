from collections import Counter
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
same=route.c.raw_equal;last=state('root_failed_current_candidate_unvalidated');w=last['world'];terminal=r['terminal_state'];epoch=last['epoch'];offline=terminal['epoch']
assert epoch==fresh['epoch']==997 and offline==998 and len(members)==616
assert r['status']=='failed'and r['failure']['message']=='HTTP operation rejected/unknown; stop without retry'and not r['errors']and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert [q['status']for q in r['growth_cycles']]==['business_segment_observed','failed_no_retry']and [q['attack_count']for q in r['growth_cycles']]==[1,1]
assert prewrite_count==12 and len(r['root_settlement_checks'])==2 and len(r['cycle_checkpoints'])==1
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select',*(['/api/pets/summon','/api/attack','/api/pets/recall']*2),'/api/logout']and [q['http_status']for q in r['requests']]==[200]*7+[409,200]
assert o.batch_budget.attacks==o.batch_budget.settled==2 and o.batch_budget.moves==0 and o.batch_budget.pending is None and not o.batch_budget.poisoned
assert r['growth_batch']==dict(cycles=1,moves=0,attacks=1,settled=1,reached=False,poisoned=False) # Original last completed cycle only; never rewrite.
boundary=r['growth_journal_boundary'];assert boundary['epoch']==997 and boundary['through_id']==1580 and last['last_event_id']==1584 and not boundary['unknown']
with (R/boundary['journal']).open('rb')as f:
 f.seek(boundary['offset']);original=f.read(boundary['bytes']);extension=b''
 assert hashlib.sha256(original).hexdigest()==boundary['sha256']
 indexed={e['id']:e for e in map(json.loads,original.splitlines())if e.get('epoch')==997}
 while 1584 not in indexed:
  line=f.readline(1024*1024);assert line.endswith(b'\n')and len(extension)+len(line)<=2*1024*1024
  extension+=line;e=json.loads(line)
  if e.get('epoch')==997:indexed[e['id']]=e
for e in events:assert same(e,indexed[e['id']])
extra=[indexed[i]for i in range(1581,1585)]
assert all(e['type']in('entity','entity_removed','owner_pets')and e['bridge_ms']<=last['bridge_ms']for e in extra)
events.extend(extra);clock[0]=last['bridge_ms'];proof=o.growth.check('recall_eligibility',last,last,None,rows,events)
assert proof['full_assets_verified']and proof['motion']['full_motion_verified']and o.growth.recall is None and o.growth.attack is not None and o.growth.settled is True
assert set(o.motion._registered)=={'summon','attack'}and set(w['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'}
assert w['player']['experience']=='97139'and w['player']['gold']==18762232 and w['player']['level']==21 and w['skill_points']==4
assert w['pets']['0:0']['experience']=='104969'and w['pets']['0:0']['stats'][10:14]==[210,62,211,62]and w['pets']['0:0']['level']==22
request=r['requests'][-2];dispatch=r['dispatch_business'][-1];assert dispatch['kind']=='recall'and same(request['body'],dispatch['body'])
old=request['body']['expected_source'];new=w['pets']['0:0'];assert {k for k in set(old)|set(new)if not same(old.get(k),new.get(k))}=={'hp','stats','projection_revision'}
assert old['stats'][10:14]==[208,62,211,62]and old['projection_revision']+1==new['projection_revision']
assert command_writes(terminal)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':2,'zone:send:122':2,'zone:send:140':1}
assert last['latest'][0]['cell']==last['latest'][0]['target']==w['player']['cell']==[196,135]
root=module('actual997_root','var/t1787/growth_root.py');nav=[e for e in indexed.values()if e.get('id',0)<=last['last_event_id']and e['type']in('request','attack_stopped')]
navproof=root.nav_events.validate_navigation_prefix(r['navigation_boundary'],nav,[],[],r['requests'],rows,max_moves=4);assert same(navproof,r['growth_navigation_boundary'])
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,epoch,row);tailproof.append(pf)
assert terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and not terminal['connected']and not terminal['ready']
assert terminal['transport']==dict(last_close=dict(epoch=epoch,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1787-lease01-active.json').read_text());runtime=json.loads((R/'var/t1787-runtime01.json').read_text());assert sha('var/t1787-lease01-active.json')==r['root_lease_sha256']and sha('var/t1787-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1787/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual997_two_settlements_and_rejected_second_recall_verified',original_status=r['status'],report_sha256=sha('var/t1787-growth01/report.json'),raw_sha256=sha('var/t1787-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1787-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),root_growth_proofs=len(r['root_growth_checks']),prewrite_proofs=prewrite_count,settlement_proofs=2,checkpoints=1,http_count=len(r['requests']),full_assets_verified=True,full_motion_verified=True,full_RX_payload_coverage=True,normal_recall_performed=True,normal_recall_count=1,second_recall_HTTP_status=409,second_recall_wire_sent=False,complete_six_pockets=False,prior995_saved_fields_verified=True,owner_xp=[94539,97139],pet_xp=[102369,104969],gold=[17973959,18762232],pet_HP=210,pet_MP=62,pet_level=22,owner_level=21,SP=4,complete_cycles=1,moves=0,attacks=2,summons=2,recalls=1,navigation=navproof,expected_saved_cell=[196,135],tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=998,original_attempt=997,latest997_persistence_verified=False,global_vital_rollback_resolved=False,historical986_missing_BA_preserved=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'partial-replayed.json').write_text(json.dumps(dict(last_full_proof=proof,root_current_budget=budgets[-1],navigation=navproof,original_second_HTTP409=True,second_recall_no_wire=True,journal_extension=dict(bytes=len(extension),sha256=hashlib.sha256(extension).hexdigest(),events=extra)),indent=2)+'\n')
(D/'journal-extension.ndjson').write_bytes(extension);(R/'var/t1787/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','raw_count','moves','attacks','owner_xp','pet_xp','gold','offline_epoch','elapsed_ms')}))
