"""T1395 finite source/AST/pure matcher checks; no wrapper import or query."""
from pathlib import Path
import ast,copy,difflib,hashlib,json
R=Path('/Users/jun/Repos/lrmm-web'); O=R/'var/t1395'
def read(p): return json.loads((R/p).read_text())
def sha(p): return hashlib.sha256((R/p).read_bytes()).hexdigest()
def pure(p):
 t=ast.parse((R/p).read_text())
 assert all(isinstance(n,(ast.Assign,ast.FunctionDef,ast.Expr)) for n in t.body)
 assert not any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(t))
 d={};exec(compile(t,p,'exec'),d);return d
w=(R/'var/t1394_current_configuration.py').read_text();a=ast.parse(w)
old=(R/'var/t1372_current_configuration.py').read_text()
(O/'wrapper.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),w.splitlines(True),fromfile='T1372',tofile='T1394')))
(O/'wrapper-reviewed.py').write_text(w)
f=pure('var/t1394/matcher.py'); q=f['QUERY']; expected=f['expected_rows'](); fields=list(f['FIELDS'])
assert q==(R/'var/t1394/query.sql').read_text().strip()==(R/'var/t1392/query.sql').read_text().strip()
assert hashlib.sha256(q.encode()).hexdigest()=='b6cb5fe1e458b5fa3c49c974a098a9d09094f68c8e7f9519d4da875f49aab7ff'
assert q==(R/'var/t1367/query.sql').read_text().strip().replace('807','808')
assert fields==read('var/t1394/schema.json')['fields'] and len(fields)==27
assert expected==read('var/t1394/expected.json')==[[808,2,200]+[0]*19+[1,1,5,200,22176]]
orig=read('docs/evidence/t783-dye-item-source.json');row=next(x for x in orig['rows'] if x['item']==808)
assert [int(row['item_row'][k]) for k in fields[:22]]==expected[0][:22]
assert [int(x) for x in row['effect_row'][2:5]]==expected[0][-3:]
c=read('var/t1392/checks.json')
assert c['original']['sha256']==sha('docs/evidence/t783-dye-item-source.json')
assert c['original']['full_item_fields']==row['item_row'] and c['original']['effect_row']==row['effect_row']
assert c['original']['item_hex_sha256']==hashlib.sha256(bytes.fromhex(row['item_hex'])).hexdigest()
assert c['original']['effect_hex_sha256']==hashlib.sha256(bytes.fromhex(row['effect_hex'])).hexdigest()
assert f['classify_rows'](expected)
rejected=0
for rows in [None,[],expected*2,[expected[0][:-1]],tuple(expected),[tuple(expected[0])]]:
 assert not f['classify_rows'](rows);rejected+=1
for i in range(27):
 for val in [None,True,float(expected[0][i]),str(expected[0][i]),expected[0][i]+1]:
  bad=copy.deepcopy(expected);bad[0][i]=val
  assert not f['classify_rows'](bad);rejected+=1
main=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name=='main')
calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
moduleline=min(n.lineno for n in calls if isinstance(n.func,ast.Name) and n.func.id=='module')
sourcecheck=next(n for n in ast.walk(main) if isinstance(n,ast.Assert) and 'saved_before_import' in ast.unparse(n))
assert sourcecheck.lineno<moduleline
assert "'var/t1387_dye807_prepared.py'" in ast.unparse(main.body[1])
qc=[n for n in calls if isinstance(n.func,ast.Name) and n.func.id=='run_fixed_query'];assert len(qc)==1
assert ast.unparse(next(k.value for k in qc[0].keywords if k.arg=='allowed_queries'))=='(query,)'
assert len([n for n in calls if isinstance(n.func,ast.Name) and n.func.id=='load_credentials'])==1
assert "maximum_console_sessions=1, retries=0" in ast.unparse(main)
checkif=next(n for n in main.body if isinstance(n,ast.If) and "['--check']" in ast.unparse(n.test))
assert any(isinstance(n,ast.Return) for n in checkif.body) and checkif.end_lineno<qc[0].lineno
assert "'var/t1394-proof-pins.json'" in ast.unparse(next(n for n in main.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='names' for t in n.targets)))
s=read('var/t1390-selected-save01.json');lease=read('var/t1390-selected-save01-lease.json');term=read('var/t1390-selected-save01-offline-after.json')
assert all(s[k] is True for k in ['complete','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged'])
assert lease['status']=='released' and lease['result_sha256']==sha('var/t1390-selected-save01.json')
assert term['epoch']==857 and term['transport']['last_close']==dict(epoch=856,complete=True,roles=['login','manager','zone'])
assert len(s['source_sha256_start'])==608
assert all(sha(p)==h for p,h in s['source_sha256_start'].items())
assert s['source_sha256_start']==s['source_sha256_end']
# Cleanup and completion predicates are unchanged from the reviewed prior wrapper.
oldmain=next(n for n in ast.parse(old).body if isinstance(n,ast.FunctionDef) and n.name=='main')
for key in ['complete','source_hashes_stable','evidence_stable','offline_unchanged']:
 def assignment(m): return next(n.value for n in m.body if isinstance(n,ast.Assign) and any(ast.unparse(t)==f"result['{key}']" for t in n.targets))
 assert ast.dump(assignment(main))==ast.dump(assignment(oldmain))
release=lambda m:next(n.test for n in m.body if isinstance(n,ast.If) and "result['console_logged_out']" in ast.unparse(n.test))
assert ast.dump(release(main))==ast.dump(release(oldmain))
paths=['var/t1394_current_configuration.py','var/t1394/matcher.py','var/t1394/query.sql','var/t1394/expected.json','var/t1394/schema.json','var/t1372_current_configuration.py','var/t1367/query.sql','var/t1392/REVIEW.md','var/t1392/checks.json','docs/evidence/t783-dye-item-source.json','var/t1390-selected-save01.json','var/t1390-selected-save01-lease.json','var/t1390-selected-save01-offline-after.json','var/t1387_dye807_prepared.py']
(O/'source-sha256.json').write_text(json.dumps({p:sha(p) for p in paths},indent=2)+'\n')
result=dict(status='finite_difference_review_passed',checks=['fixed27_query_original22_and_unique_effect','strict_matcher_rejections','source608_before_dynamic_import','single_query_check_before_credentials','latest_save_released_offline857_close856','cleanup_predicates_unchanged'],matcher_rejected_cases=rejected,wrapper_sha256=sha(paths[0]),query_body_sha256=hashlib.sha256(q.encode()).hexdigest(),pins_present=(R/'var/t1394-proof-pins.json').exists(),final_pins_reviewed=False,wrapper_imported=False,SQLs=0)
(O/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
