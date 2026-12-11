from pathlib import Path
import hashlib,json
R=Path.cwd();s=(R/'var/t1757/reentry_assets.py').read_text().replace('t1757','t1762').replace('t1754','t1760')
s=s.replace('961','966').replace('962','967').replace('90669','91969').replace('82839','84139').replace('13476166','14032594').replace('419','349')
s=s.replace("r['failure']['message']=='Every cumulative RX needs exact captured body: 0xba'", "r['failure']['message']=='Current monster identity required'").replace('Preserve exact original BA capture failure','Preserve exact original target-loss failure')
a=s.index(" require(a['status']==");b=s.index(" rows=[",a)
s=s[:a]+''' require(a['status']=='root_actual966_one_growth_then_target_visibility_loss_verified' and a['full_motion_verified']is True and a['full_assets_verified']is True and a['second_target_visibility_lost']is True and a['second_damage_or_reward_observed']is False,'Exact root current assets/motion without second settlement')
 require(a['source_count']==len(r['source_sha256'])==615 and a['report_sha256']==lease['report_sha256']==PINS[CASE+'/report.json'] and a['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==PINS[CASE+'/packets.ndjson'] and a['source_archive_sha256']==PINS[CASE+'/execution-sources.tar.gz'],'Exact accepted original source/report/raw binding')
 require(r['actual_game_server']is True and r['synthetic_events']is False and r['source_hashes_stable']is True and r['within_root_budget']is True,'Actual immutable finite execution')
 require(lease['status']=='released' and lease['slot']==2 and lease['offline_epoch']==a['offline_epoch']==967 and lease['normal_close_verified']is True and lease['root_audit_sha256']==PINS[AUDIT],'Root fresh released967')
 require(post['motion']['full_motion_verified']is True and post['protected_assets_unchanged_after_second_attack']is True and equal(post['tail'],a['tailproof']),'Root full post-failure assets/motion and exact actual tail')
''' +s[b:]
s=s.replace("['bc00','bd00','b600']","['bc00']").replace('Exact observed966 current stats/naturalHP/XP update chain','Exact observed966 unchanged current stats chain')
a=s.index(" for row in tail:generation");b=s.index(" t=r['terminal_state']",a)
s=s[:a]+''' from protocol import decode_update
 require([q['data'][:2]for q in tail]==['78','76'] and a['tail_contains_owned_motion']is True and a['full_world_after_tail_verified']is False,'Preserve actual owned-motion tail scope')
 for row,item in zip(tail,a['tailproof']):
  if row['data'].startswith('76'):
   decoded=decode_update(bytes.fromhex(row['data']));event=item['event']
   require(item['kind']=='actual_owned_motion_after_final_snapshot' and equal(item['raw'],row) and equal(item['decoded'],decoded) and item['assets_changed']is False and item['full_world_reconstructed']is False,'Actual separate owned76; no reconstructed world')
   require(event['type']=='wire_update' and event['epoch']==966 and event['received_ms']==row['received_ms'] and event['generation']==p['generation'] and all(equal(event[k],decoded[k])for k in('slot','cell','target','deadline','budget')),'Original matching current-generation tail event')
   proof.append(item)
  else:
   generation,item2=_remote_monster_tail(entities,generation,966,row);require(equal(item2,item),'Exact remote tail');proof.append(item2)
 require(equal(proof,a['tailproof'])and a['tail_owned_assets_changed']is False,'Actual tail has motion but no owned asset changes')
''' +s[b:]
s=s.replace("gaps=={0x65:1,0xce:1,0xba:1} and not any(q['data'].startswith('ba')for q in rows)","gaps=={0x65:1,0xce:1}").replace('Preserve original missing BA; never fabricate it','Exact current RX except known initial metadata')
s=s.replace('historical_full_RX_payload_coverage=False','historical_full_RX_payload_coverage=True').replace('missing BA body retained','historical961 BA debt retained').replace('Exact966 captured mutation endpoint; missing BA body remains an explicit debt.','Exact966 full asset endpoint; failed second attack remains unaccepted.')
s=s.replace('Fixed actual966 active208 Lv21 HP196/MP60/XP84169','Fixed actual966 active208 Lv21 HP196/MP60/XP91969')
(R/'var/t1762/reentry_assets.py').write_text(s)
paths=['var/t1760-growth01/report.json','var/t1760-growth01/packets.ndjson','var/t1760-growth01/execution-sources.tar.gz','var/t1760/root-audit.json','var/t1760/root-replay/postfailure-replayed.json','var/t1760-lease01.json'];sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
(R/'var/t1762/pins.json').write_text(json.dumps({p:sha(p)for p in paths},indent=2)+'\n')
s=(R/'var/t1757/entry_after_fresh.py').read_text().replace('t1757','t1762').replace('T1757','T1762');a=s.index('PINS=');b=s.index('\nfor path,want',a);s=s[:a]+'PINS='+repr({p:sha(p)for p in ('var/t1762/reentry_assets.py','var/t1762/pins.json')})+s[b:];(R/'var/t1762/entry_after_fresh.py').write_text(s)
s=(R/'var/t1758/growth_root.py').read_text().replace('t1758','t1763').replace('T1758','T1763').replace('t1757','t1762').replace('strict961','strict966').replace('fixed961','fixed966').replace('Fixed961','Fixed966');s=s.replace('ROOT_REVIEWED=True # Root reviewed strict966 save, original BA debt and empty963 startup; unchanged recall flow.','ROOT_REVIEWED=False # Pending current966 strict-save and unchanged recall review.')
a=s.index('def predecessor_offline(s):');b=s.index('\ndef attest(',a)
s=s[:a]+'''def predecessor_offline(s):
 prior_reference();prior=reference.fixed('var/t1760-growth01/report.json');lease=reference.fixed('var/t1760-lease01.json')
 require(lease['status']=='released' and lease['offline_epoch']==967 and lease['normal_close_verified']is True and lease['report_sha256']==reference.PINS['var/t1760-growth01/report.json'],'Exact966 current asset audit and released967')
 require(s['epoch']==967 and route.c.raw_equal(s['transport']['last_close'],dict(epoch=966,complete=True,roles=['login','manager','zone'])),'Exact normal closed966, no startup exception')
 require(all(reference.equal(s[k],prior['terminal_state'][k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact released current state; no intervening login')
 return s
''' +s[b:];assert 'ROOT_REVIEWED=False'in s
(R/'var/t1763/growth_root.py').write_text(s)
s=(R/'var/t1758/inspect_closure.py').read_text().replace('t1758','t1763').replace('t1757','t1762');s='\n'.join(l for l in s.splitlines()if "extra.update({'var/t1756-stop"not in l)+'\n';(R/'var/t1763/inspect_closure.py').write_text(s)
s=(R/'var/t1758/root_combination.py').read_text().replace('t1758','t1763').replace('t1757','t1762').replace('90669','91969').replace('fixed961','fixed966');(R/'var/t1763/root_combination.py').write_text(s)
s=(R/'var/t1757/check_saved_fields.py').read_text().replace('t1757','t1762').replace('t1758','t1763');(R/'var/t1762/check_saved_fields.py').write_text(s)
