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
