"""Extract the real candidate walk; replace only UI/transport with finite memory stubs."""
import ast,copy,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'tests/browser/test_fireball_live.py'
DATA=json.loads((ROOT/'tests/fixtures/bounded_party_plans.json').read_text())
def require(ok,message):
 if not ok:raise AssertionError(message)
ns={'require':require,'deepcopy':copy.deepcopy,'complete':lambda s:True,'PLAN':'exact extracted PLAN token'}
tree=ast.parse(SOURCE.read_text());walk_node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='walk')
exec(compile(ast.Module(body=[walk_node],type_ignores=[]),'candidate-walk','exec'),ns);walk=ns['walk']
class Page:
 def __init__(self,x):self.x=x;self.plans=[];self.commands=[]
 def wait_for_function(self,*args,**kw):pass
 def evaluate(self,code,arg=None):
  if code==ns['PLAN']:
   self.plans.append(copy.deepcopy(arg))
   return copy.deepcopy(DATA['defaultPlan']if 'maxSteps'not in arg else DATA['candidates'][str(arg['maxSteps'])]['plan'])
  if '__ownedPartyContext.plan=w.command' in code:
   self.commands.append(copy.deepcopy(arg));self.x.after=True;return
  raise AssertionError('Unexpected mocked page expression')
class Owned:
 def __init__(self):self.page=Page(self);self.after=False;self.report={};self.writes=[];self.snapshots=[];self.saves=0;self.fail_write=False
 def state(self):return {'epoch':899 if self.after else 898,'world':{'map':'003'if self.after else'057','player':{'hp':1}}}
 def write(self,path,body,action):
  self.writes.append((path,copy.deepcopy(body)))
  if self.fail_write:raise RuntimeError('synthetic dispatched uncertainty')
  action()
 def wait(self,predicate,**kw):s=self.state();require(predicate(s),'Mock terminal must satisfy original predicate');return s
 def snapshot(self,label,s):self.snapshots.append(label)
 def save(self):self.saves+=1
class Checks(unittest.TestCase):
 def test_default_original_eight_once_no_new_report(self):
  x=Owned();walk(x,[180,84],transition='003')
  self.assertEqual(x.page.plans,[{'x':180,'y':84,'avoidExits':False}]);self.assertEqual(len(x.writes),1);self.assertEqual(x.report,{})
  self.assertEqual(x.writes[0][1],DATA['defaultPlan']['body']);self.assertEqual(x.page.commands[0],DATA['defaultPlan'])
 def test_actual_eight_reject_seven_pass_exact_single_command(self):
  x=Owned();walk(x,[180,84],transition='003',candidate_guard=lambda p:DATA['candidates'][str(p['options']['maxSteps'])]['accepted'])
  self.assertEqual([p['maxSteps']for p in x.page.plans],[8,7]);self.assertEqual(len(x.writes),1)
  chosen=DATA['candidates']['7']['plan'];self.assertEqual(x.writes[0][1],chosen['body']);self.assertEqual(x.page.commands,[chosen])
  self.assertEqual([v['status']for v in x.report['move_candidate_plans'][0]['attempts']],['guard_rejected','accepted'])
 def test_no_candidate_zero_write(self):
  x=Owned()
  with self.assertRaisesRegex(AssertionError,'No safe unsent'):walk(x,[180,84],transition='003',candidate_guard=lambda p:False)
  self.assertEqual([p['maxSteps']for p in x.page.plans],list(range(8,0,-1)));self.assertEqual(x.writes,[]);self.assertEqual(x.page.commands,[])
 def test_each_first_accepted_candidate_exactly_one_write(self):
  for chosen in range(8,0,-1):
   x=Owned();walk(x,[180,84],transition='003',candidate_guard=lambda p:p['options']['maxSteps']==chosen)
   self.assertEqual(len(x.writes),1);self.assertEqual(x.page.commands[0]['options']['maxSteps'],chosen)
 def test_guard_exception_and_nonbool_stop_without_shortening(self):
  def bad(p):raise RuntimeError('synthetic guard failure')
  for guard in (bad,lambda p:1,lambda p:None):
   x=Owned()
   with self.assertRaises((AssertionError,RuntimeError)):walk(x,[180,84],transition='003',candidate_guard=guard)
   self.assertEqual(len(x.page.plans),1);self.assertEqual(x.writes,[]);self.assertEqual(x.report['move_candidate_plans'][0]['attempts'][0]['status'],'guard_error')
 def test_guard_cannot_mutate_selected_plan(self):
  x=Owned()
  def guard(p):p['body']['actors'][0]['target']=[0,0];p['options']['maxSteps']=99;return True
  walk(x,[180,84],transition='003',candidate_guard=guard)
  self.assertEqual(x.writes[0][1],DATA['candidates']['8']['plan']['body']);self.assertEqual(x.page.commands[0]['options']['maxSteps'],8)
 def test_write_failure_never_selects_or_sends_another_candidate(self):
  x=Owned();x.fail_write=True
  with self.assertRaises(RuntimeError):walk(x,[180,84],transition='003',candidate_guard=lambda p:True)
  self.assertEqual(len(x.writes),1);self.assertEqual(len(x.page.plans),1);self.assertEqual(x.page.commands,[])
if __name__=='__main__':unittest.main()
