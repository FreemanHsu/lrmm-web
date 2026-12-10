"""T1365 final AST/text delta only, no wrapper imports or execution."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1365'
sha=lambda b:hashlib.sha256(b).hexdigest()
p=ROOT/'var/t1364_selected_save.py';raw=p.read_bytes();text=raw.decode();tree=ast.parse(text)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
req=next(n for n in main.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='required'for t in n.targets))
assert isinstance(req.value,ast.Set)
required={e.value if isinstance(e,ast.Constant)else 'var/t1364_selected_save.py' for e in req.value.elts}
assert all(isinstance(e,ast.Constant)and type(e.value)is str or isinstance(e,ast.Name)and e.id=='SELF'for e in req.value.elts)
wanted={'var/t1364_selected_save.py','var/t1360-learning01/report.json','var/t1360-learning01/packets.ndjson','var/t1360-learning01/root-audit.json','var/t1360-learning01/execution-sources.tar.gz','var/t1360-learning01/execution-source-members.json','var/t1360-lease01.json','var/t1362/audit.json','var/t1362/REVIEW.md','var/t1363/expected.json','var/t1363/query.sql','var/t1363/metadata.json','var/t1365/REVIEW.md','var/t1365/checks.json','tools/check_learning_result_save.py'}
assert required==wanted
assert 'assert required<=set(pins) and all(sha(ROOT/p)==h for p,h in pins.items())' in text
independent=[n for n in main.body if isinstance(n,ast.Assert)and 'independent[' in ast.unparse(n.test)]
assert len(independent)==2
joined=' '.join(ast.unparse(n.test)for n in independent)
for token in ("independent['status'] == 'independent_local_evidence_verified'", "independent['report_sha256'] == a['report_sha256']", "independent['raw_sha256'] == a['raw_sha256']", "independent['archive_sha256'] == sha(ROOT / 'var/t1360-learning01/execution-sources.tar.gz')", "independent['source_count'] == len(r['source_sha256'])", "independent['lease_released'] is True", "independent['offline_epoch'] == r['terminal_state']['epoch']"):
 assert token in joined,token
query_call=next(n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='run_fixed_query')
assert max(n.end_lineno for n in independent)<query_call.lineno
# Exact reverse of the declared insertion must reproduce the originally reviewed bytes.
lines=text.splitlines(keepends=True);old=[]
for line in lines:
 if line.startswith(' required=') or line.startswith(' independent=') or line.startswith(' assert independent['):continue
 if line.startswith(' assert required<=set(pins)'):continue
 if line==" pins=read(ROOT/'var/t1364-proof-pins.json')\n":line=" pins=read(ROOT/'var/t1364-proof-pins.json');assert all(sha(ROOT/p)==h for p,h in pins.items())\n"
 old.append(line)
assert sha(''.join(old).encode())=='ccc732a3e37f9ba249a91814c531561809e62ae430c0075d59fa1dc3402394e3'
original=json.loads((OUT/'SHA256.json').read_text());assert all(sha((OUT/f).read_bytes())==h for f,h in original.items())
result=dict(status='final_declared_delta_verified',wrapper_sha256=sha(raw),previous_wrapper_sha256=sha(''.join(old).encode()),required_pins=sorted(required),independent_semantics=joined,original13_check_artifacts_unchanged=True,remaining_execution_logic_byte_identical=True,wrapper_imported=False,SQLs=0,attest_calls=0,pins_generation_not_executed=True)
(OUT/'final-delta-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
assert p.read_bytes()==raw
print(json.dumps(dict(status=result['status'],wrapper_sha256=result['wrapper_sha256'],required_pins=len(required),previous_artifacts_unchanged=True,remaining_logic_byte_identical=True),indent=2))
