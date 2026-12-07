"""T255 offline closure checks; no live helper main, credentials or runtime IO."""
import _paths
import asyncio
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_starter_reward_live_harness as fixtures

p = fixtures.p


def online(public=3, zones=2):
    return dict(mode='standalone', epoch=public, retry=0, phase='online',
                connected=True, ready=True, world={'player': {'name': '1707120701'}},
                transport={'zone_connections': zones}, character_selection=None)


def closed(connection=2, public=3, zones=2):
    return dict(mode='standalone', epoch=public+1, retry=0, phase='offline',
                connected=False, ready=False, world=None,
                transport={'zone_connections': 0, 'last_close': dict(
                    epoch=connection, complete=True, roles=['login','manager']+['zone']*zones)})


class Reply(io.BytesIO):
    status = 200
    def __init__(self, url, body):
        super().__init__(json.dumps(body).encode())
        self.url = url
    def geturl(self):
        return self.url


class Opener:
    token = 'synthetic-close-token'
    def __init__(self, state=None, end=None):
        self.state = state or online()
        self.end = end or closed()
        self.gets, self.posts = [], []
        self.after_config = None
        self.fail_post = False
    def open(self, request, timeout):
        if isinstance(request, str):
            assert request == p.ORIGIN+'/api/config'
            self.gets.append(request)
            if self.after_config is not None:self.state = self.after_config
            return Reply(request, {'token': self.token})
        assert request.get_header('X-bridge-token') == self.token
        self.posts.append(request)
        self.state = self.end
        if self.fail_post:raise OSError('synthetic uncertain POST')
        return Reply(request.full_url, {})


