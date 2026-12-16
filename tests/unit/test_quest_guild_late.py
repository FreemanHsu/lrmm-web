"""Quest26–29 complete synthetic menu, send, packet replay and re-entry tests."""
import _paths
import json
import struct
import unittest

from gameplay import inventory_delta
from quest_guild_tracks import REFUSALS
from quest_level_reward import NEXT
from test_quest_guild_hunt import rabbit
from npc import npc_dialog
from quest_action_profile import intent, profile
from quest_guild_late import MENUS, REPLIES, FRUIT, REFUSAL, check_menu
import test_quest_guild as guild
from quest_pet_journal_cases import check_pet_history
from test_quest_action_session import dialog, update


def stack(slot, item, count=1):
    return struct.pack('<BBBHHBBIBB', 0x85, slot, 1, item, count, 0, 0, 0, 0, 0)


def levelup(level, free, hp=50):
    return struct.pack('<BBHHQQ14H', 0xb8, 3, level, free, NEXT[level-1], NEXT[level],
                       *([1] * 10), hp, 10, 50, 10)


def points(n):
    return struct.pack('<BH', 0x46, n)


def log(q, active=True):
    if q in (132, 133, 143, 144):
        return ({str(q-1): 2} if q in (133, 144) else {}) | ({str(q): 1} if active else {})
    if q == 145:
        return {'145': 1} if active else {}
    return {**{str(id): 2 for id in range(138, q)}, **({str(q): 1} if active else {})}


def baseline(q=140, active=True, *items):
    value = guild.baseline()
    value['hero']['level'] = 25
    value['quests'] = log(q, active)
    for body in items:
        slot, row = inventory_delta(body)
        value['inventory']['pocket'][str(slot)] = row
    return value


def model(resource, action, value):
    return intent(resource, 'test', action, value, npc=3, sequence=8)


