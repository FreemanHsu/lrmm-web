import sys,json,hashlib,struct,subprocess
from copy import deepcopy
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_self_effect_family_live import cleanse_receipt,cleanse_progress,cleanse_rows
from live_owned_session import source_hashes
from test_self_effect_family_live import CLEANSE_EXTRA
out=ROOT/'var/t1007-cleanse-actual01';r=json.loads((out/'report.json').read_text())
assert r['status']=='observed_cleanse_confirmed' and all(r[k] is True for k in ('normal_close_verified','ended_offline','source_hashes_stable','cancel_zero_POST','hard_refresh_zero_POST','protected_assets_verified')) and not r['errors']
assert [x['path'] for x in r['requests']]==['/api/login','/api/characters/select','/api/skill/owner-cleanse','/api/logout']
assert r['source_sha256']==source_hashes(CLEANSE_EXTRA)
full=[json.loads(l) for l in (out/'packets.ndjson').read_text().splitlines()];assert hashlib.sha256((out/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
rows=cleanse_rows(ROOT/'var/transition-packets.ndjson',r['cast_capture_offset']);rows=[x for x in rows if x['epoch']==648]
assert rows and all(x in full for x in rows)
(out/'cast-packets.ndjson').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
states={x['step']:x['state'] for x in r['steps']};before=states['before_cleanse_cast'];body=r['requests'][2]['body'];previous=None
for label in ('cleanse_cast_result','cleanse_hard_refreshed','cleanse_before_close'):
 state=states[label];observed=[x for x in rows if x['received_ms']<=state['bridge_ms']]
 proof=cleanse_receipt(state,before,body,body['request_id'],observed)
 if previous:cleanse_progress(previous,proof['receipt'])
 previous=proof['receipt']
 assert state['packet_counts']['zone:send:152']==1
assert proof['receipt']==r['raw_proofs']['receipt'] and proof['consumption_only'] is True
assert [x['data'] for x in rows if bytes.fromhex(x['data'])[0]==0x99]==['99166c0119000000']
assert proof['adjacent_mp_debits']==[{'before':915,'after':855,'packet':'bd030b5703'}]
assert proof['receipt']['ended_effects_observed']==[dict(skill=25,effect=10)] and not proof['receipt']['expected_effects_all_ended_observed']
assert all(x['report']['safe'] and not x['report']['protected_differences'] for x in r['asset_checks'])
sql=json.loads((ROOT/'var/t1007-active-pet-save01.json').read_text());assert sql['complete'] and sql['expected_epoch']==646
comparison=[]
for slot,expected in enumerate(sql['selected']):
 packets=[(i,bytes.fromhex(x['data'])) for i,x in enumerate(full) if x['epoch']==648]
 bcs=[(i,b) for i,b in packets if b[:2]==bytes((0xbc,slot))]
 p67=[(i,b) for i,b in packets if b[:3]==bytes((0x67,0,slot))];assert len(p67)==1 and len(p67[0][1])==121
 index,b=bcs[0];stats=list(struct.unpack_from('<14H',b,2));i67,raw=p67[0];record=raw[1:]
 assert int.from_bytes(record[2:4],'little')==expected['resource'] and hashlib.sha256(record).hexdigest()==states['fresh_cleanse_entry']['world']['pets'][f'0:{slot}']['origin']['raw_hash']
 orig=[int.from_bytes(record[82:84],'little'),int.from_bytes(record[84:86],'little')]
 assert stats[10:12]==orig and index<i67
 comparison.append(dict(slot=slot,resource=expected['resource'],prelogin_sql=expected,first_bc_packet_index=index,first_bc=b.hex(),first_bc_hpmp=stats[10:12],first_bc_max=stats[12:14],raw67_packet_index=i67,raw67_sha256=hashlib.sha256(record).hexdigest(),raw67_hpmp=orig,late_same_entry_bcs=[dict(packet_index=i,hpmp=list(struct.unpack_from('<14H',p,2))[10:12],max=list(struct.unpack_from('<14H',p,2))[12:14]) for i,p in bcs[-1:]],fresh_complete_hpmp=states['fresh_cleanse_entry']['world']['pets'][f'0:{slot}']['stats'][10:12]))
assert comparison[1]['first_bc_hpmp'][1]==comparison[2]['first_bc_hpmp'][1]==712
assert comparison[1]['first_bc_max'][1]==comparison[2]['first_bc_max'][1]==712
assert comparison[1]['prelogin_sql']['mp']==comparison[2]['prelogin_sql']['mp']==731
result=dict(status='accepted_finite_self25_consumption_only',actual_epoch=648,offline_epoch=649,source_commit=r['source_commit'],one_actual99='99166c0119000000',one_actual_mp_debit='bd030b5703',six_protected_asset_checks=True,hard_refresh_zero_POST=True,preimage_effects=[],observed_ends=[dict(skill=25,effect=10)],poison_removal_verified=False,full_persistence_verified=False,active_pet_prelogin_comparison=comparison,limits=['No actual poison preimage or8/15 ends;25:10 is not poison clearance.','First received server BC/67 already lower than preceding SQL for two pets; later natural MP increase is not persistence repair.','Read-only SQL is not save queue barrier or proof of exact load input; current runtime clamp instruction execution/image still not proved.','No actual random failure/resistance/complete original visuals/Windows.'])
(out/'root-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
