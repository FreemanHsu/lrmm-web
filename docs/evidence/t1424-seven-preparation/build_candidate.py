from pathlib import Path
import ast,hashlib,json
root=Path(__file__).resolve().parents[2];out=Path(__file__).resolve().parent
source=root/'tools/check_learning_result_save.py';data=source.read_text();tree=ast.parse(data)
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='expected_rows')
segment=ast.get_source_segment(data,fn)
(out/'expected_candidate.py').write_text('"""T1424 pure preparation only. No IO, transport, actual evidence, or SQL execution.\nexpected_rows below is verbatim from the pinned existing tool.\n"""\n'+segment+'\n\n'+(out/'candidate_suffix.txt').read_text())
query=(root/'var/t1363/query.sql').read_bytes();assert hashlib.sha256(query.decode().strip().encode()).hexdigest()=='32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3'
(out/'query.sql').write_bytes(query)
paths=['tools/check_learning_result_save.py','var/t1364_selected_save.py','var/t1363/query.sql','var/t1363/matcher.py','var/t1363/metadata.json','var/t1363/REVIEW.md','var/t1365/REVIEW.md','var/t1365/FINAL-ADDENDUM.md','docs/tasks/T1422-first-learning-seven.md']
(out/'sources.json').write_text(json.dumps(dict(sources={n:hashlib.sha256((root/n).read_bytes()).hexdigest()for n in paths},expected_rows_source_sha256=hashlib.sha256(segment.encode()).hexdigest(),query_string_sha256=hashlib.sha256(query.decode().strip().encode()).hexdigest()),indent=2)+'\n')