class CloseTests(unittest.TestCase):
    def cleanup(self, opener, budget=None, public=3, zones=2):
        budget = budget or p.reentry.Once()
        return p.cleanup_owned(opener, lambda: opener.state, 2, public, zones, budget, lambda path: None)

    def run_fixture(self, opener):
        run = object.__new__(p.Run)
        run.cycle=0;run.source_epoch=2;run.epoch=3;run.intent=dict(fixtures.INTENT)
        run.budget=p.Budget();run.budget.claim(0,p.REWARD)
        run.owned=True;run.stage='destination';run.opener=opener
        run.state=lambda:opener.state
        run.source={};run.head='synthetic';run.browser=run.playwright=None
        run.report=dict(status='running',errors=[],requests=[],assets={},closes=[],ended_offline=False)
        run.save=lambda:None
        run.record=lambda *args:None
        run.close_observation=None
        run.page=SimpleNamespace(wait_for_function=lambda *args:None)
        return run

    def execute(self, run):
        with patch.object(p,'unchanged'),patch.object(p,'hashes',return_value={}), \
             patch.object(p.selection,'commit',return_value='synthetic'),contextlib.redirect_stdout(io.StringIO()):
            return run.execute()

    def test_single_zone_same_and_changed_public_epoch_and_actual_double_zone(self):
        for public,zones in ((2,1),(3,1),(3,2),(2,0)):
            with self.subTest(public=public,zones=zones):
                result=p.validate_closed(closed(public=public,zones=zones),2,public,zones)
                self.assertEqual(result['roles'],['login','manager']+['zone']*zones)

    def test_epoch_type_retry_owner_and_complete_mismatches(self):
        cases=[]
        for key,value in [('epoch',3),('epoch',5),('epoch',True),('retry',1),('retry',False),
                          ('connected',True),('ready',True),('mode','relay'),('world',{})]:
            value_state=closed();value_state[key]=value;cases.append(value_state)
        for key,value in [('epoch',3),('epoch',1),('epoch',True),('complete',False),('complete',1)]:
            value_state=closed();value_state['transport']['last_close'][key]=value;cases.append(value_state)
        for state in cases:
            with self.subTest(state=state),self.assertRaises(Exception):p.validate_closed(state,2,3,2)

    def test_every_role_and_duplicate_multiplicity_is_exact(self):
        for roles in (['login','manager','zone'],['login','manager','zone','zone','zone'],
                      ['login','login','zone','zone'],['manager','login','zone','zone'],
                      ['login','manager','unknown','zone'],['login','manager'],[],None):
            state=closed();state['transport']['last_close']['roles']=roles
            with self.subTest(roles=roles),self.assertRaises(Exception):p.validate_closed(state,2,3,2)

    def test_bounded_identity_rejects_bool_and_invented_zone_counts(self):
        for args in ((True,3,2),(2,True,1),(2,3,True),(2,3,3),(2,3,-1),(2,4,2),(3,2,1),(2,2,2),(2,3,0)):
            with self.subTest(args=args),self.assertRaises(Exception):p.validate_closed(closed(),*args)

    def test_already_closed_zero_reads_zero_posts_even_if_budget_used(self):
        opener=Opener(state=closed());budget=p.reentry.Once();budget.claim('/api/logout')
        self.assertEqual(self.cleanup(opener,budget)['epoch'],2)
        self.assertEqual(opener.gets,[]);self.assertEqual(opener.posts,[])

    def test_incomplete_or_wrong_closed_proof_never_posts(self):
        for key,value in [('epoch',3),('complete',False),('roles',['login','manager','zone'])]:
            state=closed();state['transport']['last_close'][key]=value
            opener=Opener(state=state)
            with self.subTest(key=key),self.assertRaises(Exception):self.cleanup(opener)
            self.assertEqual(opener.gets,[]);self.assertEqual(opener.posts,[])

    def test_authenticated_logout_and_no_second_send_on_uncertain_delivery(self):
        opener=Opener();budget=p.reentry.Once()
        self.cleanup(opener,budget)
        self.assertEqual(len(opener.posts),1)
        self.assertEqual(opener.posts[0].full_url,p.ORIGIN+'/api/logout')
        opener=Opener();opener.fail_post=True;budget=p.reentry.Once()
        with self.assertRaises(OSError):self.cleanup(opener,budget)
        opener.state=online()
        with self.assertRaises(Exception):self.cleanup(opener,budget)
        self.assertEqual(len(opener.posts),1)

    def test_race_after_auth_closes_zero_posts_and_replacement_is_rejected(self):
        opener=Opener();opener.after_config=closed()
        self.cleanup(opener);self.assertEqual(opener.posts,[])
        for state in (online(public=4),dict(online(),retry=1),online(zones=1),
                      dict(online(),world={'player':{'name':'other'}})):
            opener=Opener();opener.after_config=state
            with self.subTest(state=state),self.assertRaises(Exception):self.cleanup(opener)
            self.assertEqual(opener.posts,[])

    def test_waiting_cancel_stays_bound_to_selection_identity(self):
        state=online(public=2,zones=0)
        state.update(phase='selecting',ready=False,world=None,
                     character_selection=dict(epoch=2,selection_id=7,status='waiting'))
        opener=Opener(state=state,end=closed(public=2,zones=0))
        self.cleanup(opener,public=2,zones=0)
        self.assertEqual(opener.posts[0].full_url,p.ORIGIN+'/api/characters/cancel')
        self.assertEqual(json.loads(opener.posts[0].data),dict(epoch=2,selection_id=7))
        opener=Opener(state=state);opener.after_config=copy.deepcopy(state)
        opener.after_config['character_selection']['selection_id']=8
        with self.assertRaises(Exception):self.cleanup(opener,public=2,zones=0)
        self.assertEqual(opener.posts,[])

    def test_normal_cross_zone_close_uses_captured_connection_epoch_and_count(self):
        opener=Opener();run=self.run_fixture(opener)
        run.click=lambda *args:setattr(opener,'state',opener.end)
        run.close_normal()
        self.assertEqual(run.report['closes'],[closed()['transport']['last_close']])
        self.assertFalse(run.owned);self.assertEqual(run.offline_epoch,4)
        self.assertEqual(run.report['close_observation'],dict(connection_epoch=2,last_public_epoch=3,zone_connections=2))

    def test_execute_already_closed_after_normal_close_ui_failure_zero_posts(self):
        opener=Opener();run=self.run_fixture(opener)
        run.observe_close(opener.state);opener.state=closed()
        run.budget.claim(0,'/api/logout')
        run.normal=lambda:(_ for _ in ()).throw(RuntimeError('synthetic after logout'))
        self.assertEqual(self.execute(run),1)
        self.assertTrue(run.report['ended_offline']);self.assertNotIn('cleanup_error',run.report)
        self.assertEqual(opener.posts,[]);self.assertEqual(opener.gets,[])

    def test_execute_owned_online_cleanup_authenticates_and_preserves_failure(self):
        opener=Opener();run=self.run_fixture(opener)
        run.normal=lambda:(_ for _ in ()).throw(RuntimeError('synthetic destination failure'))
        self.assertEqual(self.execute(run),1)
        self.assertEqual(run.report['status'],'failed');self.assertTrue(run.report['ended_offline'])
        self.assertEqual(len(opener.posts),1);self.assertNotIn(opener.token,json.dumps(run.report))

    def test_ownership_epoch_cannot_roll_back_after_observed_handoff(self):
        run=self.run_fixture(Opener())
        with self.assertRaises(Exception):run.owned_state(online(public=2,zones=1))


class RuntimeCloseTests(unittest.IsolatedAsyncioTestCase):
    async def test_actual_standalone_finally_keeps_attempt_epoch_and_both_zones(self):
        import standalone, bridge
        entered=asyncio.Event()
        class Client:
            def __init__(self,*args):
                self.connections=[SimpleNamespace(role=r) for r in ['login','manager','zone','zone']]
                self.zone_connections=2;self._close_wait_incomplete=False
            async def connect(self):
                gateway.begin_transition(123)
                entered.set()
                await asyncio.Future()
            async def close(self):pass
        with tempfile.TemporaryDirectory() as folder:
            runtime=Path(folder).resolve()/'runtime';runtime.mkdir()
            with patch.object(standalone,'RUNTIME',runtime),patch.object(bridge,'RUNTIME',runtime), \
                 patch.object(standalone,'GameClient',Client):
                gateway=standalone.StandaloneBridge()
                gateway.epoch=1
                await gateway.login()
                await asyncio.wait_for(entered.wait(),1)
                self.assertEqual(gateway.epoch,3)
                self.assertEqual(gateway.state()['transport']['zone_connections'],2)
                await gateway.logout()
                self.assertEqual(p.validate_closed(gateway.state(),2,3,2)['roles'],
                                 ['login','manager','zone','zone'])
                self.assertTrue((runtime/'starter-reward-characters/registry.json').is_file())
                self.assertFalse((runtime/'starter-reward-journal.json').exists())


if __name__=='__main__':unittest.main()
