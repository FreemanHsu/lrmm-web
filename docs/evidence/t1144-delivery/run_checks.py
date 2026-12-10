"""Borrow only the actual T1143 pure module/codec; no substitute or copied product."""
import hashlib, importlib.util, json, sys, unittest
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
DEP=Path('/Users/jun/.codex/worktrees/t1143/lrmm-web/gateway')
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'gateway'),str(ROOT/'tools')]
names=('pet_equipment','pet_unequip_intent')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before={str(DEP/(n+'.py')):sha(DEP/(n+'.py')) for n in names}
for name in names:
 spec=importlib.util.spec_from_file_location(name,DEP/(name+'.py'))
 module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
print(json.dumps({'actual_read_only_dependencies':before}),flush=True)
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_pet_unequip_session','test_pet_equipment_session'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
after={p:sha(Path(p)) for p in before}
print(json.dumps({'dependency_sources_stable':before==after,'run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors)}),flush=True)
raise SystemExit(0 if result.wasSuccessful() and before==after else 1)
