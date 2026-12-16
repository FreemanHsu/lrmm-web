"""NPC250 choices 62 and 72 with synthetic packets. No game connection."""
import _paths
import asyncio
import itertools
import struct
from copy import deepcopy
import unittest
from unittest.mock import patch

from npc import npc_dialog
from quest_guild_hunt import PROFILE, MENU_TEXT, ACCEPT_TEXT, check_hunt_menu, GuildHuntIntent
from quest_guild_hunt import DELIVERY_MENU, DELIVERY_TEXT
from pet_view import PetView
from test_owner_pet_session import packet
import test_quest_guild as guild
from quest_pet_journal_cases import check_pet_history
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
        self.assertEqual(PROFILE['choices'], {'accept': 62, 'submit': 72})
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

    async def test_138_delivery_then_accept_139_log_first_and_no_forged_delivery(self):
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


SUBMIT = (DELIVERY_MENU, 72, '是的')


def hides(slot=5, count=10):
    return struct.pack('<BBBHHBBIBB', 0x85, slot, 1, 4418, count, 0, 0, 0, 0, 0)


def rabbit(slot=0, resource=101, variant=1):
    raw = bytearray(packet(slot=slot))
    struct.pack_into('<H', raw, 3, resource)
    raw[31] = variant
    struct.pack_into('<HH', raw, 34, 43, 18)
    return bytes(raw)


def delivery():
    value = before()
    value['roster'] = dict(revision=0, slots={})
    value['quests']['139'] = 1
    value['inventory']['pocket']['5'] = dict(value['inventory']['pocket']['3'], slot=5, item=4418, count=10)
    return value


def evidence():
    return (b'\x85\x05\0', rabbit(), guild.xp(173614), update(2, 139), dialog(DELIVERY_TEXT))


class DeliveryEvidenceTests(unittest.TestCase):
    def test_exact_ownership_and_all_orders(self):
        for order in itertools.permutations(evidence()):
            b = delivery()
            model = intent(b, 'submit')
            bag, experience = deepcopy(b['inventory']), b['hero']['experience']
            for n, body in enumerate(order):
                projection = None
                if body[0] == 0x85:
                    del bag['pocket']['5']
                elif body[0] == 0xb6:
                    experience = '173614'
                elif body[0] == 0x67:
                    projection = PetView.from_packet(body).public()
                status = model.observe(body, sequence=61 + n, inventory=bag, experience=experience,
                                       pet_projection=projection)
                self.assertEqual(status, 'confirmed' if n == 4 else None)
            self.assertEqual(model.public()['expected'], delivery())
            self.assertEqual(model.public()['observed']['consumed'], [b['inventory']['pocket']['5']])
            self.assertEqual(model.public()['observed']['pet']['resource'], 101)
            self.assertEqual(model.public()['observed']['experience'], '173614')

    def test_capacity_level_missing_or_special_hides_and_wrong_quest(self):
        for edit in (lambda b:b.pop('roster'), lambda b:b['quests'].pop('139'),
                     lambda b:b['quests'].update({'140':1}), lambda b:b['quests'].update({'138':1}),
                     lambda b:b['hero'].update(experience='185506'),
                     lambda b:b['inventory']['pocket']['5'].update(count=9),
                     lambda b:b['inventory']['pocket']['5'].update(count=11),
                     lambda b:b['inventory']['pocket']['5'].update(option=2),
                     lambda b:b.update(roster=dict(revision=20, slots={f'1:{i}':[i+1,0,'a'*64] for i in range(20)})),
                     lambda b:b.update(roster=dict(revision=1, slots={'0:0':[1,0,'b'*64]}))):
            b=delivery()
            edit(b)
            with self.assertRaises(ValueError):
                intent(b, 'submit')

    def test_wrong_quest_text_pet_xp_item_or_projection_cannot_confirm(self):
        for body in (guild.xp(173613), update(1,139), update(2,138), dialog(ACCEPT_TEXT),
                     dialog(DELIVERY_TEXT, npc=4), dialog('你没有带来10张拳击兔的皮'),
                     rabbit(1), rabbit(0,102), rabbit(0,101,0), b'\x85\x04\0', b'\x85\x05\2',
                     b'\x85\x05\0', hides(5, 1)):
            model = intent(delivery(), 'submit')
            projection = PetView.from_packet(body).public() if body[0] == 0x67 else None
            self.assertEqual(model.observe(body, sequence=61, inventory=delivery()['inventory'],
                experience='165614', pet_projection=projection), 'conflict')


class GuildDeliveryDispatchTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = guild.GuildDispatchTests.asyncSetUp
    asyncTearDown = guild.GuildDispatchTests.asyncTearDown
    receive = guild.GuildDispatchTests.receive
    read = guild.GuildDispatchTests.read
    operation = guild.GuildDispatchTests.operation
    reenter = guild.GuildDispatchTests.reenter

    async def prepare(self, stacks=((5,10),)):
        await self.receive(update(2, 138))
        await self.receive(update(1, 139))
        for slot,count in stacks:
            await self.receive(hides(slot,count))
        await self.read(1, SUBMIT)
        self.frames.clear()
        c=self.b.quest_action_view()['candidate']
        if c is None:
            return None
        self.assertEqual(c['action'],'submit')
        return dict(c,request_id='submit-139')

    async def start(self, body):
        self.assertIsNotNone(body)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/select',dict(epoch=self.b.epoch,npc_key='5:3',
                expected_resource=250,choice=72,revision=body['revision'],request_id='plain'))
        changed=deepcopy(body)
        changed['expected']['roster']['revision']+=1
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/quests/action',changed)
        self.assertEqual(self.frames,[])
        pending=await self.b.api_post('/api/quests/action',body)
        self.assertEqual(pending['status'],'pending')
        self.assertEqual(self.b.dialog_session.pending['choice'],72)
        self.assertEqual(await self.b.api_post('/api/quests/action',body),pending)
        self.assertEqual(len(self.frames),1)

    async def test_split_stack_release_first_empty_pet_and_log(self):
        await self.receive(packet(slot=0))
        body = await self.prepare(((10,6),(5,4)))
        await self.start(body)
        before=deepcopy(self.b.world['pets'])
        for raw in (b'\x85\x05\0',b'\x85\x0a\0',rabbit(1),guild.xp(173614),update(2,139)):
            await self.receive(raw)
            self.assertEqual(self.operation()['status'],'pending')
        await self.receive(dialog(DELIVERY_TEXT))
        self.assertEqual(self.operation()['status'],'confirmed')
        self.assertEqual(await self.b.api_post('/api/quests/action',body),self.operation())
        self.assertEqual(self.b.world['quests']['139'],2)
        self.assertEqual(self.b.world['inventory']['pocket'],{})
        self.assertEqual(self.b.world['player']['experience'],'173614')
        pet=self.b.world['pets']['1:1']
        self.assertEqual(pet['resource'],101)
        self.assertEqual(self.operation()['observed']['pet']['raw_hash'],pet['raw_hash'])
        check_pet_history(self, 139)
        self.assertEqual({k:v for k,v in self.b.world['pets'].items() if k!='1:1'},before)
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames),1)

    async def test_missing_hides_and_inexact_menus(self):
        self.assertIsNone(await self.prepare(((5,9),)))
        await self.receive(hides())
        for menu in [(DELIVERY_MENU+' ',72,'是的'),(DELIVERY_MENU,72,'好'),OPEN]:
            await self.read(1,menu)
            self.assertIsNone(self.b.quest_action_view()['candidate'])

    async def test_no_cross_level_delivery(self):
        self.b.world['player']['experience']='191014'
        self.assertIsNone(await self.prepare())

    async def test_full_pet_pocket(self):
        for slot in range(20):
            await self.receive(packet(slot=slot))
        self.assertIsNone(await self.prepare())

    async def test_current_roster_rechecked_before_write(self):
        body=await self.prepare()
        async with self.b.client.zone.lock:
            task=asyncio.create_task(self.b.api_post('/api/quests/action',body))
            await asyncio.sleep(0)
            self.assertIsNotNone(self.b.quest_action_pending)
            await self.receive(packet(slot=0))
        op=await task
        self.assertEqual(op['status'],'unconfirmed')
        self.assertFalse(op['write_started'])
        self.assertEqual(self.frames,[])

    async def test_absent_pet_even_with_log_and_a7_does_not_confirm_or_retry(self):
        body=await self.prepare()
        await self.start(body)
        for raw in evidence():
            if raw[0]!=0x67:
                await self.receive(raw)
        self.assertEqual(self.operation()['status'],'pending')
        with patch('quest_action_session.REPLY_TIMEOUT',0):
            await self.timers.pop()
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'],'unconfirmed')
        self.assertIsNone(self.operation()['observed']['pet'])
        await self.reenter(2)
        await self.receive(update(1,139))
        await self.receive(hides())
        await self.read(1,SUBMIT)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.assertTrue(self.operation()['prior_session'])
        await self.receive(rabbit())
        self.assertEqual(self.operation()['status'],'unconfirmed')
        self.assertIsNone(self.operation()['observed']['pet'])

    async def test_extra_pet_or_wrong_slot_does_not_confirm(self):
        await self.start(await self.prepare())
        await self.receive(rabbit(1))
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'],'conflict')

    async def test_no_bonus_67_or_replacement_of_owned_pet(self):
        await self.start(await self.prepare())
        await self.receive(rabbit())
        self.assertEqual(self.operation()['status'], 'pending')
        await self.receive(rabbit())
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'], 'conflict')

    async def test_forged_existing_pet_change_does_not_match_reward(self):
        await self.start(await self.prepare())
        self.b.world['pets']['1:19']['resource'] = 101
        await self.receive(evidence()[0])
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'], 'conflict')

    async def test_one_stack_receipt_stays_final_across_reentry_and_stale_snapshot(self):
        body = await self.prepare()
        await self.start(body)
        for raw in evidence():
            await self.receive(raw)
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertEqual(self.operation()['observed']['pet']['slot'], 0)
        await self.reenter(2)
        await self.receive(update(1, 139))
        await self.receive(hides())
        await self.read(1, SUBMIT)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.assertTrue(self.operation()['prior_session'])
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.frames.clear()
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/quests/action', dict(body, request_id='retry',
                epoch=self.b.epoch, revision=self.b.dialog_session.revision))
        self.assertEqual(self.frames, [])

    async def test_unrelated_gold_change_is_not_masked_by_pet_projection(self):
        await self.start(await self.prepare())
        self.b.world['player']['gold']+=1
        await self.receive(rabbit())
        self.assertTrue(self.aborted)
        self.assertEqual(self.operation()['status'],'conflict')
