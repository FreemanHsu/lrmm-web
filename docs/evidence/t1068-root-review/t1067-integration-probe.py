import sys, importlib.util, json, uuid, tempfile, copy, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.dont_write_bytecode=True
TASK=Path('/Users/jun/.codex/worktrees/t1067/lrmm-web');ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.path[:0]=[str(TASK/'tests/browser'),str(ROOT/'gateway')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
u=load('t1067_fixture',TASK/'tests/unit/test_npc300_recall_preparation.py');f=u.f
r=load('t1068_root',ROOT/'var/t1060_root_runner.py');r.CHARACTER='arlen1707';r.SLOT=0;r.CHARACTER_PROFILE='slot0-pocket8'
import live_owned_session as live
lease=dict(phase='preparation',script_sha256='pin',expires_at_utc='2099-01-01T00:00:00+00:00')
class Adapter(u.Session):
 def state(self):return copy.deepcopy(self.s)
 def wait(self,predicate,timeout=40):return super().wait(predicate,timeout)
 def write(self,path,expected,action,*,fresh=False):
  self.armed=(path,copy.deepcopy(expected),fresh)
  body=dict(expected,request_id=str(uuid.uuid4())) if fresh else expected
  class Route:
   request=SimpleNamespace(method='POST',url=live.ORIGIN+path,post_data_json=body)
   continued=False
   def continue_(route):route.continued=True
   def abort(route):pass
  route=Route();self.guard(route);assert route.continued, self.report['errors']
  if path=='/api/logout':
   c=self.closing;self.s.update(phase='offline',connected=False,ready=False,world=None,latest=[],pending=None,epoch=c['public']+1,
    transport=dict(zone_connections=0,handoffs=[],last_close=dict(epoch=c['attempt'],complete=True,roles=c['roles'])))
   return
  action()
  after,rows,life,sent=u.step(self.s,self.rows,expected['active_slot'],rid=body['request_id'])
  assert sent==body
  if self.failure=='unconfirmed':after['world']['pet_operation']['status']='unconfirmed'
  if self.failure=='wrong_receipt':after['world']['pet_operation']['request_id']='wrong'
  if self.failure=='missing_8e':rows=[q for q in rows if not q['data'].startswith('8e')]
  self.s=after;self.rows+=rows
  with self.raw.open('a') as out:
   for row in rows:out.write(json.dumps(row)+'\n')
Owned=r.make_session(Adapter,None,None,None,SimpleNamespace(lease='unread',lease_sha256='pin'),{},lease)
class Tests(unittest.TestCase):
 def session(self,d,count=3,failure=None):
  s,rows=u.fixture(count);o=Owned.__new__(Owned);Adapter.__init__(o,s,rows,Path(d)/'raw')
  o.failure=failure;o.source={};o.extra_sources=();o.confirmed_recalls=[];o.context=None;o.recovery=None;o.resync_stages=set();o.armed=None
  o.last_move=o.last_move_before=o.last_npc=o.last_npc_before=None
  o.report['errors']=[];o.selections=[dict(context=dict(epoch=s['epoch'],retry=s['retry'],last_close=s['transport']['last_close']))]
  return o
 def run_component(self,o):return f.prepare_slot0_pocket_roster(o.page,o,o.report,raw_path=o.raw,entry_offset=0)
 def test_zero_one_three_actual_root_callbacks_and_dispatch(self):
  for count in (0,1,3):
   with self.subTest(count=count),tempfile.TemporaryDirectory(dir='/private/tmp/t1068-review') as d:
    o=self.session(d,count);self.run_component(o)
    self.assertEqual(len(o.confirmed_recalls),count)
    self.assertEqual([q['stage'] for q in o.report['recall_root_boundaries']],['fresh']+['confirm_before','confirmed']*count)
    self.assertEqual(o.report['recall_preparation']['status'],'confirmed')
    o.close();self.assertTrue(o.report['normal_close_verified'])
    self.assertEqual([q['path'] for q in o.report['requests']],['/api/characters/select']+['/api/pets/recall']*count+['/api/logout'])
 def test_receipt_and_raw_failures_stop_next_recall_but_close(self):
  for failure in ('unconfirmed','wrong_receipt','missing_8e'):
   with self.subTest(failure=failure),tempfile.TemporaryDirectory(dir='/private/tmp/t1068-review') as d:
    o=self.session(d,failure=failure)
    with self.assertRaises(AssertionError):self.run_component(o)
    self.assertEqual(o.report['recall_preparation']['attempts'],[0]);self.assertEqual(o.confirmed_recalls,[])
    self.assertEqual(len(o.report['requests']),2)
    o.close();self.assertTrue(o.report['normal_close_verified'])
    with self.assertRaises(AssertionError):self.run_component(o)
    self.assertEqual(len(o.report['requests']),3)
 def test_confirmed_boundary_rejects_old_epoch_and_next_write(self):
  with tempfile.TemporaryDirectory(dir='/private/tmp/t1068-review') as d:
   o=self.session(d);original=o.recall_preparation_boundary
   def changed(stage,b,a):
    if stage=='confirmed':a['epoch']-=1
    return original(stage,b,a)
   o.recall_preparation_boundary=changed
   with self.assertRaises(AssertionError):self.run_component(o)
   self.assertEqual(len(o.report['requests']),2);self.assertEqual(o.confirmed_recalls,[])
   o.close();self.assertTrue(o.report['normal_close_verified'])
if __name__=='__main__':
 with patch.object(r,'sha',return_value='pin'),patch.object(live,'source_hashes',return_value={}):unittest.main(verbosity=2)
