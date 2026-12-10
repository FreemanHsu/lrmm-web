import importlib.util,hashlib,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];p=ROOT/'var/t1398/provider/shop_purchase_profile.py'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='9398d2f80bb24137aafc6c86ce0fd4d8949181904d04c1dd031a7d319ded3526'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
load('shop_purchase_profile',p)
m=load('t1398_tests',ROOT/'tests/unit/test_dye807_assets.py')
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(m))
assert hashlib.sha256(p.read_bytes()).hexdigest()=='9398d2f80bb24137aafc6c86ce0fd4d8949181904d04c1dd031a7d319ded3526'
raise SystemExit(not r.wasSuccessful())