class GuildLateEvidence(unittest.TestCase):
    def test_level_reward_needs_complete_ordered_pair_per_level(self):
        value = baseline(132, True, stack(2, 4410, 6))
        value.update(role_type=3, growth=dict(free_points=20, skill_points=4, base_experience='290'))
        value['hero'].update(level=5, experience='300', next_experience='530')
        first, second = levelup(6, 25), levelup(7, 30)
        for packets in [[points(5)], [guild.xp(900)], [second], [levelup(6, 26)], [levelup(6, 25, 49)],
                        [first, points(6)], [first, second], [first, guild.xp(900)], [first, points(5), guild.xp(900)],
                        [first, points(5), second, points(6), guild.xp(899)]]:
            operation = model(207, 'submit', value)
            for n, packet in enumerate(packets, 9):
                out = operation.observe(packet, sequence=n, inventory=value['inventory'], experience='300')
                self.assertEqual(out, 'conflict' if n == len(packets) + 8 else None)
        for change in [dict(skill_points=True), dict(base_experience='289'), dict(free_points=65530)]:
            with self.assertRaises(ValueError):
                model(207, 'submit', dict(value, growth=dict(value['growth'], **change)))

    def test_only_exact_menu_text_labels_and_stage(self):
        for (resource, q, active, choice), triple in MENUS.items():
            menu = dict(npc_dialog(guild.option(triple)), resource=resource)
            check_menu(menu, choice, log(q, active), name='{name}')
            for key, patch in [('text', menu['text']+' '), ('options', []), ('text_encoding_valid', 1)]:
                with self.assertRaises(ValueError):
                    check_menu(dict(menu, **{key: patch}), choice, log(q, active))
            with self.assertRaises(ValueError):
                check_menu(menu, choice, log(q, not active))
            with self.assertRaises(ValueError):
                check_menu(menu, choice + 1, log(q, active))

    def test_requirements(self):
        for resource, action, value in [
                (320, 'gather', baseline(140, False)), (320, 'submit', baseline()),
                (320, 'gather', baseline(140, True, stack(0, 4421, 10))),
                (320, 'gather', baseline(140, True, stack(0, 4419, 100))),
                (320, 'gather', baseline(140, True, *(stack(i, 1) for i in range(80)))),
                (250, 'submit', baseline(140, True, stack(0, 4420, 10))),
                (250, 'submit', baseline(140, True, stack(0, 4421, 11))),
                (250, 'submit', baseline(142, True, stack(0, 4422))),
                (250, 'accept', baseline(142, False, stack(0, 4422))),
                (268, 'inspect', baseline()), (311, 'submit', baseline(142, True)),
                (311, 'submit', baseline(142, True, stack(0, 4422, 2)))]:
            with self.assertRaises(ValueError):
                model(resource, action, value)
        for change in [lambda v: v['quests'].update({'139': 1}), lambda v: v['quests'].update({'142': 1}),
                       lambda v: v['hero'].update(level=24), lambda v: v['hero'].update(next_experience='188614')]:
            value = baseline(141)
            change(value)
            with self.assertRaises(ValueError):
                model(250, 'submit', value)

    def test_gather_needs_exact_85_and_compatible_dialog_both_orders(self):
        for item in FRUIT:
            for swap in (True, False):
                value = baseline(140, True, stack(3, item, 3))
                operation = model(320, 'gather', value)
                packets = [dialog(FRUIT[item]), stack(3, item, 4)]
                if swap:
                    packets.reverse()
                for n, packet in enumerate(packets, 9):
                    if packet[0] == 0x85:
                        value['inventory']['pocket']['3'] = inventory_delta(packet)[1]
                    args = dict(inventory=value['inventory'], experience='165614')
                    self.assertIsNone(operation.observe(packet, sequence=8, **args))
                    self.assertEqual(operation.observe(packet, sequence=n, **args), 'confirmed' if n == 10 else None)
                self.assertEqual(operation.public()['expected']['inventory']['pocket']['3']['count'], 3)
                self.assertIsNone(operation.public()['observed']['quest'])
        for packet in [stack(1, 4421), stack(0, 4420), stack(0, 4421, 2), update(2, 140),
                       dialog(FRUIT[4421], npc=4), guild.xp(188614), b'\x43\0\0', b'\x68\0\0']:
            value = baseline()
            operation = model(320, 'gather', value)
            self.assertIsNone(operation.observe(dialog(FRUIT[4421]), sequence=9,
                                               inventory=value['inventory'], experience='165614'))
            if packet[0] == 0x85:
                slot, row = inventory_delta(packet)
                value['inventory']['pocket'][str(slot)] = row
            result = operation.observe(packet, sequence=10, inventory=value['inventory'], experience='165614')
            self.assertEqual(result, 'unconfirmed' if packet[0] in (0x43, 0x68) else 'conflict')

    def test_cost_must_precede_reward_and_snapshot_cannot_confirm(self):
        value = baseline(140, True, stack(0, 4421, 7), stack(3, 4421, 3))
        for packet in [b'\x85\x03\x00', b'\x85\x00\x02', stack(0, 876), guild.xp(188613)]:
            operation = model(250, 'submit', value)
            self.assertEqual(operation.observe(packet, sequence=9, inventory=value['inventory'],
                                               experience='165614'), 'conflict')
        operation = model(250, 'submit', value)
        for seq, packet in enumerate([b'\x85\x00\x00', b'\x85\x03\x00', stack(0, 876),
                                     update(2, 140), dialog(REPLIES[140, 'submit'])], 9):
            if packet[0] == 0x85:
                slot, row = inventory_delta(packet)
                if row:
                    value['inventory']['pocket'][str(slot)] = row
                else:
                    del value['inventory']['pocket'][str(slot)]
            self.assertIsNone(operation.observe(packet, sequence=seq, inventory=value['inventory'], experience='165614'))
        self.assertEqual(operation.finish(), 'unconfirmed')
        self.assertEqual(operation.observe(guild.xp(188614), sequence=16,
                                           inventory=value['inventory'], experience='188614'), 'unconfirmed')
        self.assertEqual(len(operation.public()['observed']['consumed']), 2)


