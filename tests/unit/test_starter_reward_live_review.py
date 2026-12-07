"""T249 offline review. No main, browser, network, Git, or runtime journal reads."""
import _paths
import contextlib
import copy
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_starter_reward_live_harness as fixtures

p = fixtures.p


class RewardLiveReviewTests(unittest.TestCase):
    def test_guard_binds_browser_uuid_and_consumes_reward_before_forwarding(self):
        run = object.__new__(p.Run)
        run.cycle = 0
        run.source_epoch = run.epoch = 11
        body = dict(fixtures.INTENT, request_id='browser-generated-uuid')
        run.intent = {k: v for k, v in body.items() if k != 'request_id'}
        run.budget = p.Budget()
        run.owned = True
        run.stage = 'submit'
        run.static = {'/'}
        run.identity = fixtures.IDENTITY
        run.npc = fixtures.NPC
        run.request_id = 'menu-request'
        run.items = []
        run.source, run.head = {}, 'synthetic'
        run.report = dict(errors=[], requests=[])
        run.save = lambda: None
        run.state = lambda: dict(mode='standalone', epoch=11, retry=0,
            world={'player': {'name': '1707120701'}}, starter_reward=dict(
                available=True, storage_fault=False, operations=[],
                candidate={k: v for k, v in body.items() if k != 'request_id'}))
        observed = []
        def forwarded():
            self.assertIn((0, p.REWARD), run.budget.used)
            observed.append('forwarded')
        route = SimpleNamespace(request=SimpleNamespace(method='POST',
            url=p.ORIGIN+p.REWARD, post_data_json=body),
            continue_=forwarded, abort=lambda: observed.append('aborted'))
        with patch.object(p, 'unchanged'), patch.object(p.menu, 'validate_menu'):
            run.guard(route)
            self.assertEqual(run.intent, body)
            run.guard(route)
        self.assertEqual(observed, ['forwarded', 'aborted'])
        self.assertEqual(len(run.report['requests']), 1)

    def test_journal_reconciliation_rejects_api_intent_not_in_saved_operation(self):
        owner = fixtures.RewardHarnessTests()
        self.addCleanup(owner.doCleanups)
        data, receipt, public = owner.make_evidence()
        changed = copy.deepcopy(receipt)
        changed['intent']['npc_key'] = '5:8'
        with self.assertRaises(Exception):
            p.journal_evidence(data, 'once', changed, public)

    def test_failure_cleanup_authenticates_before_its_only_close(self):
        run = object.__new__(p.Run)
        run.cycle = 0
        run.source_epoch = run.epoch = 11
        run.intent = None
        run.budget = p.Budget()
        run.owned = True
        run.stage = 'select'
        run.source = {}
        run.head = 'synthetic'
        run.browser = run.playwright = None
        run.report = dict(status='running', errors=[], requests=[], assets={},
                          closes=[], ended_offline=False)
        run.save = lambda: None
        run.normal = lambda: (_ for _ in ()).throw(RuntimeError('synthetic failure'))
        online = dict(mode='standalone', epoch=11, retry=0, phase='online', connected=True, ready=True,
                      transport={'zone_connections':1}, world={'player': {'name': '1707120701'}})
        closed = dict(mode='standalone', epoch=12, retry=0, phase='offline',
                      connected=False, ready=False,
                      transport={'last_close': {'epoch': 11, 'complete': True,
                                               'roles': ['login', 'manager', 'zone']}})
        calls = []
        token = 'synthetic-token-not-a-real-secret'

        class Reply(io.BytesIO):
            status = 200
            def __init__(self, url, body):
                super().__init__(json.dumps(body).encode())
                self.url = url
            def geturl(self):
                return self.url

        class Opener:
            finished = False
            def open(self, request, timeout):
                if isinstance(request, str):
                    self_url = request
                    if self_url == p.ORIGIN + '/api/config':
                        return Reply(self_url, {'token': token})
                    raise AssertionError('Unexpected read: ' + self_url)
                calls.append(request)
                if request.get_header('X-bridge-token') != token:
                    raise PermissionError('Synthetic server rejects unauthenticated POST')
                self.finished = True
                return Reply(request.full_url, {})

        opener = Opener()
        run.opener = opener
        run.state = lambda: closed if opener.finished else online
        with patch.object(p, 'unchanged'), patch.object(p, 'hashes', return_value={}), \
             patch.object(p.selection, 'commit', return_value='synthetic'), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run.execute(), 1)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].get_header('X-bridge-token'), token)
        self.assertTrue(run.report['ended_offline'])
        self.assertNotIn(token, json.dumps(run.report))


if __name__ == '__main__':
    unittest.main()
