import sys,copy,importlib.util,unittest,uuid
from types import SimpleNamespace
from unittest.mock import patch
sys.dont_write_bytecode=True
sys.path.insert(0,'/Users/jun/.codex/worktrees/t1060/lrmm-web/tests/unit')
from test_tree_handoff_flow import gate_pair
import live_owned_session as live
spec=importlib.util.spec_from_file_location('root_cleanup_review','/Users/jun/Repos/lrmm-web/var/t1060_root_runner.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class MemoryBase(live.OwnedSession):
    def state(self):return copy.deepcopy(self.current)
    def save(self):pass
    def wait(self,predicate,timeout=40):
        assert predicate(self.current)
        return copy.deepcopy(self.current)
    def write(self,path,body,action,*,fresh=False):
        self.armed=(path,copy.deepcopy(body),fresh)
        route=MemoryRoute(self,path,body)
        self.guard(route)
        assert route.continued and not route.aborted
        return {}

class MemoryRoute:
    def __init__(self,owner,path,body):
        self.owner=owner;self.continued=self.aborted=False
        self.request=SimpleNamespace(method='POST',url=live.ORIGIN+path,post_data_json=copy.deepcopy(body))
    def continue_(self):
        self.continued=True;self.owner.dispatched.append(self.request.url)
        if self.request.url.endswith('/api/logout'):
            c=self.owner.closing
            self.owner.current=dict(epoch=c['public']+1,retry=c['retry'],phase='offline',connected=False,
                world=None,latest=[],ready=False,pending=None,
                transport=dict(zone_connections=0,handoffs=[],last_close=dict(epoch=c['attempt'],complete=True,roles=c['roles'])))
    def abort(self):self.aborted=True

class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.patches=[patch.object(r,'sha',return_value='pin'),patch.object(live,'source_hashes',return_value={}),
                      patch.object(live,'npc',return_value=dict(key='5:3',id=3,resource=283))]
        for p in self.patches:p.start()
        Owned=r.make_session(MemoryBase,None,None,None,SimpleNamespace(lease='not-read',lease_sha256='pin'),{},
              dict(script_sha256='pin',expires_at_utc='2099-01-01T00:00:00+00:00'))
        self.o=o=Owned.__new__(Owned)
        a,b=gate_pair(6)
        for s in (a,b):
            s.update(mode='standalone',connected=True,ready=True,phase='online')
            s['world']['player'].update(name=r.CHARACTER,type=0,entity_id=9,level=20)
        a['world']['map']='057';b['world']['map']='111'
        a['npc_session']=dict(dialog=dict(resource=283,npc=3,revision=1,options=[dict(id=2)]))
        self.a,self.b=a,b
        o.context=dict(epoch=a['epoch'],attempt=1,retry=0,map='057',entity_id=9,entry_generation=a['entry_generation'],transport=copy.deepcopy(a['transport']))
        o.current=copy.deepcopy(a);o.owned=True;o.report={'requests':[],'errors':[]};o.armed=None;o.recovery=None
        o.last_move_before=None;o.last_move=None;o.last_npc=None;o.last_npc_before=None;o.resync_stages=set()
        o.source={};o.extra_sources=();o.dispatched=[]
        self.body=dict(epoch=a['epoch'],npc_key='5:3',expected_resource=283,choice=2,revision=1,request_id=str(uuid.uuid4()))
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
    def dispatch283(self,armed=True):
        self.o.armed=('/api/npc/select',{k:v for k,v in self.body.items() if k!='request_id'},True) if armed else None
        route=MemoryRoute(self.o,'/api/npc/select',self.body);self.o.guard(route);return route
    def test_normal_283_cleanup_full_logout(self):
        route=self.dispatch283();self.assertTrue(route.continued)
        self.o.current=copy.deepcopy(self.b);self.o.close()
        self.assertEqual([q['path'] for q in self.o.report['requests']],['/api/npc/select','/api/logout'])
        self.assertFalse(self.o.owned);self.assertTrue(self.o.report['normal_close_verified']);self.assertTrue(self.o.report['ended_offline'])
        self.assertEqual(self.o.report['terminal_state']['transport']['last_close'],dict(epoch=1,complete=True,roles=['login','manager','zone']))
    def test_wrong_resource_rejected_before_logout(self):
        self.dispatch283();self.o.last_npc['expected_resource']=300;self.reject()
    def test_stale_dispatch_epoch_rejected_before_logout(self):
        self.dispatch283();self.o.last_npc['epoch']-=1;self.reject()
    def test_stale_preimage_epoch_rejected_before_logout(self):
        self.dispatch283();self.o.last_npc_before['epoch']-=1;self.reject()
    def test_wrong_destination_rejected_before_logout(self):
        self.dispatch283();self.b['world']['map']='113';self.reject()
    def test_undispatched_parent_rejection_rolls_back_markers(self):
        route=self.dispatch283(armed=False)
        self.assertTrue(route.aborted);self.assertFalse(route.continued)
        self.assertIsNone(self.o.last_npc);self.assertIsNone(self.o.last_npc_before)
        self.assertEqual(self.o.dispatched,[]);self.reject()
    def reject(self):
        self.o.current=copy.deepcopy(self.b)
        with self.assertRaises(AssertionError):self.o.close()
        self.assertFalse(any(q['path']=='/api/logout' for q in self.o.report['requests']))
        self.assertTrue(self.o.owned)

if __name__=='__main__':unittest.main(verbosity=2)
