"""Exact frozen wear_raw dependency overlay in memory, never a second implementation."""
import ast,hashlib,json,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as driver
SOURCE=Path('/Users/jun/.codex/worktrees/t1251/lrmm-web/tests/browser/test_equipment_enchant_live.py')
PIN='2ff893a30993868e204cff64a6e96164a342477663a3f3be46eba544a374abd5'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def frozen():
 text=SOURCE.read_text();tree=ast.parse(text);node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='wear_raw')
 segment=ast.get_source_segment(text,node);assert hashlib.sha256(segment.encode()).hexdigest()==PIN
 return node,segment
node,segment=frozen();before=sha(SOURCE)
exec(compile(ast.Module(body=[node],type_ignores=[]),str(SOURCE),'exec'),driver.__dict__)
# Existing helper imports the actual injected function; no asset/model/raw proof mock.
import synergy_upgrade_assets as assets
assets.wear_raw=driver.wear_raw
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_synergy_upgrade_assets','test_blessed_synergy_assets','test_synergy_upgrade_live_driver'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
frozen()
manifest=dict(synthetic=True,network=False,source=str(SOURCE),function_sha256=PIN,driver_file_before=before,driver_file_after=sha(SOURCE),
 helper_sha256=sha(ROOT/'tests/browser/synergy_upgrade_assets.py'),fixture_sha256=sha(ROOT/'tests/unit/test_synergy_upgrade_assets.py'),
 test_sha256=sha(ROOT/'tests/unit/test_blessed_synergy_assets.py'),tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
path=ROOT/'var/t1250'/('dependency-'+sys.argv[1]+'.json');assert not path.exists();path.write_text(json.dumps(manifest,indent=2)+'\n')
if result.wasSuccessful():
 import test_synergy_upgrade_assets as f
 observed={}
 for code in (0,2,5,6):
  a,b,records,rows=f.chain(code);observed[str(code)]=assets.synergy_asset_observation(a,a,b,records,rows)
 assert observed==json.loads((ROOT/'var/t1250/legacy-proof-before.json').read_text())
 print('All four complete legacy proofs unchanged')
raise SystemExit(not result.wasSuccessful())
