import sys,importlib.util,unittest
from pathlib import Path
root=Path('/Users/jun/.codex/worktrees/t1090/lrmm-web');candidate=Path('/private/tmp/t1093-driver-review/candidate')
sys.path[:0]=[str(root/'tests/unit'),str(root/'tests/browser')]
import _paths
for name,relative in [('test_pet_target_live','tests/browser/test_pet_target_live.py'),('test_pet_positive_other_live_driver','tests/unit/test_pet_positive_other_live_driver.py')]:
 spec=importlib.util.spec_from_file_location(name,candidate/relative)
 module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_pet_positive_other_live_driver','test_pet_positive_live_driver','test_pet_positive_self_live_driver'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
