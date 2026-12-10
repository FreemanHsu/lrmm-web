"""Read-only actual admission probe: no main/offline/credentials/SQL calls."""
from pathlib import Path
import importlib.util,json,hashlib,sys
sys.dont_write_bytecode=True
TREE=Path(__file__).resolve().parents[2];MAIN=Path('/Users/jun/Repos/lrmm-web')
sys.path[:0]=[str(TREE/'tools'),str(MAIN/'gateway'),str(MAIN/'tests/browser')]
path=Path(sys.argv[1]) if len(sys.argv)>1 else TREE/'tools/check_enchant_result_save.py'
spec=importlib.util.spec_from_file_location('t1181_probe_tool',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.ROOT=MAIN
for name in ('load_credentials','run_fixed_query','offline','refined_offline'):
 setattr(m,name,lambda *a,**k:(_ for _ in ()).throw(AssertionError('External operation forbidden')))
src=MAIN/'var/t1176-prepared02/report.json';before=src.read_bytes()
expected,r,files=m.refined_expectation(src)
assert src.read_bytes()==before and r['status']=='failed'
assert all(hashlib.sha256((MAIN/p).read_bytes()).hexdigest()==h for p,h in files.items())
print(json.dumps(dict(status='actual_read_only_admission_passed',original_status=r['status'],expected_columns=len(expected),expected=expected,evidence_file_count=len(files),report_sha256=hashlib.sha256(before).hexdigest(),tool_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),SQL_executed=False),ensure_ascii=False))
