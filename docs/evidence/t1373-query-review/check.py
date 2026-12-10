"""T1373 pure matcher and AST only: no wrapper/main/attest/loader execution."""
import ast,hashlib,json
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1373'
sha=lambda b:hashlib.sha256(b).hexdigest()
wrapper=ROOT/'var/t1372_current_configuration.py';body=wrapper.read_bytes();text=body.decode();tree=ast.parse(text)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
# Matcher is deliberately an import-free literal/function module; only this pure
# module is evaluated. Neither configuration wrapper nor credential module runs.
matcher_source=(ROOT/'var/t1367/matcher.py').read_text();mt=ast.parse(matcher_source)
assert all(isinstance(n,(ast.Assign,ast.FunctionDef))or isinstance(n,ast.Expr)and isinstance(n.value,ast.Constant)for n in mt.body)
assert not any(isinstance(n,(ast.Import,ast.ImportFrom,ast.Attribute))for n in ast.walk(mt))
ns={};exec(compile(mt,'<T1367 pure matcher>','exec'),ns)
expected=ns['expected_rows']();fields=ns['FIELDS'];query=ns['QUERY'];match=ns['classify_rows']
assert len(fields)==27 and len(expected)==1 and expected[0]==[807,2,200]+[0]*19+[1,1,5,200,23017]
assert match(expected)and match(deepcopy(expected));copy=ns['expected_rows']();copy[0][0]=0;assert ns['expected_rows']()==expected
for v in (None,[],expected*2,expected*3,tuple(expected),[tuple(expected[0])],[expected[0][:-1]],[expected[0]+[0]]):assert not match(v)
for i in range(27):
 for value in (expected[0][i]+1, bool(expected[0][i]),float(expected[0][i]),str(expected[0][i]),None):
  rows=deepcopy(expected);rows[0][i]=value;assert not match(rows)
# Current proposal source mapping: all22 original named fields, no item-name inference.
ordinary=ast.parse((ROOT/'tools/check_ordinary_purchase_configuration.py').read_text())
oldfields=next(ast.literal_eval(n.value)for n in ordinary.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='FIELDS'for t in n.targets))
src=json.loads((ROOT/'docs/evidence/t783-dye-item-source.json').read_text());original=next(r for r in src['rows']if r['item']==807)
assert tuple(fields[:22])==oldfields and expected[0][:22]==[int(original['item_row'][f])for f in oldfields]
assert original['effect_row'][2:5]==['5','200','23017']
schema=json.loads((ROOT/'var/t1367/schema.json').read_text());assert [(r['name'],r['expected'])for r in schema['columns']]==list(zip(fields,expected[0]))
assert expected==json.loads((ROOT/'var/t1367/expected.json').read_text())
assert query==(ROOT/'var/t1367/query.sql').read_text().strip()
assert sha(query.encode())=='eee0720346766e9c7dc422b65ac9b9bf131cd36356693f3bdb4e090cdece5c80'
assert query.count(';')==1 and query.endswith('WHERE i.idx=807 LIMIT 2;')
assert query.count('COALESCE(i.')==22 and query.count('COALESCE(e.')==3
assert '(SELECT COUNT(*) FROM S_Data.s_item ic WHERE ic.idx=807)'in query
assert '(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData ec WHERE ec.item_idx=807)'in query
assert 'LEFT JOIN S_Data.s_ItemEffectiveData e ON e.item_idx=i.idx' in query
assert all('effective_'+f+'='not in query and 'effective_'+f+' ='not in query for f in ('type','sub_type','value'))
assert 'gamedata'not in query and ns['ALLOWED_QUERIES']==(query,)
# Exactly one fixed SQL, no retries; credential loading only its argument.
calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)]
name=lambda n,v:isinstance(n.func,ast.Name)and n.func.id==v
q=[n for n in calls if name(n,'run_fixed_query')];assert len(q)==1;q=q[0]
loader=[n for n in calls if name(n,'load_credentials')];assert len(loader)==1 and q.args[0]is loader[0]
assert ast.unparse(q.args[1])=='query'and ast.unparse(q.keywords[0].value)=='(query,)'
for n in ast.walk(main):
 if isinstance(n,(ast.For,ast.While)):assert not any(c is q for c in ast.walk(n))
