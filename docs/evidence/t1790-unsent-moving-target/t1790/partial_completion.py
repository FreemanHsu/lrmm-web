from collections import Counter
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
same=route.c.raw_equal;last=state('root_failed_current_candidate_unvalidated');w=last['world'];terminal=r['terminal_state'];epoch=last['epoch'];offline=terminal['epoch']
assert epoch==fresh['epoch']==1001 and offline==1002 and len(members)==616
assert r['status']=='failed'and r['failure']['message']=='Current local/reported C/T native paths required'and not r['errors']and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert len(r['growth_cycles'])==1 and r['growth_cycles'][0]['attack_count']==0 and 'attack'not in r['growth_cycles'][0]
assert prewrite_count==2 and not r.get('root_settlement_checks')and not r.get('cycle_checkpoints')and not r.get('growth_batch')
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert len(r['dispatch_business'])==1 and r['dispatch_business'][0]['kind']=='summon'
boundary=r['growth_journal_boundary'];assert boundary['epoch']==1001 and boundary['through_id']==1841 and last['last_event_id']==1842 and not boundary['unknown']
with (R/boundary['journal']).open('rb')as f:
 f.seek(boundary['offset']);original=f.read(boundary['bytes']);extension=b''
 assert hashlib.sha256(original).hexdigest()==boundary['sha256']
 indexed={e['id']:e for e in map(json.loads,original.splitlines())if e.get('epoch')==epoch}
 while 1842 not in indexed:
  line=f.readline(1024*1024);assert line.endswith(b'\n')and len(extension)+len(line)<=2*1024*1024
  extension+=line;e=json.loads(line)
  if e.get('epoch')==epoch:indexed[e['id']]=e
for e in events:assert same(e,indexed[e['id']])
extra=[indexed[1842]];assert extra[0]['type']in('entity','entity_removed')and extra[0]['bridge_ms']<=last['bridge_ms'];events.extend(extra)
# Pure asset/motion observation of the existing unsent reservation; no API arm,
# dispatch or authorization. The failed native geometry is never accepted here.
clock[0]=last['bridge_ms'];proof=o.growth.check('attack_prewrite',last,last,o.growth.attack['body'],rows,events)
assert proof['full_assets_verified']and proof['motion']['full_motion_verified']and o.growth.attack_sent is False and o.growth.settled is False and o.growth.recall is None
assert set(o.motion._registered)=={'summon'}and set(w['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'}
assert w['player']['experience']=='97139'and w['player']['gold']==18762232 and w['player']['level']==21 and w['skill_points']==4
assert w['pets']['0:0']['experience']=='104969'and w['pets']['0:0']['stats'][10:14]==[211,62,211,62]and w['pets']['0:0']['level']==22
assert command_writes(terminal)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':1}
assert last['latest'][0]['cell']==last['latest'][0]['target']==w['player']['cell']==[196,135]
target=w['entities']['4:166'];assert target['entry_generation']==8 and target['resource']==197 and target['target']==[193,116]
assert max(abs(a-b)for a,b in zip(target['target'],last['latest'][1]['cell']))==19
root=module('actual1001_root','var/t1790/growth_root.py');nav=[e for e in indexed.values()if e.get('id',0)<=last['last_event_id']and e['type']in('request','attack_stopped')]
navproof=root.nav_events.validate_navigation_prefix(r['navigation_boundary'],nav,[],[],r['requests'],rows,max_moves=4);assert same(navproof,r['growth_navigation_boundary'])
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,epoch,row);tailproof.append(pf)
assert terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and not terminal['connected']and not terminal['ready']
assert terminal['transport']==dict(last_close=dict(epoch=epoch,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1790-lease01-active.json').read_text());runtime=json.loads((R/'var/t1790-runtime01.json').read_text());assert sha('var/t1790-lease01-active.json')==r['root_lease_sha256']and sha('var/t1790-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1790/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual1001_summon_and_unsent_path_loss_verified',original_status=r['status'],report_sha256=sha('var/t1790-growth01/report.json'),raw_sha256=sha('var/t1790-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1790-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),root_growth_proofs=len(r['root_growth_checks']),prewrite_proofs=prewrite_count,settlement_proofs=0,checkpoints=0,http_count=len(r['requests']),full_assets_verified=True,full_motion_verified=True,full_RX_payload_coverage=True,normal_recall_performed=False,complete_six_pockets=False,prior999_saved_fields_verified=True,owner_xp=97139,pet_xp=104969,gold=18762232,pet_HP=211,pet_MP=62,pet_level=22,owner_level=21,SP=4,moves=0,attacks=0,summons=1,recalls=0,attack_HTTP_sent=False,attack_wire_sent=False,attack_reservation_discarded_with_session=True,navigation=navproof,expected_saved_cell=[196,135],tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=offline,original_attempt=epoch,latest1001_persistence_verified=False,global_vital_rollback_resolved=False,historical986_missing_BA_preserved=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'partial-replayed.json').write_text(json.dumps(dict(last_full_proof=proof,root_current_budget=budgets[-1],navigation=navproof,no_attack_HTTP_or_wire=True,geometry_not_authorized=True,journal_extension=dict(bytes=len(extension),sha256=hashlib.sha256(extension).hexdigest(),events=extra)),indent=2)+'\n')
(D/'journal-extension.ndjson').write_bytes(extension);(R/'var/t1790/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','raw_count','moves','attacks','owner_xp','pet_xp','gold','offline_epoch','elapsed_ms')}))
