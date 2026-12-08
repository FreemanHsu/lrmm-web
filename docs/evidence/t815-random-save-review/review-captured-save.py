"""Offline reclassification of the single already captured SELECT; no transport calls."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root/'tools'))
import check_enchant_result_save as m
original=root/'var/t811-random-save-01.json';original_raw=original.read_bytes();q=json.loads(original_raw)
actual=root/q['report'];actual_raw=actual.read_bytes();r=json.loads(actual_raw)
sha=lambda b:hashlib.sha256(b).hexdigest()
assert q['complete']is False and q['console_logged_out']is True and q['source_hashes_stable']is True and not q.get('error_type')
assert sha(actual_raw)==q['report_sha256'] and q['query']==m.RANDOM_QUERY
archived_tool=root/'docs/evidence/t815-random-save-review/original-check-enchant-result-save.py'
for name,digest in q['source_sha256'].items():
 data=archived_tool.read_bytes()if name=='tools/check_enchant_result_save.py'else (root/name).read_bytes()
 assert sha(data)==digest
# Reproduce the exact old rejection without executing the archived module.
assert not m.matching_rows(q['rows'],q['expected'],q['serial_columns'])
expected=m.random_expectation(r)
assert [(i,a,b)for i,(a,b)in enumerate(zip(q['expected'],expected))if a!=b]==[(25,None,0)]
assert q['serial_columns']==[16,25,34,43,52,61] and m.RANDOM_SERIAL_COLUMNS==[16,34,43,52,61]
assert all(v is None or q['rows'][0][i]==v for i,v in enumerate(q['expected']))
assert m.matching_rows(q['rows'],expected,m.RANDOM_SERIAL_COLUMNS)
basis={}
for rel in ('docs/evidence/t798-enchant-shop-generation.json','docs/evidence/t804-random-enchant-source.json','docs/evidence/t128-split-save.json'):
 basis[rel]=sha((root/rel).read_bytes())
native=json.loads((root/'docs/evidence/t798-enchant-shop-generation.json').read_bytes())
windows=[w for w in native['windows']if w['label']in ('make_new','buy_initialize_and_capacity','pocket_nonstack_and_stack')]
assert len(windows)==3
for w in windows:assert sha(bytes.fromhex(w['raw_hex']))==w['bytes_sha256']
items=json.loads((root/'docs/evidence/t804-random-enchant-source.json').read_bytes())['item_rows']
assert next(x for x in items if x['item']==311)['fields']['maxCnt']=='999'
assert next(x for x in items if x['item']==201)['fields']['maxCnt']=='0'
history=json.loads((root/'docs/evidence/t128-split-save.json').read_bytes())
assert history['status']=='passed' and history['console_logged_out']is True
old_stacks=[x for x in history['assets']['items']if x['item_idx']==3704]
assert [(x['socket_num'],x['count'],x['serial'])for x in old_stacks]==[(18,985,'0'),(79,1,'0')]
result=dict(status='selected_fields_reviewed_offline',selected_fields_match=True,new_sql_queries=0,original_report=str(original.relative_to(root)),original_report_sha256=sha(original_raw),original_complete=q['complete'],original_console_logged_out=q['console_logged_out'],original_source_hashes_stable=q['source_hashes_stable'],original_tool_sha256=sha(archived_tool.read_bytes()),actual_report_sha256=sha(actual_raw),query_sha256=sha(q['query'].encode()),review_tool_sha256=sha(Path(__file__).read_bytes()),corrected_tool_sha256=sha(Path(m.__file__).read_bytes()),basis_sha256=basis,selected_columns=m.RANDOM_COLUMNS,expected=expected,positive_serial_columns=m.RANDOM_SERIAL_COLUMNS,zero_serial_columns=[25],rows=q['rows'],selected_new_read=q['selected_new_read'],historical_stack_examples=old_stacks,limits=['Offline reclassification of the original one SELECT only; no fresh query, no fresh offline guard or current-state claim.','The original complete=false report remains unchanged. Corrected only the stack311 serial rule, from positive to exactly zero, using original MakeNew and historical stack evidence.','Selected normal-logout fields only, not full save durability or complete random acceptance.'])
assert original.read_bytes()==original_raw and actual.read_bytes()==actual_raw
if len(sys.argv)>1:
 assert len(sys.argv)==3 and sys.argv[1]=='--output'
 out=(root/sys.argv[2]).resolve();assert out.is_relative_to(root) and not out.exists()
 out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k]for k in ('status','selected_fields_match','new_sql_queries','original_complete')}))