check=next(n for n in main.body if isinstance(n,ast.If)and "'--check'"in ast.unparse(n.test))
assert any(isinstance(n,ast.Return)for n in check.body)and check.end_lineno<q.lineno
assert text.index('put(active,lease)')<text.index('reply=run_fixed_query')and 'maximum_console_sessions=1,retries=0'in text
assert 'assert not any(p.exists()for p in (out,active,released))'in text
assert 'str(error)'not in text and 'repr(error)'not in text and "reply.get('diagnostic')"not in text
assert "finally:\n  try:after=attest()"in text
# Preserve original finding via an explicitly reconstructed one-line pre-fix input.
old=text.replace("names=set(current)|set(PINS)|{SELF,'var/t1372-proof-pins.json',", "names=set(current)|set(PINS)|{SELF,",1)
assert old!=text and old.replace("names=set(current)|set(PINS)|{SELF,", "names=set(current)|set(PINS)|{SELF,'var/t1372-proof-pins.json',",1)==text
p=OUT/'wrapper-prefix-reconstructed.txt'
if p.exists():assert p.read_text()==old
else:p.write_text(old)
def watched_expression(source):
 t=ast.parse(source);m=next(n for n in t.body if isinstance(n,ast.FunctionDef)and n.name=='main')
 return next(n.value for n in m.body if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='names'for x in n.targets))
def literal_watch(source):
 expr=watched_expression(source)
 return {n.value for n in ast.walk(expr)if isinstance(n,ast.Constant)and type(n.value)is str}
oldnames=literal_watch(old);newnames=literal_watch(text);pinfile='var/t1372-proof-pins.json'
assert pinfile not in oldnames and pinfile in newnames
# Pure simulated on-disk hashes: editing only pins bypassed old source/evidence
# checks (which reused in-memory PINS), but now changes the watched source hash.
files={n:'same'for n in oldnames|newnames};start={n:files[n]for n in oldnames};newstart={n:files[n]for n in newnames};files[pinfile]='changed'
assert start=={n:files[n]for n in oldnames}
assert newstart!={n:files[n]for n in newnames}
pins=json.loads((ROOT/pinfile).read_text());assert len(pins)==19 and all(sha((ROOT/p).read_bytes())==h for p,h in pins.items())
saved=json.loads((ROOT/'var/t1364-selected-save01.json').read_text());lease=json.loads((ROOT/'var/t1364-selected-save01-lease.json').read_text());terminal=json.loads((ROOT/'var/t1364-selected-save01-offline-after.json').read_text())
assert lease['status']=='released'and lease['owner']=='root'and lease['result_sha256']==sha((ROOT/'var/t1364-selected-save01.json').read_bytes())
assert all(saved[k]is True for k in ('complete','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged'))
assert terminal['epoch']==850 and terminal['phase']=='offline'and terminal['world']is None and terminal['connected']is False
assert terminal['transport']['last_close']==dict(epoch=849,complete=True,roles=['login','manager','zone'])
paths=[*pins,pinfile,'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','var/t1360_counter_learning.py','var/t1082_observe_slot2.py','tools/check_ordinary_purchase_configuration.py','docs/evidence/t1331-current-configuration01/t1331_current_configuration.py']
source_pins={p:sha((ROOT/p).read_bytes())for p in paths}
result=dict(status='finite_corrected_wrapper_and_matcher_verified',wrapper_sha256=sha(body),matcher_sha256=sha(matcher_source.encode()),query_sha256=sha(query.encode()),pins_sha256=source_pins[pinfile],pins_count=len(pins),original_finding='pins JSON not watched; memory PINS comparison cannot detect edits to pins file',reconstructed_input=True,reconstructed_sha256=sha(old.encode()),original_file_copied=False,pins_drift_counterexample_reproduced=True,corrected_pins_drift_detected=True,original_item_fields=22,output_columns=27,expected_effect=[1,1,5,200,23017],strict_matcher_checks=True,one_fixed_dispatch=True,current_prior_release_hash_matches=True,source_pins=source_pins,wrapper_imported=False,attest_called=False,loader_called=False,SQLs=0,network_calls=0)
(OUT/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
assert wrapper.read_bytes()==body and source_pins=={p:sha((ROOT/p).read_bytes())for p in paths}
print(json.dumps({k:result[k]for k in ('status','wrapper_sha256','matcher_sha256','query_sha256','pins_sha256','pins_count','pins_drift_counterexample_reproduced','corrected_pins_drift_detected','original_file_copied','SQLs','network_calls')},indent=2))
