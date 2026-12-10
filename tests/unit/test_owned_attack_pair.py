"""Pure fake browser transport; actual OwnedSession guard and response binding."""
import ast,copy,importlib.util,json,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
P=Path(__file__).resolve().parents[1]/'browser/live_owned_session.py'
spec=importlib.util.spec_from_file_location('owned_pair_candidate',P)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Out:
 def __truediv__(self,_):return self
 def write_text(self,value):self.value=json.loads(value)
class Request:
 def __init__(self,body,path='/api/attack'):
  self.method='POST';self.url=m.ORIGIN+path;self.post_data_json=copy.deepcopy(body)
class Route:
 def __init__(self,page,request):self.page=page;self.request=request;self.aborted=False
 def continue_(self):self.page.forwarded.append(self.request)
 def abort(self):self.aborted=True;self.page.aborted.append(self.request)
class Response:
 def __init__(self,request,status=200,body=None):self.request=request;self.status=status;self.body={'sent':True}if body is None else body
 def json(self):return copy.deepcopy(self.body)
class Page:
 def __init__(self):
  self.handlers={};self.forwarded=[];self.aborted=[];self.clicks=0;self.action=lambda:None;self.busy=False;self.waits=0;self.expect=None
  self.state={'ready':True,'phase':'online','epoch':9,'world':{'player':{'hp':100},'entities':{'4:27':{'kind':4,'id':27,'resource':89,'entry_generation':12,'hp':100}},'pets':{'0:2':{'storage':0,'slot':2,'generation':4,'variant':0,'hp':100}}}}
 def route(self,pattern,guard):self.guard=guard
 def on(self,name,callback):self.handlers.setdefault(name,[]).append(callback)
 def remove_listener(self,name,callback):self.handlers[name].remove(callback)
 def emit(self,name,value):
  for cb in list(self.handlers.get(name,[])):cb(value)
 def locator(self,selector):return self
 def click(self):self.clicks+=1;self.action()
 def evaluate(self,script):return copy.deepcopy(self.state)if "live.get('/api/state')"in script else not self.busy
 def wait_for_timeout(self,_):self.waits+=1;raise AssertionError('Test must terminate without waiting')
 def dispatch(self,body,path='/api/attack'):
  req=Request(body,path);route=Route(self,req);self.guard(route);return req
 def respond(self,request,status=200,body=None):
  reply=Response(request,status,body);self.emit('response',reply)
  if self.expect is not None:self.expect.value=reply
 def expect_response(self,predicate,timeout):
  page=self
  class Wait:
   value=None
   def __enter__(self):page.expect=self;return self
   def __exit__(self,*a):page.expect=None
  return Wait()
