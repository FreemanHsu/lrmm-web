"""Offline first-stage guild quest. Real dispatcher, synthetic menu and reward bytes."""
import _paths
import asyncio
from copy import deepcopy
import itertools
import json
import struct
import unittest
from unittest.mock import patch

from gameplay import inventory_delta
from quest_guild import GuildQuestIntent, MENUS, SUBMIT_MENU, AWARD_TEXT
from test_quest_action_session import dialog, update
import test_quest_action_dispatch as fixture


def option(triple):
    text, choice, label = triple
    return (b'\xa7\x03\x00\x02\x00\x00' + text.encode('gb18030') + b'\0'
            + struct.pack('<H', choice) + label.encode('gb18030') + b'\0')


def item(slot=0, resource=4417):
    return struct.pack('<BBBHHBBIBB', 0x85, slot, 1, resource, 1, 0, 0, 0, 0, 0)


def xp(value=166214):
    return struct.pack('<BBQ', 0xb6, 3, value)


def awards(name='冒险家'):
    return item(), xp(), update(2, 138), dialog(AWARD_TEXT.format(name=name))


def baseline():
    return dict(hero=dict(level=24, name='冒险家', experience='165614', next_experience='193506'),
                quests={'1': 2, '2': 2, '138': 1}, gold=100, inventory=dict(pocket={}, equipment={}))


class GuildEvidenceTests(unittest.TestCase):
    def intent(self, expected=None):
        return GuildQuestIntent('submit', 'submit', expected or baseline(), npc=3, sequence=50)

    def test_every_receipt_and_projection_is_required(self):
        for packets in itertools.permutations(awards()):
            model, bag, experience = self.intent(), baseline()['inventory'], '165614'
            for seq, packet in enumerate(packets, 51):
                if packet[0] == 0x85:
                    bag['pocket']['0'] = inventory_delta(packet)[1]
                if packet[0] == 0xb6:
                    experience = '166214'
                self.assertIsNone(model.observe(packet, sequence=50, inventory=bag, experience=experience))
                result = model.observe(packet, sequence=seq, inventory=bag, experience=experience)
                self.assertEqual(result, 'confirmed' if seq == 54 else None)
            self.assertEqual(model.finish(), 'confirmed')

    def test_reward_mismatch_or_unprojected_delta_and_recovery(self):
        for packet in (item(), item(1), item(resource=4418), xp(), xp(166215), update(1, 138),
                       dialog(AWARD_TEXT.format(name='别人')), dialog('恭喜你'), b'\x43\0\0', b'\x68\0\0'):
            model = self.intent()
            result = model.observe(packet, sequence=51, inventory=baseline()['inventory'], experience='165614')
            self.assertEqual(result, 'unconfirmed' if packet[0] in (0x43, 0x68) else 'conflict')
            self.assertEqual(model.observe(update(2, 138), sequence=52,
                                           inventory=baseline()['inventory'], experience='165614'), result)

    def test_no_full_bag_existing_certificate_level_up_or_later_stage(self):
        for change in [lambda b: b['hero'].update(level=9), lambda b: b['hero'].update(next_experience='166214'),
                       lambda b: b['hero'].update(experience='0165614'), lambda b: b['quests'].update({'139': 1}),
                       lambda b: b['inventory']['pocket'].update({'0': inventory_delta(item())[1]}),
                       lambda b: b['inventory']['pocket'].update({str(i): inventory_delta(item(i, 50))[1] for i in range(80)})]:
            b = baseline()
            change(b)
            with self.assertRaises(ValueError):
                self.intent(b)


class GuildDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.QuestActionDispatchTests.asyncSetUp(self)
        self.b.world['entities']['5:3']['resource'] = 250
        self.player_name = self.b.world['player']['name']
        self.b.world['player'].update(baseline()['hero'], name=self.player_name)
        await self.receive(b'\x68\0\0')
        await self.receive(b'\x43\x02\x00\x01\x00\x02\x02\x00\x02')

    asyncTearDown = fixture.QuestActionDispatchTests.asyncTearDown
    receive = fixture.QuestActionDispatchTests.receive

    async def read(self, choice, triple):
        self.reads += 1
        obj = dict(epoch=self.b.epoch, request_id=f'menu-{self.reads}', npc_key='5:3', expected_resource=250)
        if choice != 1:
            obj.update(revision=self.b.dialog_session.revision, choice=choice)
        await self.b.api_post('/api/npc/open' if choice == 1 else '/api/npc/select', obj)
        await self.receive(option(triple))

    async def prepare(self, accept=False):
        if accept:
            for choice, triple in MENUS.items():
                await self.read(choice, triple)
        else:
            if '138' not in self.b.world['quests']:
                await self.receive(update(1, 138))
            await self.read(1, SUBMIT_MENU)
        candidate = self.b.quest_action_view()['candidate']
        self.assertIsNotNone(candidate)
        self.frames.clear()
        return dict(candidate, request_id=candidate['action'])

    def operation(self):
        return self.b.quest_action_view()['operation']

    async def reenter(self, state):
        # New 66/sections followed by a complete synthetic 43 and 68.
        # No prior receipt is used to generate a missing wire observation.
        original = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        for packet in original['entry_packets']:
            await self.receive(bytes.fromhex(packet))
        self.assertTrue(self.b.ready)
        self.b.world['map'] = '057'
        self.b.world['entities']['5:3'] = dict(key='5:3', id=3, kind=5, resource=250,
                                               cell=list(self.b.latest[0]['cell']))
        self.b.world['player'].update(baseline()['hero'], name=self.player_name)
        await self.receive(b'\x43\x03\x00\x01\x00\x02\x02\x00\x02\x8a\x00' + bytes([state]))
        await self.receive(b'\x68\0\0')

    async def test_accept_no_a7_reopen_submit_and_recover(self):
        before = deepcopy(self.b.world['inventory'])
        accept = await self.prepare(accept=True)
        for choice in (42, 52, 62, 72):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(epoch=self.b.epoch, request_id=f'bad-{choice}',
                    npc_key='5:3', expected_resource=250, revision=accept['revision'], choice=choice))
        await self.b.api_post('/api/quests/action', accept)
        self.assertEqual(self.operation()['status'], 'pending')
        self.assertEqual(self.b.world['inventory'], before)
        self.assertNotIn('138', self.b.world['quests'])
        await self.receive(update(1, 138))
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertIsNone(self.operation()['observed']['dialog'])
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertIsNone(self.b.dialog_session.dialog)
        self.assertEqual(await self.b.api_post('/api/quests/action', accept), self.operation())
        self.assertEqual(len(self.frames), 1)
        submit = await self.prepare()
        await self.b.api_post('/api/quests/action', submit)
        for i, packet in enumerate(awards(self.player_name)):
            await self.receive(packet)
            self.assertEqual(self.operation()['status'], 'pending' if i < 3 else 'confirmed')
        self.assertEqual(self.b.world['quests']['138'], 2)
        self.assertEqual(self.b.world['player']['experience'], '166214')
        self.assertEqual(self.b.world['inventory']['pocket']['0']['item'], 4417)
        self.assertEqual(await self.b.api_post('/api/quests/action', submit), self.operation())
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(self.aborted)
        await self.read(1, ('后续菜单', 62, '想啊'))
        self.assertIsNone(self.b.quest_action_view()['candidate'])

    async def test_unknown_cannot_replay_across_entry_or_use_snapshot_as_receipt(self):
        submit = await self.prepare()
        await self.b.api_post('/api/quests/action', submit)
        for packet in awards(self.player_name)[1:]:
            await self.receive(packet)
        self.assertEqual(self.operation()['status'], 'pending')
        with patch('quest_action_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertIsNone(self.operation()['observed']['item'])
        await self.reenter(1)
        self.assertTrue(self.operation()['prior_session'])
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        await self.read(1, SUBMIT_MENU)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.frames.clear()
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/quests/action', dict(submit, request_id='new-id',
                epoch=self.b.epoch, revision=self.b.dialog_session.revision))
        self.assertEqual(self.frames, [])
        await self.receive(b'\x43\x01\x00\x8a\x00\x02')
        await self.receive(b'\x68\x01\x00' + item()[3:] + b'\0')
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertIsNone(self.operation()['observed']['item'])

    async def test_queued_exp_update_before_actual_write_blocks_without_sending(self):
        obj = await self.prepare()
        async with self.b.client.zone.lock:
            task = asyncio.create_task(self.b.api_post('/api/quests/action', obj))
            await asyncio.sleep(0)
            self.assertIsNotNone(self.b.quest_action_pending)
            await self.receive(xp())
        result = await task
        self.assertFalse(result['write_started'])
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_closing_while_waiting_for_log_preserves_reservation(self):
        obj = await self.prepare(accept=True)
        await self.b.api_post('/api/quests/action', obj)
        await self.b.api_post('/api/npc/close', dict(epoch=self.b.epoch, request_id=obj['request_id']))
        self.assertTrue(self.b.dialog_session.pending['closed'])
        self.assertEqual(self.operation()['status'], 'pending')
        await self.receive(update(1, 138))
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertEqual(len(self.frames), 1)

    async def test_mismatched_menu_text_or_interrupted_chain_has_no_candidate(self):
        await self.read(1, ('错误的正文', 42, '好的，待会见'))
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        await self.read(1, MENUS[1])
        await self.read(2, ('不同', 12, MENUS[2][2]))
        for choice in (12, 22, 32):
            await self.read(choice, MENUS[choice])
        self.assertIsNone(self.b.quest_action_view()['candidate'])

    async def test_changed_preimage_and_mismatched_character(self):
        obj = await self.prepare()
        self.b.world['player']['experience'] = '165615'
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/quests/action', obj)
        self.b.client.character['name'] = '别人'
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.assertEqual(self.frames, [])

    async def test_wrong_asset_drift_while_awaiting_reply_seals_conflict(self):
        await self.b.api_post('/api/quests/action', await self.prepare())
        await self.receive(item())
        self.b.world['player']['gold'] += 1
        await self.receive(xp())
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'], 'conflict')
        self.assertEqual(len(self.frames), 1)
