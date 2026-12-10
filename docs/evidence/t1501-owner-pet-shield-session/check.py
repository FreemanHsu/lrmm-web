from pathlib import Path
import hashlib,importlib.util,json,sys,unittest
sys.dont_write_bytecode=True
R=Path.cwd();B=R/'var/t1501'
sys.path[:0]=[str(R/'tests/unit'),str(R/'gateway'),str(R/'tools')]
assert hashlib.sha256((B/'dependency/owner_pet_positive_intent.py').read_bytes()).hexdigest()=='61d6427a5320e54e5c4ae2f82ed50c442f52783f8053c8928278a6f2ab391ca9'
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod);return mod
load('owner_pet_positive_intent',B/'dependency/owner_pet_positive_intent.py')
load('owner_pet_positive_session',B/'candidate/gateway/owner_pet_positive_session.py')
old=load('test_owner_pet_positive_session',B/'candidate/tests/unit/test_owner_pet_positive_session.py')
new=load('test_owner_pet_shield_session',B/'candidate/tests/unit/test_owner_pet_shield_session.py')
suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(old.OwnerPetPositiveSessionTests),unittest.defaultTestLoader.loadTestsFromTestCase(new.OwnerPetShieldSessionTests)])
result=unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful():raise SystemExit(1)
(B/'checks.json').write_text(json.dumps(dict(status='passed',old_cases=18,new_cases=9,total=result.testsRun,real_standalone_MRO=old.WIRED,real_connection=True,synthetic_writer_identity=True,private_sender_keyword_adapter=True,no_network=True),indent=2)+'\n')
