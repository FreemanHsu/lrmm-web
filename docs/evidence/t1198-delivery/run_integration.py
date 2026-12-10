import sys,importlib.util,unittest
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tests/unit'),str(root/'tests/browser'),str(root/'gateway')]
spec=importlib.util.spec_from_file_location('refined_attack_assets',Path(__file__).with_name('refined_attack_assets.py'))
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_refined_evasion_live','test_refined_attack_live'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