class GuildLateDispatch(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = guild.GuildDispatchTests.asyncSetUp
    asyncTearDown = guild.GuildDispatchTests.asyncTearDown
    receive = guild.GuildDispatchTests.receive
    operation = guild.GuildDispatchTests.operation
    reenter = guild.GuildDispatchTests.reenter

    async def place(self, q, active, resource):
        self.b.world['player']['level'] = 25
        self.b.world['map'] = profile(resource)['map']
        self.b.world['entities']['5:3']['resource'] = resource
        entries = log(q, active)
        await self.receive(struct.pack('<BH', 0x43, len(entries)) +
                           b''.join(struct.pack('<HB', int(k), v) for k, v in entries.items()))

    async def read(self, q, active, resource, bad_first=False):
        for choice in profile(resource, self.b.world['quests'])['reads']:
            self.reads += 1
            body = dict(epoch=self.b.epoch, request_id=f'read-{self.reads}', npc_key='5:3',
                        expected_resource=resource)
            if choice != 1:
                body.update(choice=choice, revision=self.b.dialog_session.revision)
            await self.b.api_post('/api/npc/open' if choice == 1 else '/api/npc/select', body)
            triple = MENUS[resource, q, active, choice]
            if bad_first and choice == 1:
                triple = ('另一个任务', *triple[1:])
            await self.receive(guild.option((triple[0].format(name=self.player_name), *triple[1:])))
            if resource in (250, 207, 248) and active:
                break
        return self.b.quest_action_view()['candidate']

    async def begin(self, q, active, resource):
        c = await self.read(q, active, resource)
        self.assertIsNotNone(c)
        self.frames.clear()
        obj = dict(c, request_id=f'write-{self.reads}')
        choice = profile(resource, c['expected']['quests'])['choices'][c['action']]
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/npc/select', dict(epoch=self.b.epoch, request_id='plain',
                npc_key='5:3', expected_resource=resource, revision=c['revision'], choice=choice))
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/quests/action', dict(obj, revision=obj['revision']+1))
        result = await self.b.api_post('/api/quests/action', obj)
        self.assertEqual(result['status'], 'sent' if resource == 268 else 'pending')
        self.assertEqual(result['quest'], q)
        self.assertEqual(await self.b.api_post('/api/quests/action', obj), result)
        self.assertEqual(len(self.frames), 1)
        return obj

    async def test_acceptance_all_three_and_reject_stale_menu(self):
        for q in (140, 141, 142):
            await self.place(q, False, 250)
            self.assertIsNone(await self.read(q, False, 250, True))
            await self.begin(q, False, 250)
            await self.receive(update(1, q))
            await self.receive(dialog(REPLIES[q, 'accept']))
            if q == 142:
                self.assertEqual(self.operation()['status'], 'pending')
                await self.receive(stack(0, 4422))
            self.assertEqual(self.operation()['status'], 'confirmed')
            self.assertFalse(self.aborted)

    async def test_repeated_gather_needs_fresh_menu_and_ten_stops(self):
        await self.place(140, True, 320)
        await self.receive(stack(0, 4421, 8))
        for n in (9, 10):
            obj = await self.begin(140, True, 320)
            await self.receive(stack(0, 4421, n))
            await self.receive(dialog(FRUIT[4421]))
            self.assertEqual(self.operation()['status'], 'confirmed')
            self.assertEqual(await self.b.api_post('/api/quests/action', obj), self.operation())
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/quests/action', dict(obj, request_id='replay'))
            self.assertEqual(len(self.frames), 1)
        self.assertIsNone(await self.read(140, True, 320))
        await self.place(140, True, 250)
        await self.begin(140, True, 250)
        for packet in [b'\x85\x00\x00', stack(0, 876), guild.xp(188614),
                       update(2, 140), dialog(REPLIES[140, 'submit'])]:
            await self.receive(packet)
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertEqual(self.b.world['inventory']['pocket']['0']['item'], 876)
        await self.reenter(2)
        await self.place(140, True, 250)
        await self.receive(stack(0, 4421, 10))
        self.assertIsNone(await self.read(140, True, 250))
        self.assertTrue(self.operation()['prior_session'])

    async def test_stone_send_is_not_progress_reentry_seals_retry_until_refusal(self):
        await self.place(141, True, 268)
        await self.begin(141, True, 268)
        self.assertIsNone(self.operation()['observed'])
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertEqual(self.b.world['quests']['141'], 1)
        await self.reenter(2)
        await self.place(141, True, 268)
        self.assertIsNone(await self.read(141, True, 268))
        await self.place(141, False, 250)
        self.assertIsNone(await self.read(141, False, 250))
        await self.place(141, True, 250)
        await self.begin(141, True, 250)
        await self.receive(dialog(REFUSAL))
        self.assertEqual(self.operation()['status'], 'rejected')
        await self.place(141, True, 268)
        await self.begin(141, True, 268)
        await self.place(141, True, 250)
        await self.begin(141, True, 250)
        for packet in [stack(0, 875), guild.xp(188614), update(2, 141), dialog(REPLIES[141, 'submit'])]:
            await self.receive(packet)
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_box_consumed_and_no_second_delivery_after_reentry(self):
        await self.place(142, True, 311)
        self.assertIsNone(await self.read(142, True, 311))
        await self.receive(stack(2, 4422))
        await self.begin(142, True, 311)
        for packet in [b'\x85\x02\x00', guild.xp(188614), update(2, 142), dialog(REPLIES[142, 'submit'])]:
            await self.receive(packet)
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertFalse(self.b.world['inventory']['pocket'])
        await self.reenter(2)
        await self.place(142, True, 311)
        await self.receive(stack(2, 4422))
        self.assertIsNone(await self.read(142, True, 311))

    async def test_partial_gather_survives_reentry_and_blocks_new_write(self):
        await self.place(140, True, 320)
        await self.begin(140, True, 320)
        await self.receive(stack(0, 4419))
        await self.reenter(2)
        await self.place(140, True, 320)
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertIsNone(await self.read(140, True, 320))

    async def test_fruit_delivery_is_independent_of_guild_and_requires_exact_box(self):
        await self.place(145, False, 206)
        await self.begin(145, False, 206)
        await self.receive(update(1, 145))
        await self.receive(dialog(REPLIES[145, 'accept']))
        self.assertEqual(self.operation()['status'], 'pending')
        await self.receive(stack(0, 4423))
        self.assertEqual(self.operation()['status'], 'confirmed')
        await self.place(145, True, 205)
        await self.begin(145, True, 205)
        for packet in [b'\x85\x00\x00', guild.xp(173614), update(2, 145), dialog(REPLIES[145, 'submit'])]:
            await self.receive(packet)
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertEqual(self.b.world['quests'], {'145': 2})
        self.assertEqual(self.b.world['inventory']['pocket'], {})
        self.assertFalse(self.aborted)
        for item in (4422, 4423):
            with self.assertRaises(ValueError):
                model(205, 'submit', baseline(145, True, stack(0, item, 2)))
        for state in (0, 1, 2, 255):
            for resource, action, active in [(205, 'submit', True), (206, 'accept', False)]:
                before = baseline(145, True, stack(0, 4423)) if active else baseline(145, False)
                before['quests']['146'] = state
                with self.subTest(state=state, action=action), self.assertRaises(ValueError):
                    model(resource, action, before)

    async def test_fruit_delivery_crosses_three_levels_before_absolute_xp(self):
        await self.place(145, True, 205)
        await self.receive(stack(2, 4423))
        self.b.world['player'].update(level=10, free_points=7, experience='4000',
                                      base_experience='3028', next_experience='4402')
        await self.receive(points(4))
        body = await self.begin(145, True, 205)
        self.assertEqual(body['expected']['growth'], dict(free_points=7, skill_points=4, base_experience='3028'))
        await self.receive(bytes((0x85, 2, 0)))
        for n in (1, 2, 3):
            await self.receive(levelup(10+n, 7+n*5))
            self.assertIsNone(self.operation()['observed']['growth']['skill_points'])
            await self.receive(points(4+n))
            self.assertEqual(self.operation()['observed']['growth']['skill_points'], 4+n)
        for packet in (guild.xp(12000), update(2, 145), dialog(REPLIES[145, 'submit'])):
            self.assertEqual(self.operation()['status'], 'pending')
            await self.receive(packet)
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertEqual(self.b.world['player']['level'], 13)
        self.assertEqual(self.b.world['skill_points'], 7)
        self.assertFalse(self.aborted)

    async def test_partial_pet_removal_is_not_retryable_after_reentry(self):
        await self.place(143, True, 248)
        await self.receive(rabbit(4, 61))
        await self.begin(143, True, 248)
        await self.receive(bytes((0x91, 4)))
        await self.reenter(2)
        await self.place(143, True, 248)
        await self.receive(rabbit(4, 61))
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertEqual(self.operation()['observed']['pet']['slot'], 4)
        self.assertIsNone(await self.read(143, True, 248))

    async def test_reward_in_wrong_slot_is_not_confirmation(self):
        await self.place(144, True, 248)
        await self.receive(stack(3, 4436))
        await self.begin(144, True, 248)
        reward = bytearray(rabbit(4, 29))
        struct.pack_into('<HH', reward, 34, 45, 20)
        await self.receive(bytes(reward))
        self.assertEqual(self.operation()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_boy_only_two_silent_acceptances_and_precise_material_costs(self):
        await self.place(132, False, 207)
        # A different class cannot advance the introduction. The old fixture
        # lacks a speaker generation and must now fail before its first send.
        before = list(self.frames)
        with self.assertRaises(ValueError):
            await self.read(132, False, 207)
        self.assertEqual(self.frames, before)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        # Rebind through a complete synthetic 66 entry; never mutate the selected
        # role in a loaded world or bypass character-scoped operation guards.
        data = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        self.b.client.character['type'] = 3
        for raw in data['entry_packets']:
            packet = bytearray.fromhex(raw)
            if packet[0] == 0x66:
                packet[20] = 3
            await self.receive(bytes(packet))
        self.b.world['entities']['5:3'] = dict(key='5:3', id=3, kind=5, resource=207,
                                               cell=list(self.b.latest[0]['cell']))
        self.b.world['player'].update(guild.baseline()['hero'], name=self.player_name)
        await self.receive(b'\x68\0\0')
        await self.place(132, False, 207)
        for q, material, cost, gain in ((132, 4410, 6, 600), (133, 4411, 2, 20000)):
            if q == 133:
                self.assertIsNone(await self.read(q, False, 207))
                self.b.world['player']['level'] = 30
            await self.begin(q, False, 207)
            await self.receive(update(1, q))
            self.assertEqual(self.operation()['status'], 'confirmed')
            self.assertIsNone(self.operation()['observed']['dialog'])
            self.assertIsNone(self.b.dialog_session.pending)
            self.assertIsNone(await self.read(q, True, 207))
            await self.receive(stack(4, material, cost))
            body = await self.begin(q, True, 207)
            xp = int(body['expected']['hero']['experience'])
            for packet in [b'\x85\x04\x00', guild.xp(xp+gain), update(2, q), dialog(REPLIES[q, 'submit'])]:
                await self.receive(packet)
            self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_synthesis_guild_source_and_reward_are_separate_proofs(self):
        await self.place(143, False, 248)
        for q in (143, 144):
            await self.begin(q, False, 248)
            await self.receive(update(1, q))
            await self.receive(dialog(REPLIES[q, 'accept']))
            self.assertEqual(self.operation()['status'], 'confirmed')
            self.assertIsNone(await self.read(q, True, 248))
            await self.receive(rabbit(4, 61) if q == 143 else stack(2, 4436))
            body = await self.begin(q, True, 248)
            if q == 143:
                self.assertEqual(body['expected']['source']['slot'], 4)
                packets = [b'\x91\x04', stack(0, 4435), guild.xp(166214)]
            else:
                reward = bytearray(rabbit(0, 29))
                struct.pack_into('<HH', reward, 34, 45, 20)
                packets = [bytes(reward), guild.xp(174314), b'\x85\x02\x00']
            packets += [update(2, q), dialog(REPLIES[q, 'submit'].format(name=self.player_name))]
            for packet in packets:
                self.assertEqual(self.operation()['status'], 'pending')
                await self.receive(packet)
            self.assertEqual(self.operation()['status'], 'confirmed')
            self.assertEqual(self.operation()['observed']['pet']['resource'], 61 if q == 143 else 29)
            check_pet_history(self, q)
        self.assertNotIn('1:4', self.b.world['pets'])
        self.assertEqual(self.b.world['pets']['1:0']['resource'], 29)
        self.assertFalse(self.aborted)

    async def test_refusal_before_any_delta_does_not_consume_or_resend(self):
        await self.place(143, True, 248)
        await self.receive(rabbit(4, 61))
        body = await self.begin(143, True, 248)
        await self.receive(dialog(REFUSALS[143]))
        self.assertEqual(self.operation()['status'], 'rejected')
        self.assertEqual(await self.b.api_post('/api/quests/action', body), self.operation())
        self.assertEqual(len(self.frames), 1)
        self.assertIn('1:4', self.b.world['pets'])

    async def test_ambiguous_pet_replaced_identity_equipped_or_wrong_removal(self):
        await self.place(143, True, 248)
        raw = bytearray(rabbit(4, 61))
        struct.pack_into('<H', raw, 103, 6)
        await self.receive(bytes(raw))
        self.assertIsNone(await self.read(143, True, 248))
        await self.receive(rabbit(4, 61))
        body = await self.read(143, True, 248)
        await self.receive(rabbit(4, 61))
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/quests/action', dict(body, request_id='replaced'))
        await self.receive(rabbit(5, 61))
        self.assertIsNone(await self.read(143, True, 248))
        await self.receive(b'\x91\x05')
        await self.begin(143, True, 248)
        await self.receive(b'\x91\x13')
        self.assertEqual(self.operation()['status'], 'conflict')
        self.assertTrue(self.aborted)
