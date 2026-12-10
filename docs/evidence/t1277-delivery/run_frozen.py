"""Only frozen dependency bytes loaded; no asset gate mock or transport actions."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import hashlib,importlib.util,json,unittest
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tests/unit'),str(root/'tests/browser')]
import _paths
folder=root/'var/t1276-dependency'
pins={'refined_attack_assets.py':'f4ac9e580cfa23ffe400ddc6cb7b4a84f2c490bca2dce49998e04adecca85727','test_refined_strength_assets.py':'6a3865024c0f40f221ac360bcd7ca272f49464d13b80e779a00fc6126e19dae3'}
for name,digest in pins.items():assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest
spec=importlib.util.spec_from_file_location('refined_attack_assets',folder/'refined_attack_assets.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
assert Path(m.__file__)==folder/'refined_attack_assets.py'
spec=importlib.util.spec_from_file_location('frozen_strength_fixtures',folder/'test_refined_strength_assets.py')
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
base,after,records=f.acquired()
m.asset_observation(base,records[0]['after'],after,records,mode='acquisition',profile_id=f.PROFILE)
before=f.prepared();after,record=f.enchant(before)
m.asset_observation(before,before,after,[record],mode='prepared',profile_id=f.PROFILE)
print('Frozen actual model builders: acquisition and prepared asset proofs passed')
suite=unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:]or['test_refined_strength_live','test_refined_evasion_live','test_refined_attack_live'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
print(json.dumps(dict(frozen_dependencies=pins,asset_gate_mocked=False,tests=result.testsRun,passed=result.wasSuccessful())))
raise SystemExit(not result.wasSuccessful())
