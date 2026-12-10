"""Offline AST-only reuse check. No imports of execution tools or credentials."""
import ast,copy,hashlib,json
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1359'
paths=['tools/check_learning_result_save.py','tools/check_owned_learning_save.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py','gateway/skill_learning.py','tests/browser/test_learning_playable_live.py','docs/tasks/T759-target-learning-root-validation.md','docs/tasks/T1356-counter-learning-three-contract.md','docs/evidence/t759-selected-save-01.json','docs/evidence/t759-learning-actual01/report.json','docs/evidence/t759-learning-actual01/packets.ndjson','docs/evidence/t1341-save-wrapper-review/REVIEW.md','docs/evidence/t1341-selected-save01/t1341_selected_save.py']
sha=lambda b:hashlib.sha256(b).hexdigest()
pins={p:sha((R/p).read_bytes()) for p in paths}
t=ast.parse((R/paths[0]).read_text());nodes=[n for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id in ('OWNER','QUERY') for x in n.targets) or isinstance(n,ast.FunctionDef) and n.name=='expected_rows']
assert len(nodes)==3 and not any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in nodes)
ns={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'<extracted pure expected_rows>','exec'),ns)
r=json.loads((R/'docs/evidence/t759-learning-actual01/report.json').read_text());saved=json.loads((R/'docs/evidence/t759-selected-save-01.json').read_text())
expected=ns['expected_rows'](r)
checks=[]
def ok(k,v):
 assert v,k
 checks.append(k)
ok('historical_actual_expected_matches_saved_rows',expected==saved['expected']==saved['rows'])
ok('historical_query_unchanged',ns['QUERY']==saved['query'])
ok('historical_raw_bound',r['raw_sha256']==pins['docs/evidence/t759-learning-actual01/packets.ndjson'])
for label,change in [('not_actual',lambda x:x.update(actual_game_server=False)),('not_closed',lambda x:x.update(normal_close_verified=False)),('duplicate_skill',lambda x:next(q['state']['world']['skills'] for q in x['steps'] if q['step']=='recovered').append(copy.deepcopy(next(q['state']['world']['skills'][0] for q in x['steps'] if q['step']=='recovered')))),('boolean_gold',lambda x:next(q['state']['world']['player'] for q in x['steps'] if q['step']=='recovered').update(gold=True))]:
 q=copy.deepcopy(r);change(q)
 try:ns['expected_rows'](q)
 except ValueError:checks.append('reject_'+label)
 else:raise AssertionError(label)
# Demonstrate the old function is an expectation projection, not a business audit.
q=copy.deepcopy(r);q['requests']=[];q['learning_receipts']=[];q['raw_sha256']='0'*64
ok('old_function_does_not_audit_business_or_raw',ns['expected_rows'](q)==expected)
old=ns['QUERY'];owner=ns['OWNER'];newowner="h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702'"
proposal=old.replace(owner,newowner).replace('(SELECT COUNT(*) FROM gamedata.u_hero h WHERE '+newowner+')','(SELECT COUNT(*) FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2)',1)
ok('proposal_fixed_shape',proposal.startswith('SELECT ') and proposal.endswith('ORDER BY 1,2 LIMIT 34;') and proposal.count(' UNION ALL SELECT ')==1 and proposal.count('h.hero_type=0')==2 and len(proposal.encode())<12000)
ok('sources_unchanged',pins=={p:sha((R/p).read_bytes()) for p in paths})
(O/'query-original.sql').write_text(old+'\n');(O/'query-proposal.sql').write_text(proposal+'\n')
result=dict(status='offline_reuse_checked_not_new_actual',checks=checks,historical_rows=len(expected),original_query_sha256=sha(old.encode()),proposal_query_sha256=sha(proposal.encode()),new_expected=None,query_executed=False,tool_imported=False)
(O/'check-result.json').write_text(json.dumps(result,indent=2)+'\n');(O/'source-sha256.json').write_text(json.dumps(pins,indent=2)+'\n');print(json.dumps(result,indent=2))
