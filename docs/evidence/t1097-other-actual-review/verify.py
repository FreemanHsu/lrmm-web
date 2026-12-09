from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import json,hashlib,sys,collections
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1097-other-actual-review')
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_pet_target_live as d
from skill_cast import skill_alarm
from pet_control import parse_pet_control
p=ROOT/'var/t1090-pet18-other-actual01';r=json.loads((p/'report.json').read_text());rows=[json.loads(v) for v in (p/'packets.ndjson').read_text().splitlines()]
runtime=json.loads((ROOT/'var/t1094-runtime01.json').read_text());lease=json.loads((ROOT/'var/t1094-lease01-active.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert r['status']=='failed' and r['actual_outcome']=='result_observed' and r['failure']['type']=='TimeoutError'
assert r['source_commit']=='f154401d77ae77b15bc6c8f0d943cdc9cbcf517a'
assert runtime['source_commit']=='22b9927d626a81e1ca567eb329c80365268f6f71'
assert len(r['source_sha256'])==553
assert all((ROOT/k).is_file() and sha(ROOT/k)==v for k,v in r['source_sha256'].items())
assert all(sha(ROOT/k)==v and (k not in r['source_sha256'] or r['source_sha256'][k]==v) for k,v in runtime['source_sha256'].items())
assert all(r['source_sha256'].get(k)==v for k,v in runtime['driver_source_sha256'].items())
assert sha(p/'packets.ndjson')==r['raw_sha256']
assert sha(ROOT/'var/t1094-runtime01.json')==r['root_runtime_sha256']==lease['runtime_sha256']
assert sha(ROOT/'var/t1094-lease01-active.json')==r['root_lease_sha256']
assert all(r['root_'+k]==lease[k]==runtime[k] for k in ('wrapper_sha256','envelope_sha256'))
assert r['root_script_sha256']==lease['script_sha256']==sha(ROOT/'var/t1060_root_runner_before_t1068.py')
assert r['root_envelope_sha256']==sha(ROOT/'var/t1094_other_cast_root.py')
print('PASS 553 current source pins, loaded backend/driver attestation, lease/runtime/script and raw capture SHA256')
steps={z['step']:z['state'] for z in r['steps']};online=[z for z in r['steps'] if z['state'].get('phase')=='online']
for step in online:d.preparation_lifecycle(step['state'],rows)
assert len(rows)==38 and {z['epoch'] for z in rows}=={769}
print('PASS all',len(online),'online snapshots reconstructed from one66 and complete ordered lifecycle prefix')
x=SimpleNamespace(report={},save=lambda:None)
checks=[]
transitions={('before_summon','summon_result'):(True,5,0,r['summon_proofs'][0]),('before_summon_target','summon_result_target'):(True,1,1,r['summon_proofs'][1]),('before_recall_target','recall_result_target'):(False,1,1,r['recall_proofs'][0])}
for (start,end),(summon,pocket,slot,expected) in transitions.items():
 before,after=steps[start],steps[end]
 request=next(q for q in r['requests'] if q['path']==('/api/pets/summon' if summon else '/api/pets/recall') and q['body']['active_slot']==slot)
 life=d.preparation_lifecycle(before,rows)
 proof=d.positive_lifecycle(before,after,request['body'],request['body']['request_id'],life,rows,summon=summon,pocket_slot=pocket,active_slot=slot)
 assert proof==expected
 d.positive_other_compare(x,before,after,end,lifecycle=proof)
 checks.append(dict(start=start,end=end,receipt=proof['receipt'],opcodes=[hex(bytes.fromhex(q['data'])[0]) for q in proof['raw']]))
print('PASS two summons and target recall: full proofs identical, first-empty pocket1, protected assets unchanged')
request=next(q for q in r['requests'] if q['path']==d.POSITIVE_PATH)
before=steps['before_cast'];after=steps['cast_result'];op=r['cast_receipt']
proof=d.positive_proof(before,request['body'],request['body']['request_id'],d.snapshot_rx_prefix(after,rows),op,other_pet=True)
assert proof['replayed']==r['raw_proofs']['replayed'] and proof['write_baseline']==r['raw_proofs']['write_baseline']
recorded_end=max(z['received_ms'] for group in r['raw_proofs']['evidence'].values() for z in group)
recorded_window=[z for z in rows if z['received_ms']<=recorded_end]
assert d.positive_proof(before,request['body'],request['body']['request_id'],recorded_window,op,other_pet=True)==r['raw_proofs']
assert d.positive_verify(op,request['body'],request['body']['request_id'],proof,other_pet=True)=='result_observed'
alarms=[skill_alarm(bytes.fromhex(q['data'])) for q in rows if bytes.fromhex(q['data'])[0]==0x99]
assert alarms==[dict(caster_kind=0,target_kind=1,target_id=22,skill=18,raw_result=1)]
d.positive_other_compare(x,before,steps['hard_refreshed'],'complete_cast_window',cast=True,cast_rows=rows,cast_receipt=op)
mp_audit=x.report['positive_asset_observations']['complete_cast_window']['caster_mp_window']
assert not mp_audit['anomalies'] and len(mp_audit['debits'])==1
assert (mp_audit['debits'][0]['before'],mp_audit['debits'][0]['after'])==(61,45)
assert steps['hard_refreshed']['pet_positive_operation']==op
assert d.writes(after)==d.writes(steps['hard_refreshed'])
print('PASS one matching99(1), unique adjacent61->45 debit; later45->48 regen; hard refresh preserves receipt and write counts')
base_report=json.loads((ROOT/r['baseline_report']).read_text());base_proof=json.loads((ROOT/r['baseline_proof']).read_text())
base=next(q['state'] for q in base_report['steps'] if q['step']==base_proof['baseline_step'])
assert d.positive_digest(base)==base_proof['baseline_state_sha256']==lease['baseline_state_sha256']
assert sha(ROOT/r['baseline_report'])==r['baseline_sha256'];assert sha(ROOT/r['baseline_proof'])==r['baseline_proof_sha256']
d.positive_other_compare(x,base,steps['fresh_entry'],'independent_root_baseline')
for a,b in zip(online,online[1:]):
 pair=(a['step'],b['step'])
 if pair in transitions:continue
 if pair==('before_cast','cast_result'):
  d.positive_other_compare(x,a['state'],b['state'],'adjacent_'+b['step'],cast=True,cast_rows=rows,cast_receipt=op)
 else:d.positive_other_compare(x,a['state'],b['state'],'adjacent_'+b['step'])
assert all(not v['protected_differences'] for v in x.report['positive_asset_observations'].values())
final=steps['failed_current'];assert set(final['world']['pets'])=={'1:0','1:1','1:2','1:3','1:4','0:0'}
assert final['world']['pets']['0:0']['stats'][10:14]==[610,51,610,65]
assert final['world']['pets']['1:1']['stats'][10:14]==[182,58,182,58]
recalls=[q for q in r['requests'] if q['path']=='/api/pets/recall'];assert len(recalls)==1 and recalls[0]['body']['active_slot']==1
assert d.writes(final).get('zone:send:140')==1
assert r.get('positive_once:/api/pets/recall:0') is True
assert not [q for q in r['requests'] if q['path']=='/api/resync']
print('PASS baseline plus all adjacent asset states; failed second recall never POSTed/8C; active0 remains610/51, target pocket1 182/58')
terminal=r['terminal_state'];close=terminal['transport']['last_close']
assert terminal['epoch']==770 and terminal['phase']=='offline' and not terminal['connected'] and not terminal['ready']
assert close==dict(epoch=769,complete=True,roles=['login','manager','zone']) and terminal['transport']['zone_connections']==0
assert r['ended_offline'] and r['normal_close_verified'] and not r.get('cleanup_error')
assert [q['path'] for q in r['requests'] if q['path'] in ('/api/logout','/api/characters/cancel')]==['/api/logout']
assert r['requests'][-1]['path']=='/api/logout' and r['requests'][-1]['http_status']==200
assert not r['errors'];assert len(r['authentication_boundaries'])==1
assert r['authentication_boundaries'][0]['context']['epoch']==769
print('PASS exactly one successful logout, complete769 login/manager/zone close, terminaloffline770, no ambiguous cleanup retry')
report=dict(status='verified_finite_actual_facts_original_run_remains_failed',original_status=r['status'],actual_outcome=r['actual_outcome'],source_count=553,backend_commit=runtime['source_commit'],driver_commit=r['source_commit'],input_sha256={str(q.relative_to(ROOT)):sha(q) for q in [p/'report.json',p/'packets.ndjson',ROOT/'var/t1094-runtime01.json',ROOT/'var/t1094-lease01-active.json',ROOT/'var/t1094-execution01.log']},lifecycle_checks=checks,cast_alarm=alarms,cast_mp_audit=mp_audit,initial_proof_note='Recorded evidence also includes natural45->48 received after cast_result snapshot; snapshot-bounded replay gives identical frozen receipt. Full hard-refresh window independently audited.',asset_audits=x.report['positive_asset_observations'],final_layout={k:dict(resource=v['resource'],level=v['level'],generation=v['generation'],vitals=v['stats'][10:14]) for k,v in final['world']['pets'].items()},close=close,limitations=['Second caster recall not dispatched; no post-recall resync.','Final active0 is last online projection, not persisted HP/MP.','No target effect, benefit, duration, Windows or full-save claim.'])
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
