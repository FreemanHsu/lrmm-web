"""Handoff through production MRO, dispatcher and Connection write lock; no network."""
import _paths
import unittest
import uuid
from unittest.mock import patch
import test_pet_summon_session as fixture
from bridge import Bridge
from quest_handoff import HANDOFF_TEXT
from test_quest_action_session import dialog
from pet_summon_session import SAFE_INTEGER


class HandoffStandaloneTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.b.task = Bridge.task.__get__(self.b)
        self.b.advance_quest_handoff_epoch()
        self.b.world['map'] = '017'
        self.b.world['entities']['5:3'] = dict(key='5:3', kind=5, id=3, resource=251,
                                              cell=list(self.b.latest[0]['cell']))
        await self.b.on_packet(bytes.fromhex('430100020002'), 200)
        self.assertTrue(self.b.quest_handoff_view()['available'])

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    def request(self):
        return self.b.quest_handoff_view()['candidates'][0] | dict(request_id=str(uuid.uuid4()))

    async def test_real_dispatch_route_and_bidirectional_gates(self):
        request = self.request()
        result = await self.b.api_post('/api/quests/tree-handoff', request)
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        for method in ('check_skill_idle', 'check_shop_idle', 'check_storage_shared_idle',
                       '_pet_summon_other_idle', '_pet_revive_other_idle',
                       '_pet_synthesis_other_idle', '_starter_reward_other_idle'):
            with self.subTest(method=method), self.assertRaises(ValueError):
                getattr(self.b, method)()
        await self.b.on_packet(dialog(HANDOFF_TEXT), 201)
        view = self.b.quest_handoff_view()
        self.assertEqual(view['operations'][0]['status'], 'reply_observed')
        self.assertIsNone(self.b.dialog_session.dialog)
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertFalse(view['blocks_actions'])
        self.assertEqual(await self.b.api_post('/api/quests/tree-handoff', request), view['operations'][0])
        self.assertEqual(len(self.frames), 1)

    async def test_synthesis_catalog_change_inside_real_write_lock_prevents_a6(self):
        original = self.b.client.send_guarded
        async def send(body, guard):
            self.b.pet_synthesis_flow.uncertain = True
            return await original(body, guard)
        self.b.client.send_guarded = send
        result = await self.b.api_post('/api/quests/tree-handoff', self.request())
        self.assertEqual((result['status'], result['delivery']), ('unconfirmed', 'not_sent'))
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_revision_exhaustion_stays_closed_through_repeated_reads(self):
        old = self.request()
        self.b._handoff_revision = SAFE_INTEGER
        self.b.world['player']['gold'] += 1
        for _ in range(3):
            view = self.b.quest_handoff_view()
            self.assertFalse(view['available'])
            self.assertEqual(view['candidates'], [])
            self.assertEqual(view['revision'], SAFE_INTEGER)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/quests/tree-handoff', old)
        self.assertEqual(self.frames, [])

    async def test_reservation_failure_and_terminal_fault_remain_known_zero_write(self):
        request = self.request()
        self.b.dialog_session.requests[request['request_id']] = dict(request_id=request['request_id'],
            npc=4, resource=251, choice=1, requested_revision=None, status='closed')
        with patch.object(self.b._handoff_journal, 'finish', side_effect=OSError('synthetic fault')):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/quests/tree-handoff', request)
        view = self.b.quest_handoff_view()
        self.assertTrue(view['storage_fault'])
        self.assertFalse(view['available'])
        self.assertFalse(view['blocks_actions'])
        result = view['operations'][0]
        self.assertEqual((result['status'], result['delivery']), ('unconfirmed', 'not_sent'))
        self.assertTrue(result['storage_fault'])
        self.assertFalse(result['may_have_sent'])
        self.assertEqual(self.frames, [])
        self.assertEqual(await self.b.api_post('/api/quests/tree-handoff', request), result)


if __name__ == '__main__':
    unittest.main()
