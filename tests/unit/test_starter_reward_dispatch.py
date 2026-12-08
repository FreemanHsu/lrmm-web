"""T243 actual API/dispatcher, synthetic packets and isolated durable store only."""
import _paths
import copy
import struct
import unittest

from npc import npc_request
import test_starter_reward_journal_review as fixtures
from test_starter_reward_journal_review import entry
import test_starter_reward_snapshot as vectors


class StarterRewardDispatchTests(unittest.IsolatedAsyncioTestCase):
    character_scoped = True
    asyncSetUp = fixtures.DispatcherJournalReview.asyncSetUp
    asyncTearDown = fixtures.DispatcherJournalReview.asyncTearDown
    receive = fixtures.DispatcherJournalReview.receive
    destination = fixtures.DispatcherJournalReview.destination

    async def open_reward(self):
        await self.receive([entry(), b'\x68\0\0', b'\x4a\0', b'\x46\0\0',
                            b'\x43\0\0', b'\x44\x0a' + bytes(20), b'\xce'])
        self.b.world['player'].update(hp=16, max_hp=16)
        self.b.world['entities']['5:0'] = dict(kind=5, id=0, resource=383, cell=[134, 151])
        await self.b.api_post('/api/npc/open', dict(epoch=self.b.epoch,
            request_id='menu', npc_key='5:0', expected_resource=383))
        await self.receive([b'\xa7\0\0\x02\x01\0hello\0\x02\0reward\0'])
        candidate = self.b.state()['starter_reward']['candidate']
        self.assertIsNotNone(candidate)
        return dict(candidate, request_id='dispatch_reward')

    async def start_reward(self):
        intent = await self.open_reward()
        receipt = await self.b.api_post('/api/npc/starter-reward', intent)
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(self.sent, [b'\x69', npc_request(0, 1), npc_request(0, 2)])
        return intent

    async def test_unique_route_and_repeat_intent_do_not_use_general_dialog(self):
        intent = await self.open_reward()
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/select', dict(epoch=self.b.epoch,
                request_id='ordinary', npc_key='5:0', expected_resource=383,
                revision=intent['revision'], choice=2))
        receipt = await self.b.api_post('/api/npc/starter-reward', intent)
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertIsNone(self.b.dialog_session.dialog)
        self.assertIsNone(self.b.state()['dialog'])
        self.assertIsNone(next(e for e in reversed(self.b.events) if e['type'] == 'npc_session')['state']['dialog'])
        journal_path = self.journal_path
        before = journal_path.read_bytes()
        again = await self.b.api_post('/api/npc/starter-reward', intent)
        self.assertEqual(receipt, again)
        self.assertEqual(journal_path.read_bytes(), before)
        self.assertEqual(self.sent, [b'\x69', npc_request(0, 1), npc_request(0, 2)])
        for gate in (self.b.check_shop_idle, self.b._pet_summon_other_idle,
                     self.b._pet_revive_other_idle):
            with self.assertRaises(ValueError):
                gate()
        self.assertIsNone(self.b.state()['starter_reward']['candidate'])

    async def test_source_reducers_record_actual_bytes_before_handoff(self):
        await self.start_reward()
        pet = vectors.pet_packet(0, 208, 0)
        await self.receive([b'\x85\0\x01' + struct.pack('<HHBBIBB', 8593, 99, 0, 0, 0, 0, 0),
                            pet, b'\x42\xa1\0\x02', b'\x57\x01\0'])
        receipt = self.b.starter_reward_journal.get('dispatch_reward')
        self.assertEqual(receipt['source']['observation_count'], 4)
        self.assertEqual(self.b.world['inventory']['pocket']['0']['count'], 99)
        self.assertEqual(self.b.world['quests'], {'161': 2})
        await self.receive([b'\xb0'])
        receipt = self.b.starter_reward_journal.get('dispatch_reward')
        self.assertEqual(receipt['source']['reason'], 'entry_changed')
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertIsNone(self.b.world)
        self.assertEqual(self.b.phase, 'transitioning')

    async def test_destination_waits_for_actual_43_and_reentry_is_independent(self):
        intent = await self.start_reward()
        await self.receive([b'\xb0'])
        await self.destination(quest=False)
        self.assertTrue(self.b.ready)
        self.assertIsNone(self.b.starter_reward_journal.get('dispatch_reward')['postcondition']['destination_entry'])
        await self.receive([b'\x43\0\0'])
        receipt = self.b.starter_reward_journal.get('dispatch_reward')
        self.assertEqual(receipt['postcondition']['destination_entry']['state'], 'visible_targets_match')
        self.assertFalse(receipt['blocks_actions'])
        self.assertTrue(receipt['prevents_profile_repeat'])
        self.assertEqual(receipt['persistence'], {'state': 'unverified'})
        self.b.check_shop_idle()
        # Explicit new client, then real dispatcher entry. No login/network occurs.
        self.b.set_phase('reconnecting')
        self.b.client = copy.copy(self.b.client)
        self.b.client.zone = object()
        await self.destination()
        receipt = self.b.starter_reward_journal.get('dispatch_reward')
        self.assertEqual(receipt['postcondition']['reentry']['state'], 'visible_targets_match')
        self.assertEqual(receipt['postcondition']['reentry']['revive'], 'unknown')
        self.assertEqual(await self.b.api_post('/api/npc/starter-reward', intent), receipt)
        self.assertEqual(self.sent.count(npc_request(0, 2)), 1)
        self.assertTrue(any(e['type'] == 'starter_reward' and e['state']['operations']
                            for e in self.b.events))

    async def test_phase_loss_seals_source_without_discarding_receipt(self):
        intent = await self.start_reward()
        self.b.set_phase('reconnecting')
        receipt = self.b.state()['starter_reward']['operations'][0]
        self.assertEqual(receipt['source']['reason'], 'disconnected')
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(await self.b.api_post('/api/npc/starter-reward', intent), receipt)
        self.assertEqual(self.sent.count(npc_request(0, 2)), 1)
        self.assertIsNone(self.b._starter_snapshot_context)
