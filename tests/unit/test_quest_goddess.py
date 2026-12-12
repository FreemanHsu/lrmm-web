"""Offline NPC263 / 220 / 217 tests. Synthetic A7 replies, no credentials or network."""
import _paths
import asyncio
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import test_quest_action_dispatch as fixture
from test_quest_action_session import dialog, update
from test_quest_guild import baseline, item, option
from npc import npc_dialog
from quest_goddess import check_menu, GoddessQuestIntent, MENUS, PROFILES, REPLIES


class GoddessEvidenceTests(unittest.TestCase):
    def model(self, resource, action, changed=None):
        spec = PROFILES[resource]
        q = spec['quest']
        b = baseline()
        b['quests']['138'] = 2
        for previous in range(104, q):
            b['quests'][str(previous)] = 2
        if action == 'submit':
            b['quests'][str(q)] = 1
            b['inventory']['pocket']['0'] = dict(slot=0, item=spec['item'], count=1,
                option=0, option_level=0, duration=0, synergy=0, synergy_level=0)
        if changed:
            changed(b)
        return GoddessQuestIntent(resource, 'blessing', action, b, npc=3, sequence=20)

    def test_exact_pairs_and_unchanged_assets_both_orders(self):
        for resource, spec in PROFILES.items():
            q = spec['quest']
            for action in ('accept', 'submit'):
                bodies = [update(1 if action == 'accept' else 2, q), dialog(REPLIES[q][action])]
                for first, second in (bodies, bodies[::-1]):
                    model = self.model(resource, action)
                    before = model.public()['expected']
                    self.assertIsNone(model.observe(second, sequence=20))
                    self.assertIsNone(model.observe(first, sequence=21))
                    self.assertIsNone(model.observe(first, sequence=22))
                    self.assertEqual(model.observe(second, sequence=23), 'confirmed')
                    self.assertEqual(model.public()['expected'], before)
                    self.assertEqual(model.finish(), 'confirmed')

    def test_wrong_stage_age_and_extra_fields(self):
        for resource in PROFILES:
            for edit in [lambda b: b['hero'].update(level=5), lambda b: b['hero'].update(level=True),
                         lambda b: b.update(reward=1000), lambda b: b['quests'].update({'106': 1}),
                         lambda b: b['quests'].update({'107': 2})]:
                with self.assertRaises(ValueError):
                    self.model(resource, 'accept', edit)
        for resource, prerequisite in ((220, '104'), (217, '104'), (217, '105')):
            for state in (None, 0, 1, True):
                with self.assertRaises(ValueError):
                    self.model(resource, 'accept', lambda b: b['quests'].update({prerequisite: state}))

    def test_only_the_actual_menu_and_exact_reply(self):
        for resource, spec in PROFILES.items():
            q = spec['quest']
            model = self.model(resource, 'accept')
            quests = model.public()['expected']['quests']
            menu = dict(npc_dialog(option(MENUS[q]['accept'])), resource=resource)
            check_menu(menu, 1, quests)
            with self.assertRaises(ValueError):
                check_menu(dict(menu, text='其他正文'), 1, quests)
            for body in (dialog(REPLIES[q]['accept'], npc=4), dialog(REPLIES[q]['accept'], [2]),
                         dialog(REPLIES[q]['submit']), update(2, q), update(1, 1)):
                model = self.model(resource, 'accept')
                self.assertEqual(model.observe(body, sequence=21), 'conflict')

    def test_refusal_vs_missing_assets_and_partial_observation(self):
        for resource, spec in PROFILES.items():
            q = spec['quest']
            model = self.model(resource, 'submit', lambda b: b['inventory']['pocket'].clear())
            self.assertEqual(model.observe(dialog(REPLIES[q]['missing']), sequence=21), 'rejected')
            model = self.model(resource, 'submit', lambda b: b['inventory']['pocket'].clear())
            self.assertIsNone(model.observe(update(2, q), sequence=21))
            self.assertEqual(model.observe(dialog(REPLIES[q]['submit']), sequence=22), 'conflict')
            model = self.model(resource, 'submit')
            self.assertIsNone(model.observe(update(2, q), sequence=21))
            self.assertEqual(model.observe(dialog(REPLIES[q]['missing']), sequence=22), 'conflict')
            model = self.model(resource, 'submit')
            self.assertIsNone(model.observe(dialog(REPLIES[q]['submit']), sequence=21))
            self.assertEqual(model.observe(b'\x43\0\0', sequence=22), 'unconfirmed')
            self.assertEqual(model.observe(update(2, q), sequence=23), 'unconfirmed')


class GoddessDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.QuestActionDispatchTests.asyncSetUp(self)
        self.b.world['player'].update(level=24, experience='166214', next_experience='193506')
        await self.receive(b'\x68\0\0')
        await self.receive(b'\x43\x03\0\x01\0\x02\x02\0\x02\x8a\0\x02')
        self.location(263)

    asyncTearDown = fixture.QuestActionDispatchTests.asyncTearDown
    receive = fixture.QuestActionDispatchTests.receive

    def location(self, resource):
        self.resource = resource
        self.spec = PROFILES[resource]
        self.q = self.spec['quest']
        self.b.world['map'] = self.spec['map']
        self.b.world['entities']['5:3'] = dict(key='5:3', id=3, kind=5,
            resource=resource, cell=list(self.b.latest[0]['cell']))

    def operation(self):
        return self.b.quest_action_view()['operation']

    async def prepare(self, action, triple=None):
        self.reads += 1
        await self.b.api_post('/api/npc/open', dict(epoch=self.b.epoch, request_id=f'read-{self.reads}',
            npc_key='5:3', expected_resource=self.resource))
        await self.receive(option(triple or MENUS[self.q][action]))
        self.frames.clear()
        candidate = self.b.quest_action_view()['candidate']
        if candidate is None:
            return None
        self.assertEqual(candidate['action'], action)
        return dict(candidate, request_id=f'write-{self.reads}')

    async def perform(self, action, state, reply):
        body = await self.prepare(action)
        self.assertIsNotNone(body)
        for selector in (2, 12):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select', dict(epoch=self.b.epoch, npc_key='5:3',
                    expected_resource=self.resource, request_id='plain', choice=selector, revision=body['revision']))
        before = deepcopy(self.b.world['inventory']), self.b.world['player']['gold']
        self.assertEqual((await self.b.api_post('/api/quests/action', body))['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        if state:
            await self.receive(update(state, self.q))
            self.assertEqual(self.operation()['status'], 'pending')
        await self.receive(dialog(REPLIES[self.q][reply]))
        self.assertEqual(self.operation()['status'], 'confirmed' if state else 'rejected')
        self.assertEqual(self.operation()['quest'], self.q)
        self.assertEqual((self.b.world['inventory'], self.b.world['player']['gold']), before)
        self.assertEqual(await self.b.api_post('/api/quests/action', body), self.operation())
        self.assertEqual(len(self.frames), 1)

    async def test_three_stages_explicit_refusal_pickup_then_completion(self):
        for slot, resource in enumerate((263, 220, 217)):
            self.location(resource)
            await self.perform('accept', 1, 'accept')
            await self.perform('submit', None, 'missing')
            self.assertEqual(self.b.world['quests'][str(self.q)], 1)
            await self.receive(item(slot, self.spec['item']))
            await self.perform('submit', 2, 'submit')
            self.assertIsNone(await self.prepare('submit'))
        self.assertEqual(self.b.world['quests']['104'], 2)
        self.assertEqual(self.b.world['quests']['105'], 2)
        self.assertEqual(self.b.world['quests']['106'], 2)
        self.assertNotIn('107', self.b.world['quests'])
        self.assertEqual([r['item'] for r in self.b.world['inventory']['pocket'].values()], [178, 179, 180])
        self.assertFalse(self.aborted)

    async def test_third_stage_requires_both_logs_and_does_not_enable_final_trade(self):
        self.location(217)
        await self.receive(update(2, 104))
        self.assertIsNone(await self.prepare('accept'))
        await self.receive(update(2, 105))
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.assertIsNone(await self.prepare('accept', MENUS[105]['accept']))
        body = await self.prepare('accept')
        self.assertEqual(body['expected_resource'], 217)
        self.b.world['entities']['5:3']['resource'] = 296
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/quests/action', body)
        self.b.world['map'] = '067'
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/open', dict(epoch=self.b.epoch, request_id='unavailable',
                npc_key='5:3', expected_resource=296))
        self.assertEqual(self.frames, [])

    async def test_missing_third_stage_dialog_stays_unconfirmed_after_reentry(self):
        self.location(217)
        await self.receive(update(2, 104))
        await self.receive(update(2, 105))
        await self.receive(update(1, 106))
        await self.receive(item(0, 180))
        hero = deepcopy(self.b.world['player'])
        await self.b.api_post('/api/quests/action', await self.prepare('submit'))
        await self.receive(update(2, 106))
        with patch('quest_action_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        entry = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        for packet in entry['entry_packets']:
            await self.receive(bytes.fromhex(packet))
        self.b.world['player'].update(hero)
        self.location(217)
        await self.receive(b'\x68\x01\0' + item(0, 180)[3:] + b'\0')
        await self.receive(b'\x43\x03\0\x68\0\x02\x69\0\x02\x6a\0\x01')
        self.assertIsNone(await self.prepare('submit'))
        self.assertTrue(self.operation()['prior_session'])
        await self.receive(update(2, 106))
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertIsNone(self.operation()['observed']['dialog'])
        self.assertEqual(self.frames, [])

    async def test_no_second_stage_without_first_and_no_cross_npc_menu(self):
        self.location(220)
        self.assertIsNone(await self.prepare('accept'))
        self.location(263)
        self.assertIsNone(await self.prepare('accept', MENUS[105]['accept']))
        self.assertIsNone(await self.prepare('submit'))
        self.assertEqual(self.frames, [])

    async def test_prewrite_mutation_and_duplicate_request_do_not_send(self):
        body = await self.prepare('accept')
        async with self.b.client.zone.lock:
            task = asyncio.create_task(self.b.api_post('/api/quests/action', body))
            await asyncio.sleep(0)
            self.assertIsNotNone(self.b.quest_action_pending)
            await self.receive(item(0, 178))
        receipt = await task
        self.assertFalse(receipt['write_started'])
        self.assertEqual(receipt['status'], 'unconfirmed')
        self.assertEqual(await self.b.api_post('/api/quests/action', body), receipt)
        self.assertEqual(self.frames, [])

    async def test_partial_then_timeout_new_snapshot_does_not_repair_old_receipt(self):
        hero = deepcopy(self.b.world['player'])
        await self.b.api_post('/api/quests/action', await self.prepare('accept'))
        await self.receive(update(1, 104))
        with patch('quest_action_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertIsNone(self.operation()['observed']['dialog'])
        self.assertEqual(len(self.frames), 1)
        entry = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        for packet in entry['entry_packets']:
            await self.receive(bytes.fromhex(packet))
        self.b.world['player'].update(hero)
        self.location(263)
        await self.receive(b'\x68\0\0')
        await self.receive(b'\x43\x03\0\x01\0\x02\x02\0\x02\x8a\0\x02')
        self.assertTrue(self.operation()['prior_session'])
        self.assertIsNone(await self.prepare('accept'))
        await self.receive(b'\x43\x01\0\x68\0\x01')
        self.assertIsNone(await self.prepare('submit'))
        await self.receive(b'\x43\x01\0\x68\0\x02')
        self.location(220)
        self.assertIsNone(await self.prepare('accept'))
        await self.receive(update(2, 105))
        self.location(217)
        self.assertIsNone(await self.prepare('accept'))
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertIsNone(self.operation()['observed']['dialog'])

    async def test_unexpected_gold_cannot_confirm(self):
        await self.receive(update(1, 104))
        await self.receive(item(0, 178))
        await self.b.api_post('/api/quests/action', await self.prepare('submit'))
        await self.receive(update(2, 104))
        self.b.world['player']['gold'] += 1000
        await self.receive(dialog(REPLIES[104]['submit']))
        self.assertEqual(self.operation()['status'], 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_disappearing_item_cannot_confirm(self):
        await self.receive(update(1, 104))
        await self.receive(item(0, 178))
        await self.b.api_post('/api/quests/action', await self.prepare('submit'))
        await self.receive(dialog(REPLIES[104]['submit']))
        self.b.world['inventory']['pocket'].clear()
        await self.receive(update(2, 104))
        self.assertEqual(self.operation()['status'], 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)
