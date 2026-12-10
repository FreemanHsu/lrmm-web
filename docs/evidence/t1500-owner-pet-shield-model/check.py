"""Only synthetic candidates; no live entry, source/identity capture or cache writes."""
from pathlib import Path
import importlib.util,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'gateway')]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
candidate=ROOT/'var/t1500/candidate'
load('owner_pet_positive_intent',candidate/'gateway/owner_pet_positive_intent.py')
t=load('t1500_candidate_test',candidate/'tests/unit/test_owner_pet_positive_intent.py')
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(t))
sys.exit(0 if r.wasSuccessful()else 1)
