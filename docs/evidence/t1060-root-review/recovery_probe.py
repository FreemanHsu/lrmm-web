import sys,copy,importlib.util,json,base64,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
sys.dont_write_bytecode=True
TREE=Path('/Users/jun/.codex/worktrees/t1060/lrmm-web')
sys.path[:0]=[str(TREE/'tests/browser'),str(TREE/'gateway')]
import npc300_guidance_flow as d
import live_owned_session as live
import test_quest2_return_submit_live as recovery
spec=importlib.util.spec_from_file_location('root_recovery_review','/Users/jun/Repos/lrmm-web/var/t1060_root_runner.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
TMP=Path('/private/tmp/t1060-review')

class MemoryBase(live.OwnedSession):
    def state(self):return copy.deepcopy(self.current)
    def save(self):pass
    def wait(self,predicate,timeout=40):
        s=self.state() # Actual RootOwned.state -> metadata -> auth_progress.
        assert predicate(s)
        if self.stale_after:s['world']['player']['entity_id']+=1
        return s
    def write(self,path,body,action,*,fresh=False):
        self.armed=(path,copy.deepcopy(body),fresh)
        owner=self
        class Route:
            request=SimpleNamespace(method='POST',url=live.ORIGIN+path,post_data_json=copy.deepcopy(body))
            continued=False;aborted=False
            def continue_(route):
                route.continued=True;owner.current=copy.deepcopy(owner.next_state)
                with owner.journal.open('a') as out:
                    out.write(json.dumps(dict(id=101,type='login_status',epoch=5,bridge_ms=1100,
                        stage='manager_auth',shape='valid',result=1))+'\n')
            def abort(route):route.aborted=True
        route=Route();self.guard(route)
        assert route.continued and not route.aborted
        return {}

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.patches=[patch.object(r,'sha',return_value='pin'),patch.object(live,'source_hashes',return_value={}),patch.object(d,'complete',return_value=True)]
        for p in self.patches:p.start()
        Owned=r.make_session(MemoryBase,None,None,recovery,SimpleNamespace(lease='never-read',lease_sha256='pin'),{},
            dict(script_sha256='pin',expires_at_utc='2099-01-01T00:00:00+00:00'))
        o=self.o=Owned.__new__(Owned);o.page=Mock();o.page.evaluate.return_value=dict(status='ok',path=[dict(x=10,y=10)])
        o.report=dict(requests=[dict(path='/api/quests/npc300-guidance',body=dict(action='check_passage'))],errors=[],steps=[])
        o.armed=None;o.owned=True;o.source={};o.extra_sources=();o.resync_stages=set();o.recovery=None;o.stale_after=False
        o.last_move=o.last_move_before=o.last_npc=o.last_npc_before=None
        o.journal=TMP/'synthetic-recovery-events.ndjson';o.journal.write_bytes(b'')
        raw=TMP/'synthetic-recovery-rx.ndjson';raw.write_bytes(b'')
        op=dict(epoch=4,status='reply_observed',request_id='one',result='no_pass')
        a=dict(mode='standalone',epoch=4,retry=0,entry_generation=8,phase='online',ready=True,connected=True,
            last_event_id=100,bridge_ms=1000,latest=[dict(cell=[10,10],target=[10,10])],
            world=dict(map='113',player=dict(name=r.CHARACTER,type=0,entity_id=9,cell=[10,10]),
                map_collision=dict(flags_b64=base64.b64encode(bytes(65536)).decode(),metadata_b64=base64.b64encode(bytes(131072)).decode())),
            transport=dict(zone_connections=3,handoffs=[],last_close=None,zone_port=20167,manager_login_result=1),
            npc300_guidance=dict(operation=op),packet_counts={})
        b=copy.deepcopy(a);b.update(epoch=5,retry=1,entry_generation=10,last_event_id=101,bridge_ms=1200,
            packet_counts={'zone:send:100':1,'zone:send:105':1})
        b['transport'].update(zone_connections=1,last_close=dict(epoch=1,complete=True,roles=['login','manager']+['zone']*3))
        b['npc300_guidance']['operation']['prior_session']=True
        o.current=a;o.next_state=b
        o.context=dict(epoch=4,attempt=1,retry=0,map='113',entity_id=9,entry_generation=8,transport=copy.deepcopy(a['transport']))
        self.f=f=d.Npc300GuidanceFlow(o.page,o,o.report,raw_path=raw,entry_offset=0)
        f.check=lambda s:s;f.raw_proof=Mock();f.module_ready=Mock();f.receipts=[copy.deepcopy(op)]
        o.panel=Mock();o.shot=Mock()
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
    def test_valid_public4_attempt1_recovery_passes_real_auth_boundary(self):
        after=self.f.recover('post_resync')
        self.assertEqual(after['transport']['last_close']['epoch'],1)
        self.assertEqual(self.o.context['epoch'],5);self.assertEqual(self.o.context['attempt'],5)
        self.assertIsNone(self.o.recovery)
        proof=self.o.report['root_boundaries'][-1]['proof']
        self.assertTrue(proof['accepted']);self.assertEqual(proof['predecessor_close']['epoch'],1)
        self.assertEqual([q['path'] for q in self.o.report['requests']].count('/api/resync'),1)
        self.f.raw_proof.assert_called_once()
    def test_wrong_attempt_close_rejected_by_actual_auth_progress(self):
        self.o.next_state['transport']['last_close']['epoch']=4
        with self.assertRaisesRegex(AssertionError,'Missing actual original owned connection close'):self.f.recover('post_resync')
        self.assertEqual(self.o.context['epoch'],4);self.f.raw_proof.assert_not_called()
    def test_supplied_new_after_cannot_replace_accepted_latest_state(self):
        self.o.stale_after=True
        with self.assertRaisesRegex(AssertionError,'independently observed auth/close proof'):self.f.recover('post_resync')
        self.assertTrue(self.o.recovery['latest_proof']['accepted'])
        self.assertEqual(self.o.context['epoch'],4);self.f.raw_proof.assert_not_called()
    def test_missing_trusted_hook_rejected_before_resync(self):
        self.o.npc300_boundary=None
        with self.assertRaisesRegex(AssertionError,'trusted attempt'):self.f.recover('post_resync')
        self.assertFalse(any(q['path']=='/api/resync' for q in self.o.report['requests']))

if __name__=='__main__':unittest.main(verbosity=2)
