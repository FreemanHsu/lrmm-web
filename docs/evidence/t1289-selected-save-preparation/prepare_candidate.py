"""Pure local preparation, fixed actual files only; never attest/main/credentials/SQL."""
import ast,hashlib,json,sys
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'gateway'))
from equipment_enchant import EquipmentEnchant,enchant_result
from gameplay import inventory_delta

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name):return json.loads((ROOT/name).read_text())
report_path='var/t1279-prepared01/report.json';raw_path='var/t1279-prepared01/packets.ndjson';audit_path='var/t1279-prepared01/root-audit.json'
r=load(report_path);audit=load(audit_path)
assert sha(ROOT/report_path)==audit['report_sha256'] and sha(ROOT/raw_path)==audit['raw_sha256']
assert r['status']=='failed' and audit['status']=='root_prepared_enchant_partial_verified'
assert audit['recovery_completed'] is False and audit['selected_sql_verified'] is False and audit['normal_close_verified'] is True
assert audit['final_step']=='root_failed_current'
model_sources=('gateway/equipment_enchant.py','gateway/enchant_profiles.py','gateway/gameplay.py','gateway/entry.py')
assert all(sha(ROOT/p)==r['source_sha256'][p] for p in model_sources)
records=r['refined_attack_receipts'];assert len(records)==1
rec=records[0];assert set(rec)=={'kind','before','after','receipt'} and rec['kind']=='enchant'
op=rec['receipt'];assert op==r['refined_enchant_proof']['model']==audit['enchant_proof']['model']
assert op['profile_id']=='refined-strength-stone-878-v1' and op['status']=='confirmed'
assert op['material_slot']==22 and op['target_slot']==21 and op['material']['item']==878 and op['material']['count']==1
before,after=rec['before'],rec['after'];assert before['epoch']==after['epoch']==824
proof=r['refined_enchant_proof']['raw'];rows=[json.loads(line) for line in (ROOT/raw_path).read_text().splitlines() if line]
indices=[]
for row in proof:
 matches=[i for i,v in enumerate(rows) if v==row];assert len(matches)==1
 indices.append(matches[0]);assert before['bridge_ms']<row['received_ms']<=after['bridge_ms'] and row['epoch']==824
assert indices==sorted(set(indices)) and [v['data'] for v in proof]==['851600','c4010015','851501c90001000801000000000000']
pocket=deepcopy(before['world']['inventory']['pocket'])
model=EquipmentEnchant(op['request_id'],22,pocket['22'],21,pocket['21'])
for n,row in enumerate(proof):
 body=bytes.fromhex(row['data'])
 if body[0]==0x85:
  slot,item=inventory_delta(body)
  if item is None:del pocket[str(slot)]
  else:pocket[str(slot)]=item
  model.observe(pocket,slot=slot)
 else:model.observe_result(pocket,enchant_result(body))
 assert model.public()['status']==('confirmed' if n==2 else 'pending')
assert model.public()==op
assert pocket==after['world']['inventory']['pocket']
final=next(s['state'] for s in r['steps'] if s['step']=='root_failed_current')
assert final['epoch']==824 and final['world']['player']['gold']==before['world']['player']['gold']==4159077335
assert final['world']['inventory']==after['world']['inventory']
selected={}
for group,items in final['world']['inventory'].items():
 for slot,item in items.items():
  if item['item'] in (201,876,878,8593):
   assert group=='pocket' and item['item']!=878
   selected['0:'+slot]=deepcopy(item)
assert set(selected)=={'0:1','0:15','0:19','0:20','0:21'}
expected=dict(final_gold=final['world']['player']['gold'],expected_by_socket=selected)
(OUT/'expected-candidate-from-actual824.json').write_text(json.dumps(expected,indent=2)+'\n')
node=ast.parse((ROOT/'tools/check_enchant_result_save.py').read_text())
constants={n.targets[0].id:ast.literal_eval(n.value) for n in node.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('EVASION_QUERY','EVASION_COLUMNS')}
query=constants['EVASION_QUERY'].replace('877','878').replace('LIMIT 5;','LIMIT 6;')
columns=tuple(x.replace('877','878') for x in constants['EVASION_COLUMNS'])
assert len(columns)==19 and query.endswith('LIMIT 6;')
(OUT/'query.sql').write_text(query+'\n')
(OUT/'query-constants.json').write_text(json.dumps(dict(query=query,columns=columns),indent=2)+'\n')
evidence=dict(status='candidate_only_pending_fresh_root_review_before_sql',actual_game_action_replayed=False,sql_executed=False,save_verified=False,recovery_verified=False,
 original_report_status=r['status'],root_audit_status=audit['status'],final_step='root_failed_current',epoch=824,normal_offline_epoch=r['terminal_state']['epoch'],
 report_sha256=sha(ROOT/report_path),raw_sha256=sha(ROOT/raw_path),root_audit_sha256=sha(ROOT/audit_path),
 request_id=op['request_id'],raw_line_numbers=[i+1 for i in indices],raw_proof=proof,receipt=op,
 pure_model_replay_matches=True,selected_five_records_match_last_complete_snapshot=True,
 input_sha256={p:sha(ROOT/p) for p in (report_path,raw_path,audit_path,'tools/check_enchant_result_save.py','var/t1260/selected_save_matcher.py',*model_sources)},
 expected_sha256=sha(OUT/'expected-candidate-from-actual824.json'),serials='not_in_wire_no_predicted_values')
assert evidence['normal_offline_epoch']==825
(OUT/'candidate-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
print('Actual824 three ordered raw receipts replayed with pinned production model; five selected candidate records match root_failed_current. Pending fresh root review; no SQL/save claim.')
