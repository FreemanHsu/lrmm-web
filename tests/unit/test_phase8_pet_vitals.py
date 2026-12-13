"""Standalone attack and pet position/attribute tests with synthetic input only."""
import _paths
from copy import deepcopy
import struct
import unittest

import test_attack_after_write as attack
from test_owner_pet_session import FakeBridge, packet, delta


class EntryVitalsTests(unittest.TestCase):
    def test_fresh_entry_reuses_generation_and_keeps_lower_current_and_cap_values(self):
        b = FakeBridge()

        def fresh(values):
            body = bytearray(packet(storage=0, slot=2))
            struct.pack_into('<4H', body, 1 + 62 + 20, *values)
            b.receive(body)
            b.finish()
            return b.world['pets']['0:2']

        old = fresh([90, 60, 100, 80])
        old_motion = b.latest[3]
        b.invalidate_owner_pet_context()
        b.receive(delta(2, 11, 77))
        self.assertEqual(old['stats'][10:14], [90, 60, 100, 80])
        b = FakeBridge()
        b.epoch += 1
        b.entry_generation += 1
        b.reset_owner_pet_entry()
        current = fresh([42, 14, 76, 35])
        self.assertEqual(current['generation'], old['generation'])
        self.assertEqual(current['stats'][10:14], [42, 14, 76, 35])
        self.assertEqual((current['hp'], current['max_hp']), (42, 76))
        b.invalidate_pet_attack_position(2, old['generation'], old_motion)
        self.assertTrue(b.latest[3]['position_valid'])
        origin = deepcopy(current['origin'])
        b.receive(struct.pack('<BB14HB', 0xbc, 2, *([0]*10 + [32, 11, 60, 29]), 2))
        for index, value in enumerate((30, 9, 57, 24), 10):
            b.receive(delta(2, index, value))
        current = b.world['pets']['0:2']
        self.assertTrue(current['stats_current'])
        self.assertEqual(current['stats'][10:14], [30, 9, 57, 24])
        self.assertEqual((current['hp'], current['max_hp']), (30, 57))
        self.assertEqual(current['origin'], origin)


class AttackPositionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = attack.AttackAfterWriteTests.asyncSetUp
    asyncTearDown = attack.AttackAfterWriteTests.asyncTearDown
    obj = attack.AttackAfterWriteTests.obj

    def position(self):
        pet = self.b.world['pets']['0:2']
        return self.b._pet_heal_positions(dict(slot=2, generation=pet['generation']))

    async def move_report(self, x=11, target=11, actor=2):
        await self.b.on_packet(struct.pack('<BBBBBBI', 0x76, (actor << 5) | 5, x, 10, target, 10, 77), 120)

    def revoked(self):
        return [e for e in self.b.events if e['type'] == 'pet_position_uncertain']

    async def test_attack_stales_only_caster_until_its_own_stationary_76(self):
        self.assertEqual(self.position(), [[10, 10], [10, 10]])
        other = deepcopy(self.b.latest[1])
        pets = deepcopy(self.b.world['pets'])
        await self.b.api_post('/api/attack', self.obj(2))
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(len(self.revoked()), 1)
        event = self.revoked()[0]
        self.assertEqual(event['slot'], 3)
        self.assertEqual(event['entry_generation'], self.b.entry_generation)
        self.assertEqual(event['generation'], pets['0:2']['generation'])
        self.assertEqual(event['motion_revision'], self.b.latest[3]['motion_revision'])
        self.assertEqual(self.b.latest[1], other)
        self.assertTrue(self.b.latest[0]['position_valid'])
        self.assertFalse(self.b.latest[3]['position_valid'])
        self.assertTrue(self.b.latest[3]['position_requires_resync'])
        self.assertEqual(self.b.world['pets'], pets)
        await self.b.api_post('/api/stop', dict(epoch=self.b.epoch))
        await self.move_report(actor=0)
        with self.assertRaises(ValueError):
            self.position()
        await self.move_report(target=12)
        with self.assertRaises(ValueError):
            self.position()
        await self.move_report()
        self.assertEqual(self.position(), [[10, 10], [11, 10]])
        self.assertEqual(self.b.latest[3]['position_source'], 'wire_76')
        self.assertEqual(len(self.frames), 2)

    async def test_new_stationary_76_during_drain_wins(self):
        self.hook = self.move_report
        await self.b.api_post('/api/attack', self.obj(2))
        self.assertEqual(self.position(), [[10, 10], [11, 10]])
        self.assertEqual(self.revoked(), [])
        self.assertEqual(len(self.frames), 1)

    async def test_manual_resync_when_only_pet_position_is_unknown(self):
        self.b.world['pickup_pending'] = {}
        await self.b.api_post('/api/attack', self.obj(2))
        await self.b.api_post('/api/stop', dict(epoch=self.b.epoch))
        self.assertTrue(self.b.latest[0]['position_valid'])
        self.assertFalse(self.b.latest[3]['position_valid'])
        self.assertIsNone(self.b.world['combat']['target'])
        request = dict(epoch=self.b.epoch)
        self.assertTrue((await self.b.api_post('/api/resync', request))['resyncing'])
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.phase, 'reconnecting')
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/resync', request)
        self.assertEqual(len(self.frames), 2)

    async def test_death_during_drain_does_not_leave_a_stale_stationary_proof(self):
        async def death():
            await attack.AttackAfterWriteTests.death(self)
        self.hook = death
        await self.b.api_post('/api/attack', self.obj(2))
        self.assertFalse(any(e['type'] == 'attack_requested' for e in self.b.events))
        self.assertEqual(len(self.revoked()), 1)
        with self.assertRaises(ValueError):
            self.position()
        self.assertEqual(len(self.frames), 1)

    async def test_refusal_does_not_invalidate_or_write(self):
        before = deepcopy(self.b.latest)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/attack', dict(self.obj(2), generation=999))
        self.assertEqual(self.b.latest, before)
        self.assertEqual(self.revoked(), [])
        self.assertEqual(self.frames, [])

    async def test_delayed_pre_attack_motion_cannot_restore_position(self):
        deliveries = []
        self.b.task = deliveries.append
        await self.move_report()
        first = self.b.latest[3]
        await self.b.api_post('/api/attack', self.obj(2))
        self.assertIsNot(first, self.b.latest[3])
        self.assertLess(first['motion_revision'], self.b.latest[3]['motion_revision'])
        for task in deliveries:
            await task
        self.assertFalse(any(e['type'] == 'update' and e['slot'] == 3 for e in self.b.events))
        self.assertFalse(self.b.latest[3]['position_valid'])
        self.assertEqual(len(self.frames), 1)
