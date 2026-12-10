"""Exclusive candidate injection only; final test itself uses ordinary imports."""
from pathlib import Path
import hashlib,importlib.util,json,sys,unittest
sys.dont_write_bytecode=True
HERE=Path(__file__).parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
# Load unchanged frozen candidates; do not stub any assets or raw evidence.
g=load('slot2_exit_assets',HERE/'slot2_exit_assets.py')
t=load('test_slot2_exit_assets_public',HERE/'test_slot2_exit_assets_public.py')
suite=unittest.defaultTestLoader.loadTestsFromModule(t)
r=unittest.TextTestRunner(verbosity=2).run(suite)
print('TEST_COUNT',r.testsRun,'CANDIDATE_SHA',hashlib.sha256((HERE/'slot2_exit_assets.py').read_bytes()).hexdigest())
raise SystemExit(0 if r.wasSuccessful() else 1)
