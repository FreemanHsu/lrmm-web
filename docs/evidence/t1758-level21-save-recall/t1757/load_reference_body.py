def load_reference():
 """Exact961 captured mutation endpoint; missing BA body remains an explicit debt."""
 for path,h in PINS.items():require(file_sha(path)==h,'Pinned961 evidence changed: '+path)
 r=fixed(CASE+'/report.json');a=fixed(AUDIT);lease=fixed(LEASE);post=fixed('var/t1754/root-replay/postfailure-replayed.json')
 require(r['status']==a['original_status']=='failed' and r['failure']['type']=='AssertionError' and r['failure']['message']=='Every cumulative RX needs exact captured body: 0xba' and not r['errors'],'Preserve exact original BA capture failure')
 require(a['status']=='root_actual961_level21_observed_with_missing_BA_payload' and a['captured_mutation_projection_verified']is True and a['full_motion_verified']is True and a['full_assets_verified']is False and a['full_RX_payload_coverage']is False,'Exact root bounded observation, not full failed-cycle acceptance')
 require(a['source_count']==len(r['source_sha256'])==615 and a['report_sha256']==lease['report_sha256']==PINS[CASE+'/report.json'] and a['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==PINS[CASE+'/packets.ndjson'] and a['source_archive_sha256']==PINS[CASE+'/execution-sources.tar.gz'],'Exact accepted original source/report/raw binding')
 require(lease['status']=='released' and lease['slot']==2 and lease['offline_epoch']==a['offline_epoch']==962 and lease['normal_close_verified']is True and lease['root_audit_sha256']==PINS[AUDIT],'Root fresh released962')
 require(post['full_RX_payload_coverage']is False and post['motion']['full_motion_verified']is True and post['second_captured_settlement']['complete']is True and post['threshold']['level']==21 and post['threshold']['available_sp']==4,'Bounded root captured-field replay; no replacement BA')
 rows=[json.loads(v)for v in fixed_bytes(CASE+'/packets.ndjson').splitlines()if v.strip()]
 last=one_state(r,'root_failed_current_candidate_unvalidated');w=last['world'];p=w['pets']['0:0']
 require(last['epoch']==961 and len(rows)==419 and set(w['pets'])==KEYS and p['level']==21 and p['experience']=='90669' and p['stats'][10:14]==[196,60,196,60] and w['player']['level']==21 and w['player']['experience']=='82839' and w['player']['gold']==13476166 and w['skill_points']==4 and w['player']['stats'][10:14]==[76,15,76,15],'Exact current961 complete captured-field values')
 require(command_writes(last)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':2,'zone:send:122':2,'zone:send:140':1},'Exactly two sent attacks, two summons and one recall')
 require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/attack','/api/logout'] and all(q['http_status']==200 for q in r['requests']),'Exactly eight actual HTTP200')
 require(a['second_attack_sent']is True and a['second_cycle_accepted']is False and a['unresolved_budget_not_reused']is True,'Do not reuse failed attack or budget')
 life=preparation_lifecycle(last,rows);require(equal(_rows(life.snapshot()['records']),w['pets']),'All actual current canonical pets')
 origin=origin_bytes(p);expected=bytearray(origin);expected[:2]=b'\x00\x00';expected[61]=0
 # Expected future serialization only: original record stays immutable. Apply
 # each actually captured active0 BC/BD/B6 since its last67; never invent BA.
 original=[q for q in c.logical_rows(rows)if q['data']=='67'+origin.hex()];require(len(original)==1,'Unique current original67')
 updates=[q for q in c.logical_rows(rows)if original[0]['received_ms']<q['received_ms']<=last['bridge_ms']and q['data'][:4]in('bc00','bd00','b600','b800')]
 require([q['data'][:4]for q in updates]==['bc00','bd00','b600'],'Exact observed961 current stats/naturalHP/XP update chain')
 import struct
 from pet_growth import parse_pet_growth
 for row in updates:
  wire=bytes.fromhex(row['data'])
  if wire[0]==0xbc:
   decoded=parse_pet_control(wire);struct.pack_into('<14H',expected,62,*decoded['stats']);expected[100]=decoded['synergy']
  elif wire[0]==0xbd:
   decoded=parse_pet_control(wire);require(decoded['index']==10,'Only actual961 naturalHP');struct.pack_into('<H',expected,62+2*decoded['index'],decoded['value'])
  else:expected[37:45]=parse_pet_growth(wire)['experience'].to_bytes(8,'little')
 expectedview=view(p);expectedview['budget']=0
 require(equal(PetView.from_packet(b'\x67'+expected).public()['view'],expectedview),'Only actual current source maps to new active67 budget')
 tail=[q for q in rows if q['received_ms']>last['bridge_ms']];require(equal(tail,a['tail']),'Exact observed961 tail')
 from owner_pet_positive_assets import _remote_monster_tail
 entities=deepcopy(w['entities']);generation=w['entity_generation'];proof=[]
 for row in tail:generation,item=_remote_monster_tail(entities,generation,961,row);proof.append(item)
 require(equal(proof,a['tailproof'])and a['tail_owned_assets_changed']is False,'Actual remote-only tail proofs')
 t=r['terminal_state'];require(t['epoch']==962 and t['phase']=='offline'and t['world']is None and not t['latest']and t['pending']is None and equal(t['transport'],dict(last_close=dict(epoch=961,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]))and r['normal_close_verified']is True,'Normal close961/offline962')
 counts=Counter(int(q['data'][:2],16)for q in c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}
 require(gaps=={0x65:1,0xce:1,0xba:1} and not any(q['data'].startswith('ba')for q in rows),'Preserve original missing BA; never fabricate it')
 mapping=dict(classification='fixed961_captured_current_active208_next_expected67',source_generation=p['generation'],resource=208,level=21,active_slot=0,origin_hex=origin.hex(),expected_hex=bytes(expected).hex(),offsets=[i for i in range(120)if origin[i]!=expected[i]],raw_updates=deepcopy(updates),budget=dict(before=3,expected_new67=0,offset=61),received_new67=False,persistence_verified=False)
 return dict(state=last,rows=rows,tail=tail,prior_combat=deepcopy(w['combat']),prior_pet_operation=deepcopy(w['pet_operation']),online_interval={'start':r['clock_start']['utc'],'end':r['clock_end']['utc']},offline_epoch=962,source_sha256=deepcopy(PINS),active_origin_mapping=mapping,original_run_status='failed',historical_full_RX_payload_coverage=False,historical_missing_BA_preserved=True,historical_opaque_rehashed=False,authorization_granted=False,persistence_verified=False)
