"""Pure evidence tests for NPC250 choice 62. No game connection."""
import _paths
import asyncio
from copy import deepcopy
import unittest
from unittest.mock import patch

from npc import npc_dialog
from quest_guild_hunt import PROFILE, MENU_TEXT, ACCEPT_TEXT, check_hunt_menu, GuildHuntIntent
import test_quest_guild as guild
from test_quest_guild import baseline, option
from test_quest_action_session import dialog, update


def before():
    value = baseline()
    value['quests']['138'] = 2
    value['inventory']['pocket']['3'] = dict(item=4417, count=1, slot=3,
        option=0, option_level=0, duration=0, synergy=0, synergy_level=0)
    return value


def intent(expected=None, action='accept'):
    return GuildHuntIntent('hunt', action, expected or before(), npc=3, sequence=60)


def feed(model, packet, sequence):
    return model.observe(packet, sequence=sequence, inventory=before()['inventory'], experience='165614')


class GuildHuntTests(unittest.TestCase):
    def test_stage_and_strict_original_open_menu(self):
        self.assertEqual(PROFILE['choices'], {'accept': 62})
        menu = dict(npc_dialog(option((MENU_TEXT, 62, '想啊'))), resource=250)
        check_hunt_menu(menu, 1, before()['quests'])
        for change in [lambda m: m.update(resource=251), lambda m: m.update(text='相似'),
                       lambda m: m['items'][1].update(id=72), lambda m: m['options'][0].update(id=82),
                       lambda m: m['options'].append(m['options'][0])]:
            actual = deepcopy(menu)
            change(actual)
            with self.assertRaises(ValueError):
                check_hunt_menu(actual, 1, before()['quests'])
        for missing in ({}, {'138': 1}, {'138': 2, '139': 1}, {'138': 2, '140': 1}):
            with self.assertRaises(ValueError):
                check_hunt_menu(menu, 1, missing)
        with self.assertRaises(ValueError):
            check_hunt_menu(menu, 2, before()['quests'])

    def test_no_delivery_or_wrong_precondition(self):
        with self.assertRaises(ValueError):
            intent(action='submit')
        for change in [lambda b: b.update(quests={}), lambda b: b['quests'].update({'138': 1}),
                       lambda b: b['quests'].update({'139': 2}), lambda b: b['quests'].update({'141': 1}),
                       lambda b: b['hero'].update(level=14), lambda b: b['hero'].update(experience=165614),
                       lambda b: b.update(choice=62)]:
            value = before()
            change(value)
            with self.assertRaises(ValueError):
                intent(value)

    def test_exact_log_and_reply_in_both_orders(self):
        for first, second in ((update(1, 139), dialog(ACCEPT_TEXT)), (dialog(ACCEPT_TEXT), update(1, 139))):
            original = before()
            model = intent(original)
            original['inventory']['pocket'].clear()
            self.assertIsNone(feed(model, second, 60))
            self.assertIsNone(model.public()['observed'])
            self.assertIsNone(feed(model, first, 61))
            self.assertIsNone(feed(model, first, 62))
            self.assertEqual(feed(model, second, 63), 'confirmed')
            self.assertEqual(model.public()['expected'], before())
            self.assertEqual(model.public()['quest'], 139)
            self.assertEqual(model.finish('conflict'), 'confirmed')

    def test_snapshot_and_unexpected_assets_never_supply_evidence(self):
        for body in (b'\x43\x01\0\x8b\0\x01', b'\x68\0\0', dialog(ACCEPT_TEXT, npc=4),
                     dialog(ACCEPT_TEXT, [72]), dialog(ACCEPT_TEXT + ' '), update(2, 139),
                     update(1, 138), b'\x85\x03\x00'):
            model = intent()
            self.assertEqual(feed(model, body, 61), 'unconfirmed' if body[0] in (0x43, 0x68) else 'conflict')
            self.assertNotEqual(model.finish(), 'confirmed')
        for patch in [dict(experience='165615'), dict(inventory={'pocket': {}, 'equipment': {}})]:
            model = intent()
            self.assertIsNone(feed(model, update(1, 139), 61))
            args = dict(inventory=before()['inventory'], experience='165614')
            args.update(patch)
            self.assertEqual(model.observe(dialog(ACCEPT_TEXT), sequence=62, **args), 'conflict')

    def test_partial_evidence_stays_unconfirmed(self):
        model = intent()
        self.assertIsNone(feed(model, update(1, 139), 61))
        self.assertEqual(model.finish(), 'unconfirmed')
        self.assertEqual(feed(model, dialog(ACCEPT_TEXT), 62), 'unconfirmed')
        self.assertIsNone(model.public()['observed']['dialog'])


OPEN = (MENU_TEXT, 62, '想啊')


class GuildHuntDispatchTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = guild.GuildDispatchTests.asyncSetUp
    asyncTearDown = guild.GuildDispatchTests.asyncTearDown
    receive = guild.GuildDispatchTests.receive
    read = guild.GuildDispatchTests.read
    operation = guild.GuildDispatchTests.operation
    reenter = guild.GuildDispatchTests.reenter

    async def prepare_hunt(self):
        await self.read(1, OPEN)
        self.frames.clear()
        candidate = self.b.quest_action_view()['candidate']
        self.assertIsNotNone(candidate)
        self.assertEqual(candidate['action'], 'accept')
        self.assertEqual(candidate['expected']['quests']['138'], 2)
        return dict(candidate, request_id='start-139')

    async def begin(self):
        body = await self.prepare_hunt()
        for choice in (42, 52, 62, 72):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(epoch=self.b.epoch, request_id='plain',
                    npc_key='5:3', expected_resource=250, choice=choice, revision=body['revision']))
        for change in [dict(action='submit'), dict(quest=139), dict(revision=body['revision']+1),
                       dict(expected=before()), dict(expected_resource=263)]:
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/quests/action', dict(body, **change))
        self.assertEqual(self.frames, [])
        pending = await self.b.api_post('/api/quests/action', body)
        self.assertEqual(pending['status'], 'pending')
        self.assertEqual(pending['quest'], 139)
        self.assertEqual(self.b.dialog_session.pending['choice'], 62)
        self.assertEqual(await self.b.api_post('/api/quests/action', body), pending)
        self.assertEqual(len(self.frames), 1)
        return body

    async def test_138_delivery_then_accept_139_log_first_and_no_delivery(self):
        submit = await guild.GuildDispatchTests.prepare(self)
        await self.b.api_post('/api/quests/action', submit)
        for packet in guild.awards(self.player_name):
            await self.receive(packet)
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertEqual(self.operation()['quest'], 138)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        body = await self.begin()
        self.assertEqual(body['expected']['hero']['experience'], '166214')
        self.assertEqual(body['expected']['inventory']['pocket']['0']['item'], 4417)
        await self.receive(update(1, 139))
        self.assertEqual(self.operation()['status'], 'pending')
        self.assertIsNotNone(self.b.dialog_session.pending)
        await self.receive(dialog(ACCEPT_TEXT))
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertEqual(self.operation()['observed']['dialog']['text'], ACCEPT_TEXT)
        self.assertEqual(await self.b.api_post('/api/quests/action', body), self.operation())
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.world['inventory'], body['expected']['inventory'])
        self.assertEqual(self.b.world['player']['experience'], '166214')
        for count in (1, 10):
            stack = bytearray(guild.item(1, 4418))
            stack[5:7] = count.to_bytes(2, 'little')
            await self.receive(bytes(stack))
            self.assertEqual(self.b.world['inventory']['pocket']['1']['count'], count)
            await self.read(1, ('交付', 72, '好的'))
            self.assertIsNone(self.b.quest_action_view()['candidate'])
            self.frames.clear()
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(epoch=self.b.epoch, npc_key='5:3',
                    request_id='deliver', expected_resource=250, choice=72, revision=self.b.dialog_session.revision))
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/quests/action', dict(body, action='submit',
                    request_id='deliver-139', revision=self.b.dialog_session.revision))
            self.assertEqual(self.frames, [])
        self.assertFalse(self.aborted)

    async def test_reply_first_and_fresh_stale_snapshot_cannot_repeat(self):
        await self.receive(update(2, 138))
        await self.begin()
        await self.receive(dialog(ACCEPT_TEXT))
        self.assertEqual(self.operation()['status'], 'pending')
        await self.receive(update(1, 139))
        self.assertEqual(self.operation()['status'], 'confirmed')
        await self.reenter(2)
        await self.read(1, OPEN)
        self.assertIsNone(self.b.quest_action_view()['candidate'])

    async def test_exact_first_read_requires_complete_first_stage_and_level(self):
        await self.read(1, OPEN)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        await self.receive(update(2, 138))
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        for menu in [(MENU_TEXT + ' ', 62, '想啊'), (MENU_TEXT, 72, '想啊'), guild.SUBMIT_MENU]:
            await self.read(1, menu)
            self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.b.world['player']['level'] = 14
        await self.read(1, OPEN)
        self.assertIsNone(self.b.quest_action_view()['candidate'])

    async def test_prewrite_inventory_mutation_blocks_62(self):
        await self.receive(update(2, 138))
        body = await self.prepare_hunt()
        async with self.b.client.zone.lock:
            task = asyncio.create_task(self.b.api_post('/api/quests/action', body))
            await asyncio.sleep(0)
            self.assertIsNotNone(self.b.quest_action_pending)
            await self.receive(guild.item(3, 4418))
        receipt = await task
        self.assertFalse(receipt['write_started'])
        self.assertEqual(receipt['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_unsettled_138_does_not_unlock_139_on_reentry(self):
        submit = await guild.GuildDispatchTests.prepare(self)
        await self.b.api_post('/api/quests/action', submit)
        await self.receive(update(2, 138))
        with patch('quest_action_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.assertTrue(self.aborted)
        await self.reenter(2)
        await self.read(1, OPEN)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.assertEqual(self.operation()['status'], 'unconfirmed')

    async def test_partial_log_does_not_confirm_or_allow_retry_after_reentry(self):
        await self.receive(update(2, 138))
        await self.begin()
        await self.receive(update(1, 139))
        with patch('quest_action_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        await self.reenter(2)
        await self.read(1, OPEN)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        await self.receive(b'\x43\x02\0\x8a\0\x02\x8b\0\x01')
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertIsNone(self.operation()['observed']['dialog'])

    async def test_139_gold_change_cannot_confirm(self):
        await self.receive(update(2, 138))
        await self.begin()
        await self.receive(update(1, 139))
        self.b.world['player']['gold'] += 1
        await self.receive(dialog(ACCEPT_TEXT))
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'], 'conflict')
