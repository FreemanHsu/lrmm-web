import hashlib,json,sys,types,unittest
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/p) for p in ('tests/unit','tests/browser','gateway','tools')]
for relative,expected in json.loads((Path(__file__).parent/'dependency-sha.json').read_text()).items():
    path=Path(__file__).parent/'dependency'/Path(relative).name
    data=path.read_bytes();assert hashlib.sha256(data).hexdigest()==expected
    name=path.stem;module=types.ModuleType(name);module.__file__=str(ROOT/relative);sys.modules[name]=module
    exec(compile(data,module.__file__,'exec'),module.__dict__)
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in ('test_dye807_assets','test_dye807_live_driver'))
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
