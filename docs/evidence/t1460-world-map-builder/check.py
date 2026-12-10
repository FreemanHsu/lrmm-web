"""Load only the candidate asset builder and resource tests, not a root wrapper."""
import argparse,importlib.util,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);v=importlib.util.module_from_spec(spec);sys.modules[name]=v;spec.loader.exec_module(v);return v
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--client-root',type=Path,required=True);a=p.parse_args()
 load('build_world_map_assets',ROOT/'var/t1460/build_world_map_assets.py')
 test=load('test_world_map_assets',ROOT/'var/t1460/test_world_map_assets.py');test.CLIENT=a.client_root
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test));raise SystemExit(not r.wasSuccessful())
