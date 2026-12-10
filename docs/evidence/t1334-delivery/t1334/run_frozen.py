"""T1334 finite frozen-provider composition. No main/IO transport invocation."""
import hashlib,importlib.util,json,runpy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'var/t1334'
DEP=ROOT/'var/t1334-dependency'
sys.dont_write_bytecode=True
sys.path[:0]=[str(DEP),str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
pins=json.loads((OUT/'dependency-pins.json').read_text())
for name,expected in pins.items():
 path=DEP/name
 assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
 key=path.stem
 spec=importlib.util.spec_from_file_location(key,path)
 module=importlib.util.module_from_spec(spec);sys.modules[key]=module;spec.loader.exec_module(module)
 assert Path(module.__file__).resolve()==path.resolve()
names=['test_refined_'+x+'_assets' for x in ('wisdom','attack','evasion','strength','agility','accuracy')]
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
result=unittest.TextTestRunner(verbosity=1).run(suite)
for name,expected in pins.items():assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==expected
if not result.wasSuccessful():raise SystemExit(1)
runpy.run_path(str(OUT/'compatibility.py'),run_name='__main__')
loaded={}
for module in list(sys.modules.values()):
 path=getattr(module,'__file__',None)
 if path and Path(path).is_file() and Path(path).resolve().is_relative_to(ROOT):
  p=Path(path).resolve();loaded[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
(OUT/'loaded-sources.json').write_text(json.dumps(loaded,sort_keys=True,indent=2)+'\n')
print('Frozen providers unchanged; all old full outputs equal; loaded source manifest saved')
