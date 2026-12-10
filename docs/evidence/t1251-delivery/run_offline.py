"""Exact dependency overlay only; no live calls or modified production assets."""
from pathlib import Path
import sys,importlib.util,unittest,hashlib,json
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tests/unit'),str(root/'tests/browser'),str(root/'gateway'),str(root/'tools')]
for name in ('synergy_upgrade_assets','test_synergy_upgrade_assets'):
    path=root/'var/t1251/dependency'/f'{name}.py'
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module)
    print(name,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
suite=unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:] or ['test_synergy_upgrade_live_driver'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
