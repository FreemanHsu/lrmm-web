"""Synthetic observer and attacker views, using the real offline packet reducer."""
import _paths
import struct
import unittest
import test_subset_move_session as fixture
from test_ordinary_pickup_session import Host, delta, drop, row
from bridge import AttackTargetRejected


def strike(actor, target=27, damage=9):
    return struct.pack('<BHBHH', 0x7b, (actor << 13) | (4 << 10) | target, 0, damage, 0)


def broadcast(source, target):
    return struct.pack('<BHHBHH', 0x7c, source, target, 0, 9, 0)


class CombatTests(unittest.IsolatedAsyncioTestCase):
    asyncTearDown = fixture.SubsetMoveSessionTests.asyncTearDown

    async def asyncSetUp(self):
        await fixture.SubsetMoveSessionTests.asyncSetUp(self)
        self.world = self.b.world
        self.world['entities'] = {}
        self.world['entity_generation'] = 0
        self.monster = await self.spawn(27)

    async def spawn(self, number):
        body = struct.pack('<BHHB2BH5xHHB', 0x6b, (4 << 13) | (number << 3),
                           (89 << 5) | 5, 0, 10, 10, 5, 100, 100, 0)
        await self.b.on_packet(body, 20)
        return self.world['entities']['4:' + str(number)]

    def request(self, target, actor=3):
        obj = dict(epoch=self.b.epoch, target=target['key'], actor=actor,
                   expected_target={key: target[key] for key in ('entry_generation', 'resource')})
        if actor != 3:
            obj['generation'] = self.world['pets']['0:' + str(actor)]['generation']
        return self.b.api_post('/api/attack', obj)

    async def remove(self):
        await self.b.on_packet(struct.pack('<BH', 0x6d, (4 << 13) | (27 << 3)), 40)

    async def test_counter_requires_complete_matching_owner_and_monster(self):
        from gameplay import counter_context
        from skill_effects import SelfSkillEffects
        actor = self.world['player']['entity_id']
        epoch = self.b.epoch
        active = dict(epoch=epoch,entity=actor,active=((3,3),),complete=True)
        event = dict(source=f'3:{actor}',target='4:27',opcode=123,damage=8,flags=5,extra=0,
                     target_entry_generation=self.monster['entry_generation'])
        def context(state=active, entry=5, **changed):
            return counter_context(dict(event,**changed), self.world, epoch, entry,
                                   SelfSkillEffects(**state))
        self.assertEqual(context(), dict(entry_generation=5))
        for change in (dict(complete=False),dict(active=((3,1),)),dict(active=((1,3),)),
                       dict(epoch=epoch+1),dict(entity=actor+1)):
            self.assertIsNone(context(dict(active,**change)))
        for change in (dict(entry=False),dict(target_entry_generation=True),dict(flags=True),
                       dict(target_entry_generation=99),dict(target='4:29'),dict(source_unresolved=True),
                       dict(received_after_death=True),dict(damage=True),dict(extra=False),dict(flags=257)):
            self.assertIsNone(context(**change))
        self.world['player']['hp'] = 0
        self.assertIsNone(context())

    async def test_counter_overlap_is_only_a_current_private_observation(self):
        b = self.b
        b.entry_generation = 9
        player = self.world['player']
        player['effects'] = []
        actor = player['entity_id']
        b.reset_skill_effect_entry()
        def effect(action):
            return struct.pack('<BBHBBBB', 0x45, 3, actor, action, 1, 3, 3)
        def result(flags=1, damage=2, extra=0, source=3):
            return struct.pack('<BHBHH', 0x7b, (source<<13)|(4<<10)|27, flags, damage, extra)
        async def received(packet, expected=None):
            await b.on_packet(packet, 35)
            last = self.world['combat']['events'][-1]
            self.assertEqual(last.get('counter_context'), expected)
        await received(result())
        await b.on_packet(effect(0), 35)
        for packet in (result(0), result(2), result(3), result(damage=0), result(extra=3),
                       result(source=1), broadcast(3<<13|actor,4<<13|27)):
            await received(packet)
        hp = self.monster['hp']
        for flags in (1,5,253):
            await received(result(flags), dict(entry_generation=9))
        self.assertEqual(self.monster['hp'], hp-6)
        await b.on_packet(effect(1), 35)
        await received(result())
        await b.on_packet(effect(0), 35)
        await self.remove()
        await self.spawn(27)
        await received(result())
        self.assertFalse(self.frames)
        self.assertIsNone(self.world['combat']['target'])

    async def test_owner_miss_before_during_after_evasion(self):
        b = self.b
        b.entry_generation = 9
        player = self.world['player']
        player['effects'] = []
        b.reset_skill_effect_entry()
        actor = player['entity_id']
        packet = struct.pack('<BHHBHH', 0x7c, 4 << 13 | 27, 3 << 13 | actor, 0, 0, 0)
        effect = lambda action: struct.pack('<BBHBBBB', 0x45, 3, actor, action, 1, 1, 1)
        hp = player['hp']
        events = self.world['combat']
        for at, active in enumerate((False, True, False)):
            if at:
                await b.on_packet(effect(at-1), 30 + 2*at)
            await b.on_packet(packet, 31 + 2*at)
            self.assertEqual(events['events'][-1].get('incoming_miss'),
                             dict(entry_generation=9, evasion_observed=active))
        self.assertTrue(events['events'][1]['incoming_miss']['evasion_observed'])
        self.assertEqual(player['hp'], hp)
        self.assertIsNone(events['target'])
        self.assertFalse(self.frames)

    async def test_zero_damage_is_not_sufficient_and_reappearance_is_ambiguous(self):
        self.b.entry_generation = 11
        actor = self.world['player']['entity_id']
        def packet(target=actor, flags=0, damage=0, extra=0):
            return struct.pack('<BHHBHH', 0x7c, 4 << 13 | 27, 3 << 13 | target, flags, damage, extra)
        async def omitted(body):
            await self.b.on_packet(body, 32)
            self.assertNotIn('incoming_miss', self.world['combat']['events'][-1])
        for p in (packet(target=actor+1), packet(flags=1), packet(damage=1), packet(extra=1), strike(3, damage=0)):
            await omitted(p)
        await self.remove()
        await omitted(packet())
        await self.spawn(27)
        await omitted(packet())
        self.assertFalse(self.frames)

    async def test_miss_requires_current_complete_owner_context_to_mention_evasion(self):
        from gameplay import incoming_miss
        from skill_effects import SelfSkillEffects

        epoch, entry = self.b.epoch, 10
        actor = self.world['player']['entity_id']
        event = dict(opcode=124, source='4:27', source_entry_generation=self.monster['entry_generation'],
                     target=f'3:{actor}', flags=0, damage=0, extra=0)
        current = dict(epoch=epoch, entity=actor, active=((1, 1),), complete=True)
        for changed in [dict(epoch=epoch+1), dict(entity=actor+1), dict(complete=False),
                        dict(active=((1, 6),)), dict(active=((6, 1),))]:
            state = SelfSkillEffects(**{**current, **changed})
            self.assertFalse(incoming_miss(event, self.world, epoch, entry, state)['evasion_observed'])
        state = SelfSkillEffects(**current)
        for changed in [dict(flags=False), dict(extra=None), dict(received_after_death=True),
                        dict(source_entry_generation=True), dict(source_entry_generation=99)]:
            self.assertIsNone(incoming_miss(dict(event, **changed), self.world, epoch, entry, state))
        self.world['player']['hp'] = 0
        self.assertFalse(incoming_miss(event, self.world, epoch, entry, state)['evasion_observed'])

    async def test_stop_switch_and_late_hit_do_not_rearm_or_retarget(self):
        other = await self.spawn(28)
        await self.request(self.monster)
        await self.b.api_post('/api/stop', dict(epoch=self.b.epoch))
        await self.b.on_packet(strike(3), 31)
        self.assertIsNone(self.world['combat']['target'])
        await self.request(other)
        await self.b.on_packet(strike(3), 32)
        self.assertEqual(self.monster['hp'], 82)
        self.assertEqual(other['hp'], 100)
        self.assertEqual(self.world['combat']['target'], '4:28')
        self.assertEqual(len(self.frames), 3)

    async def test_dead_removed_reborn_requires_fresh_actor_specific_attack(self):
        await self.request(self.monster, 0)
        death = struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 1, 10, 10)
        await self.b.on_packet(death, 31)
        await self.b.on_packet(death, 32)
        self.assertEqual(self.monster['hp'], 0)
        self.assertIsNone(self.world['combat']['target'])
        await self.remove()
        await self.b.on_packet(strike(0), 41)
        self.assertTrue(self.world['combat']['events'][-1]['target_unresolved'])
        current = await self.spawn(27)
        self.assertGreater(current['entry_generation'], self.monster['entry_generation'])
        with self.assertRaises(AttackTargetRejected):
            await self.request(self.monster, 0)
        await self.b.on_packet(strike(0), 42)
        self.assertEqual(current['hp'], 100)
        self.assertIsNone(self.world['combat']['target'])
        await self.request(current)
        requested = [e for e in self.b.events if e['type'] == 'attack_requested']
        self.assertEqual(requested[-1]['target_entry_generation'], current['entry_generation'])
        await self.b.on_packet(strike(0), 43)
        self.assertEqual(current['hp'], 100)
        await self.b.on_packet(strike(3), 44)
        self.assertEqual(current['hp'], 91)
        self.assertEqual(len(self.frames), 2)

    async def test_death_before_tail_hit_keeps_name_without_second_hp_projection(self):
        death = struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 1, 10, 10)
        observer_hit = broadcast((3 << 13) | 22, (4 << 13) | 27)
        await self.b.on_packet(strike(3, damage=55), 30)
        await self.b.on_packet(death, 31)
        for packet in (strike(3, damage=60), observer_hit):
            start = len(self.b.events)
            await self.b.on_packet(packet, 32)
            tail = self.b.events[start:]
            self.assertEqual([e['type'] for e in tail if e['type'] in ('combat','entity','entity_state')], ['combat'])
            event = self.world['combat']['events'][-1]
            self.assertTrue(event['received_after_death'])
            self.assertEqual(event['target_entry_generation'], self.monster['entry_generation'])
            self.assertNotIn('target_unresolved', event)
            self.assertEqual(self.monster['hp'], 0)
        await self.remove()
        current = await self.spawn(27)
        await self.request(current)
        await self.b.on_packet(death, 42)
        await self.b.on_packet(strike(3, damage=64), 43)
        event = self.world['combat']['events'][-1]
        self.assertTrue(event['received_after_death'])
        self.assertEqual(event['target_entry_generation'], current['entry_generation'])
        self.assertEqual(current['hp'], 0)
        self.assertIsNone(self.world['combat']['target'])
        for packet in (strike(0), observer_hit):
            await self.b.on_packet(packet, 44)
            event = self.world['combat']['events'][-1]
            self.assertTrue(event['target_unresolved'])
            self.assertNotIn('received_after_death', event)
        await self.remove()
        await self.b.on_packet(strike(3), 45)
        event = self.world['combat']['events'][-1]
        self.assertTrue(event['target_unresolved'])
        self.assertNotIn('received_after_death', event)

    async def test_returning_alive_and_motion_preserve_explicit_new_target(self):
        await self.remove()
        current = await self.spawn(27)
        await self.request(current, 0)
        motion = struct.pack('<BHB4BI', 0x78, (4 << 13) | 27, 5, 10, 10, 11, 10, 40)
        await self.b.on_packet(motion, 42)
        await self.b.on_packet(strike(0), 43)
        self.assertEqual(current['hp'], 91)
        self.assertEqual(self.world['combat']['events'][-1]['target_entry_generation'],
                         current['entry_generation'])

    async def test_observer_distinguishes_pet_hero_and_retired_monster(self):
        for kind in (0, 3):
            await self.b.on_packet(broadcast((kind << 13) | 22, (4 << 13) | 27), 31)
        self.assertEqual([e['source'] for e in self.world['combat']['events']], ['0:22','3:22'])
        self.assertEqual(self.monster['hp'], 82)
        await self.remove()
        current = await self.spawn(27)
        await self.b.on_packet(broadcast((0 << 13) | 22, (4 << 13) | 27), 42)
        self.assertTrue(self.world['combat']['events'][-1]['target_unresolved'])
        await self.b.on_packet(broadcast((4 << 13) | 27, (3 << 13) | 17), 43)
        self.assertTrue(self.world['combat']['events'][-1]['source_unresolved'])
        self.assertEqual(current['hp'], 100)
        self.assertEqual(self.frames, [])
        self.assertNotIn('_combat_entries', self.world)


class CompetingPickupTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_broadcast_two_observers_only_private_inventory_delta_confirms(self):
        for winner, other in ((22, 23), (23, 22)):
            with self.subTest(winner=winner):
                sessions = {actor: Host() for actor in (22, 23)}
                for actor, session in sessions.items():
                    session.world['player']['entity_id'] = actor
                    await session.pickup_item(dict(epoch=1, request_id=f'pickup-{actor}', expected=drop()))
                    for timer in session.timers:
                        self.addCleanup(timer.close)
                loser = sessions[other]
                loser.apply(bytes([0x86]))
                self.assertIn('7', loser.world['drops'])
                broadcast = struct.pack('<BHH', 0x87, (3 << 13) | winner, 7)
                for session in sessions.values():
                    session.apply(broadcast)
                    self.assertNotIn('7', session.world['drops'])
                    self.assertEqual(session.world['inventory']['pocket'], {})
                self.assertEqual(loser.world['inventory_operation']['status'], 'rejected')
                self.assertEqual(sessions[winner].world['inventory_operation']['status'], 'pending')
                sessions[winner].apply(delta(row()))
                self.assertEqual(sessions[winner].world['inventory_operation']['status'], 'confirmed')
                self.assertEqual(loser.world['inventory']['pocket'], {})
                self.assertEqual(sessions[winner].world['inventory']['pocket'], {'4': row()})
                for session in sessions.values():
                    self.assertEqual(len(session.client.sent), 1)
                    self.assertEqual(session.recoveries, 0)
