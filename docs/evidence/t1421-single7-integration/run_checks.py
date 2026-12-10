"""Pure candidate/fixture overlay; no public source writes or live entry calls."""
import hashlib,importlib.util,importlib.abc,json,sys,types,unittest
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/p)for p in ('tests/unit','tests/browser','gateway','tools')]
legacy='--legacy'in sys.argv
if not legacy:
    manifest=json.loads((HERE/'dependency.json').read_text())
    for relative,entry in manifest.items():
        data=(HERE/entry['copy']).read_bytes();assert hashlib.sha256(data).hexdigest()==entry['sha256']
        name=Path(relative).stem;module=types.ModuleType(name);module.__file__=str(ROOT/relative);sys.modules[name]=module
        exec(compile(data,module.__file__,'exec'),module.__dict__)
real_spec=importlib.util.spec_from_file_location
class CandidateLoader(importlib.abc.Loader):
    def create_module(self,spec):return None
    def exec_module(self,module):
        module.__file__=str(ROOT/'tests/browser/test_learning_playable_live.py')
        exec(compile((HERE/'test_learning_playable_live.py').read_bytes(),module.__file__,'exec'),module.__dict__)
def candidate_spec(name,location,*args,**kwargs):
    if Path(location)==ROOT/'tests/browser/test_learning_playable_live.py':
        return importlib.util.spec_from_loader(name,CandidateLoader())
    return real_spec(name,location,*args,**kwargs)
name='candidate_learning_tests';module=types.ModuleType(name);module.__file__=str(ROOT/'tests/unit/test_learning_playable_live_driver.py');sys.modules[name]=module
with patch('importlib.util.spec_from_file_location',side_effect=candidate_spec):
    exec(compile((HERE/'test_learning_playable_live_driver.py').read_bytes(),module.__file__,'exec'),module.__dict__)
classes=['StageTests','TargetLearningStageTests','CounterLearningFlowTests']+([]if legacy else ['SevenLearningFlowTests'])
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name+'.'+c)for c in classes)
result=unittest.TextTestRunner(verbosity=2).run(suite);raise SystemExit(not result.wasSuccessful())