class OwnedAttackPairTests(unittest.TestCase):
 def setUp(self):
  self.pin=patch.object(m,'source_hashes',return_value={'code':'fixed'});self.pin.start();self.addCleanup(self.pin.stop)
  self.page=Page();self.s=m.OwnedSession(self.page,Out(),{});self.s.owned=True
  a={'epoch':9,'target':'4:27','expected_target':{'resource':89,'entry_generation':12},'actor':3}
  self.bodies=[a,dict(a,actor=2,generation=4)]
 def clean(self):
  self.assertIsNone(self.s.armed);self.assertIsNone(getattr(self.s,'_attack_pair',None));self.assertTrue(self.s.owned)
  self.assertEqual(self.page.handlers.get('response',[]),[]);self.assertEqual(self.page.handlers.get('requestfailed',[]),[])
 def test_complete_reversed_responses_and_unrelated_request(self):
  def action():
   first=self.page.dispatch(self.bodies[0]);second=self.page.dispatch(self.bodies[1])
   self.page.respond(Request(self.bodies[0]),500) # same body, different request is not this operation
   self.page.respond(second);self.page.respond(first)
  self.page.action=action;r=self.s.click_attack_pair('#battle-attack',self.bodies)
  self.assertEqual((r['status'],r['dispatched']),('complete',2));self.assertEqual(self.page.clicks,1)
  self.assertEqual([x['http_status']for x in self.s.report['requests']],[200,200]);self.clean()
 def test_reversed_failure_records_correct_row(self):
  def action():
   first=self.page.dispatch(self.bodies[0]);second=self.page.dispatch(self.bodies[1]);self.page.respond(second);self.page.respond(first,500)
  self.page.action=action
  with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
  self.assertEqual([x['http_status']for x in self.s.report['requests']],[500,200]);self.assertEqual(len(self.page.forwarded),2);self.clean()
 def test_zero_and_one_prefix_are_partial_without_retry(self):
  for count in (0,1):
   self.page.action=(lambda:None)if count==0 else lambda:self.page.respond(self.page.dispatch(self.bodies[0]))
   r=self.s.click_attack_pair('#battle-attack',self.bodies)
   self.assertEqual((r['status'],r['dispatched']),('partial',count));self.clean()
  self.assertEqual(self.page.clicks,2);self.assertEqual(len(self.page.forwarded),1)
 def test_wrong_order_and_third_are_rejected(self):
  for sequence,count in [([1],0),([0,1,1],2)]:
   def action():
    for index in sequence:self.page.dispatch(self.bodies[index])
   self.page.action=action
   with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
   self.assertEqual(len(self.page.forwarded),count);self.page.forwarded.clear();self.clean()
 def test_first_failure_revokes_remaining(self):
  def action():
   first=self.page.dispatch(self.bodies[0]);self.page.respond(first,503);self.page.dispatch(self.bodies[1])
  self.page.action=action
  with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
  self.assertEqual(len(self.page.forwarded),1);self.assertEqual(len(self.page.aborted),1);self.clean()
 def test_failed_request_and_click_exception_cleanup(self):
  def action():self.page.emit('requestfailed',self.page.dispatch(self.bodies[0]))
  self.page.action=action
  with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
  self.clean()
  self.page.action=lambda:(_ for _ in ()).throw(RuntimeError('Synthetic click error'))
  with self.assertRaises(RuntimeError):self.s.click_attack_pair('#battle-attack',self.bodies)
  self.clean()
 def test_strict_shape_pair_scope_and_current_generation_before_dom(self):
  edits=[lambda b:b[0].update(epoch=True),lambda b:b[1].update(generation=True),lambda b:b[1].update(actor=3),lambda b:b[1].update(target='4:28'),lambda b:b[0].update(extra=0),lambda b:b[1]['expected_target'].update(entry_generation=13)]
  for edit in edits:
   b=copy.deepcopy(self.bodies);edit(b)
   with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',b)
  self.page.state['world']['pets']['0:2']['generation']=5
  with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
  self.assertEqual(self.page.clicks,0);self.assertEqual(self.page.forwarded,[])
 def test_frozen_bodies_and_strict_wire_bool(self):
  original=copy.deepcopy(self.bodies)
  def action():
   self.bodies[1]['generation']=99
   first=self.page.dispatch(original[0]);self.page.respond(first)
   bad=copy.deepcopy(original[1]);bad['generation']=True
   self.page.dispatch(bad)
  self.page.action=action
  with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
  self.assertEqual(self.s.report['attack_pairs'][0]['bodies'],original);self.assertEqual(len(self.page.forwarded),1);self.clean()
 def test_source_drift_and_economic_route_zero_send(self):
  for economic in (False,True):
   def action():
    if economic:self.page.dispatch(self.bodies[0],'/api/shop/buy-one')
    else:
     with patch.object(m,'source_hashes',return_value={'code':'changed'}):self.page.dispatch(self.bodies[0])
   self.page.action=action
   with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
   self.assertEqual(self.page.forwarded,[]);self.clean()
 def test_original_single_click_can_close_after_partial(self):
  self.page.action=lambda:None;self.s.click_attack_pair('#battle-attack',self.bodies)
  self.page.action=lambda:self.page.respond(self.page.dispatch({},'/api/logout'))
  self.assertEqual(self.s.click('#logout','/api/logout',{}),{'sent':True})
  self.assertEqual(self.s.report['requests'][-1],{'path':'/api/logout','body':{},'http_status':200})
  self.assertIsNone(self.s.armed)
 def test_missing_response_stops_and_cleanup_does_not_replay(self):
  self.page.action=lambda:self.page.dispatch(self.bodies[0])
  with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
  self.assertEqual(len(self.page.forwarded),1)
  self.assertEqual(self.s.report['attack_pairs'][-1]['replies'],[None]);self.clean()
 def test_failed_local_save_before_continue_is_not_dispatched(self):
  original=self.s.save
  def save():
   if len(self.s.report['requests'])==1 and not getattr(self,'save_failed',False):
    self.save_failed=True;raise OSError('Synthetic storage failure')
   original()
  self.s.save=save
  self.page.action=lambda:self.page.dispatch(self.bodies[0])
  with self.assertRaises(AssertionError):self.s.click_attack_pair('#battle-attack',self.bodies)
  self.assertEqual(self.page.forwarded,[])
  self.assertEqual(self.s.report['attack_pairs'][-1]['dispatched'],0);self.clean()
if __name__=='__main__':unittest.main()
