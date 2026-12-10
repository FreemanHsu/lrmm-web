from pathlib import Path
import json,hashlib
p=Path(__file__).resolve().parent
source=p.parent/'t1420/test_counter_learning_seven_unit.py';data=source.read_bytes();expected='210e5af7767db10396bbed184a0de62856187bce21c75401541225a528c401c1'
assert hashlib.sha256(data).hexdigest()==expected
(p/'dependency/test_counter_learning_seven.py').write_bytes(data)
m=json.loads((p/'dependency.json').read_text());m['tests/unit/test_counter_learning_seven.py']=dict(copy='dependency/test_counter_learning_seven.py',sha256=expected);(p/'dependency.json').write_text(json.dumps(m,indent=2)+'\n')
f=p/'test_learning_playable_live_driver.py';s=f.read_text();start=s.index('class SevenLearningFlowTests');end=s.index('    def run_single7_fixture',start)
s=s[:start]+'class SevenLearningFlowTests(unittest.TestCase):\n'+s[end:]
prefix=s[:start];tail=s[start:].replace('import test_counter_learning_assets as fixture','import test_counter_learning_seven as fixture').replace('        self_test=self\n','').replace('self_test.prepare7(fixture)','fixture.prepare(skill=7)').replace('self_test.learned7(fixture,self.s,self.rows)','fixture.learned(self.s,self.rows,skill=7)');f.write_text(prefix+tail)
f=p/'run_checks.py';s=f.read_text().replace('import hashlib,importlib.util,json,sys,types,unittest','import hashlib,importlib.util,importlib.abc,json,sys,types,unittest')
a=s.index('def candidate_spec(');b=s.index("name='candidate_learning_tests'",a)
s=s[:a]+'''class CandidateLoader(importlib.abc.Loader):
    def create_module(self,spec):return None
    def exec_module(self,module):
        module.__file__=str(ROOT/'tests/browser/test_learning_playable_live.py')
        exec(compile((HERE/'test_learning_playable_live.py').read_bytes(),module.__file__,'exec'),module.__dict__)
def candidate_spec(name,location,*args,**kwargs):
    if Path(location)==ROOT/'tests/browser/test_learning_playable_live.py':
        return importlib.util.spec_from_loader(name,CandidateLoader())
    return real_spec(name,location,*args,**kwargs)
'''+s[b:];f.write_text(s)
