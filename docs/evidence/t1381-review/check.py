"""T1381 pure AST/predicates only. No root module import or service access."""
import ast
from copy import deepcopy
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=(ROOT/'var/t1378/root-reviewed02.py').read_text();new=(OUT/'root-final01.py').read_text()
changes=[("same(stable_assets(before['world']),stable_assets(s['world']))", "same(stable_assets(before['world']),stable_assets(s['world'])) and same(before['world']['synthesis_techniques'],s['world']['synthesis_techniques'])"),("s['latest'][0]['cell']==s['latest'][0]['target'] and not s['npc_session']['pending'] and not s['npc_session']['uncertain'],'Stationary current283'", "not s['npc_session']['pending'] and not s['npc_session']['uncertain'],'Current bounded283 interaction'"),("s['latest'][0]['cell']==s['latest'][0]['target'] and not s['shop_session']['pending'] and not s['shop_session']['uncertain'],'Stationary current66 shop'", "not s['shop_session']['pending'] and not s['shop_session']['uncertain'],'Current bounded66 shop'")]
for a,b in changes:
 assert old.count(a)==1;old=old.replace(a,b)
assert old==new
# Actual old stable-assets projection, isolated as a pure function.
t=ast.parse((ROOT/'tests/browser/live_owned_session.py').read_text());f=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='stable_assets');ns={'deepcopy':deepcopy};exec(compile(ast.fix_missing_locations(ast.Module(body=[f],type_ignores=[])),'<pure projection>','exec'),ns)
r=json.loads((ROOT/'var/t1360-learning01/report.json').read_text());before,=[x['state'] for x in r['steps'] if x['step']=='recovered'];state=deepcopy(before)
state['world']['synthesis_techniques']=deepcopy(before['world']['synthesis_techniques'])+ [{'synthetic':1}]
assert ns['stable_assets'](before['world'])==ns['stable_assets'](state['world'])
assert before['world']['synthesis_techniques']!=state['world']['synthesis_techniques']
# Evaluate only original offline assertions; no ps/lsof/HTTP/SQL/loader calls.
t=ast.parse((OUT/'preflight-draft01.py').read_text());asserts=[n for n in ast.walk(t) if isinstance(n,ast.Assert) and any(isinstance(q,ast.Name) and q.id=='s' for q in ast.walk(n.test))]
assert len(asserts)==2
base=json.loads((ROOT/'var/t1372-current-configuration01-lease.json').read_text())['before'];changed=deepcopy(base);changed['epoch']+=10;changed['transport']['last_close']={'epoch':1,'complete':False,'roles':[]}
for s in (base,changed):
 for n in asserts:assert eval(compile(ast.Expression(n.test),'<pure offline predicate>','eval'),{'s':s})
# Confirm deploy's 807 projection is the actual provider view, not full metadata.
t=ast.parse((ROOT/'gateway/shop_session.py').read_text());func=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='shop_capabilities');text=ast.unparse(func)
assert all(k in text for k in ('profile_id','item','max_count','generation'))
result={'status':'finite_checks_complete_with_preflight_blocker','root_delta_exactly_three_replacements':True,'old_projection_omits44_and_new_explicit_equality_protects':True,'old_preflight_accepts_changed_epoch_and_incomplete_close':True,'old_preflight_state_assertions':len(asserts),'deploy_807_projection_fields':['item','max_count','profile_id','generation'],'sources':{str(p):sha(p) for p in (OUT/'root-final01.py',OUT/'deploy-draft01.py',OUT/'preflight-draft01.py')}}
(OUT/'checks-01.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
