"""Frozen helper-only dependency overlay, no product source or shared cache writes."""
from pathlib import Path
import hashlib,json,sys,types,unittest
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];DEP=Path(__file__).parent/'dependency'
sys.path[:0]=[str(ROOT/d) for d in ('tests/unit','tests/browser','gateway','tools')]
for relative,expected in json.loads((DEP/'SHA256.json').read_text()).items():
 p=DEP/Path(relative).name;data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==expected
 name=Path(relative).stem;module=types.ModuleType(name);module.__file__=str(ROOT/relative)
 sys.modules[name]=module;exec(compile(data,module.__file__,'exec'),module.__dict__)
names=sys.argv[1:] or ['test_dye807_live_driver','test_dye807_assets']
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
r=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not r.wasSuccessful())
