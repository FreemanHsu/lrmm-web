"""Actual Standalone/Connection dispatch with synthetic quest replies; no network."""
import _paths
from copy import deepcopy
import unittest

import test_pet_summon_session as fixture
from test_quest_action_session import dialog, update
from quest_action import _ACCEPT_TEXT, _SUBMIT_TEXT, _REFUSAL_TEXTS


class QuestActionDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.b.world['map'] = '057'
        self.b.world['entities']['5:3'] = dict(key='5:3', id=3, kind=5,
            resource=210, cell=list(self.b.latest[0]['cell']))
        await self.receive(b'\x43\0\0')
        self.reads = 0
        self.aborted = False

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self, body):
        await self.b.on_packet(body, 110 + self.b.skill_rx_seq)

    async def menu(self, choice, options):
        self.reads += 1
        obj = dict(epoch=self.b.epoch, request_id=f'read-{self.reads}',
            npc_key='5:3', expected_resource=210)
        if choice != 1:
            obj.update(revision=self.b.dialog_session.revision, choice=choice)
        await self.b.api_post('/api/npc/open' if choice == 1 else '/api/npc/select', obj)
        await self.receive(dialog('synthetic menu', options))

    async def prepare(self, submit=False):
        if submit:
            await self.receive(update(1))
            await self.menu(1, [12])
        else:
            for choice in range(1, 6):
                await self.menu(choice, [choice+1])
        candidate = self.b.state()['quest_action']['candidate']
        self.assertIsNotNone(candidate)
        return dict(candidate, request_id='quest-write')

    async def test_actual_read_chain_and_http_write_both_evidence_orders(self):
        obj = await self.prepare()
        before = deepcopy(self.b.world['inventory'])
        self.frames.clear()
        self.assertEqual((await self.b.api_post('/api/quests/action', obj))['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        await self.receive(update(1))
        self.assertEqual(self.b.world['quests'], {'1': 1})
        self.assertEqual(self.b.state()['quest_action']['operation']['status'], 'pending')
        await self.receive(dialog(_ACCEPT_TEXT))
        receipt = self.b.state()['quest_action']['operation']
        self.assertEqual(receipt['status'], 'confirmed')
        self.assertTrue(receipt['write_started'])
        self.assertEqual(self.b.world['inventory'], before)
        self.assertEqual((await self.b.api_post('/api/quests/action', obj)), receipt)
        self.assertEqual(len(self.frames), 1)
        self.assertTrue(any(e['type'] == 'quest_action' and e['state']['operation']
            and e['state']['operation']['status'] == 'confirmed' for e in self.b.events))
        await self.menu(1, [12])
        obj = dict(self.b.state()['quest_action']['candidate'], request_id='submit-write')
        await self.b.api_post('/api/quests/action', obj)
        await self.receive(dialog(_SUBMIT_TEXT))
        self.assertEqual(self.b.state()['quest_action']['operation']['status'], 'pending')
        await self.receive(update(2))
        self.assertEqual(self.b.world['quests'], {'1': 2})
        self.assertEqual(self.b.state()['quest_action']['operation']['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_rejected_then_late42_preserves_authority_and_recovers(self):
        obj = await self.prepare(submit=True)
        await self.b.api_post('/api/quests/action', obj)
        await self.receive(dialog(sorted(_REFUSAL_TEXTS)[0]))
        receipt = deepcopy(self.b.state()['quest_action']['operation'])
        self.assertEqual(receipt['status'], 'rejected')
        self.assertFalse(self.aborted)
        await self.receive(update(2))
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['quests'], {'1': 2})
        self.assertEqual(self.b.quest_action_requests[obj['request_id']]['result'], receipt)

    async def test_plain_npc_channel_cannot_send_write_and_pending_blocks_movement(self):
        obj = await self.prepare()
        for choice in (6, 12):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(epoch=self.b.epoch,
                    request_id=f'wrong-{choice}', npc_key='5:3', expected_resource=210,
                    revision=self.b.dialog_session.revision, choice=choice))
        await self.b.api_post('/api/quests/action', obj)
        self.frames.clear()
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/move', {'epoch': self.b.epoch, 'actors': [dict(slot=0,
                generation=self.b.latest[0]['generation'], target=self.b.latest[0]['target'])]})
        self.assertEqual(self.frames, [])


if __name__ == '__main__':
    unittest.main()
