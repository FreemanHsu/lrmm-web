"""Read-only overlay, frozen dependencies only, no public modifications."""
import hashlib,importlib.abc,importlib.util,json,sys,types,unittest
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/p)for p in ('tests/unit','tests/browser','gateway','tools')]
legacy='--legacy'in sys.argv
if not legacy:
 for relative,entry in json.loads((HERE/'dependency.json').read_text()).items():
  data=(HERE/entry['copy']).read_bytes();assert hashlib.sha256(data).hexdigest()==entry['sha256']
  name=Path(relative).stem;m=types.ModuleType(name);m.__file__=str(ROOT/relative);sys.modules[name]=m;exec(compile(data,m.__file__,'exec'),m.__dict__)
flow=types.ModuleType('test_self_effect_family_live');flow.__file__=str(ROOT/'tests/browser/test_self_effect_family_live.py');sys.modules[flow.__name__]=flow
exec(compile((HERE/'test_self_effect_family_live.py').read_bytes(),flow.__file__,'exec'),flow.__dict__)
real_spec=importlib.util.spec_from_file_location
class CandidateLoader(importlib.abc.Loader):
 def create_module(self,spec):return None
 def exec_module(self,m):m.__dict__.update(flow.__dict__)
def candidate_spec(name,location,*args,**kwargs):
 if Path(location)==ROOT/'tests/browser/test_self_effect_family_live.py':return importlib.util.spec_from_loader(name,CandidateLoader())
 return real_spec(name,location,*args,**kwargs)
with patch('importlib.util.spec_from_file_location',side_effect=candidate_spec):
 spec=real_spec('original_tests',ROOT/'tests/unit/test_self_effect_family_live_driver.py');old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)
suite=unittest.defaultTestLoader.loadTestsFromModule(old)
if not legacy:
 m=types.ModuleType('single7_driver_tests');m.__file__=str(ROOT/'tests/unit/test_single7_live_driver.py');sys.modules[m.__name__]=m
 exec(compile((HERE/'test_single7_live_driver.py').read_bytes(),m.__file__,'exec'),m.__dict__)
 suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(m))
result=unittest.TextTestRunner(verbosity=2).run(suite);raise SystemExit(not result.wasSuccessful())
