"""Offline T137: historical entry replay through the actual dispatcher.

Entry bytes are existing non-authentication fixtures. Controls and new-core
records are synthetic test vectors, not new live-server evidence. Only the
transport and map assets are fake; no pet reducer/dispatcher is replaced.
"""
import _paths
import copy
import json
import struct
import unittest
from unittest.mock import patch

import test_standalone
from entry import pet_entry
from test_core_pickup import pet
from test_owner_pet_session import conversion, delta, stats


class OwnerPetDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_standalone.SessionTests.asyncSetUp(self)
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        self.packets = [bytes.fromhex(body) for body in fixture['entry_packets']]
        self.raw_pets = {f'{body[1]}:{body[2]}': body for body in self.packets if body[0] == 0x67}
        self.b.world = None
        self.b.latest = {}
        self.b.loaded = False
        self.b.seen.clear()
        self.b.client.characters = []
        self.b.client.character.update(pets=[{'slot': slot} for slot in range(3)])
        self.b.set_phase('entering')

    async def asyncTearDown(self):
        await test_standalone.SessionTests.asyncTearDown(self)

    async def enter(self):
        for body in self.packets:
            await self.b.on_packet(body, 100)
        self.assertTrue(self.b.ready)
        self.assertEqual(self.sent, [b'\x69'])

    def owner_state(self):
        return copy.deepcopy((self.b.world, self.b.latest, self.b.pending,
                              self.b.owner_pets.snapshot(), vars(self.b.pet_snapshot)))

    async def begin_core(self):
        x, y = self.b.latest[0]['cell']
        await self.b.on_packet(struct.pack('<BHIHBB', 0x70, (1 << 13) | 4, 419, 0, x + 1, y), 200)
        expected = {k: self.b.world['drops']['4'][k]
                    for k in ('id', 'kind', 'resource', 'variant', 'cell', 'generation')}
        self.core_request = {'epoch': self.b.epoch, 'request_id': 'dispatch-core', 'expected': expected}
        result = await self.b.api_post('/api/core/pickup', self.core_request)
        self.assertEqual(result['status'], 'pending')
        self.own_ack = b'\x87' + struct.pack('<HH', (3 << 13) | self.b.world['player']['entity_id'], 4)
        self.new_core = b'\x67' + bytes.fromhex(pet(slot=19)['record_hex'])

    async def test_real_entry_67_records_do_not_release_69_before_inventory_barrier(self):
        for body in self.packets:
            if body[0] == 0x68:
                continue
            await self.b.on_packet(body, 100)
            self.assertFalse(self.b.ready)
            self.assertFalse(self.b.pet_snapshot.complete)
        self.assertEqual(self.sent, [])
        self.assertEqual(set(self.b.latest), {0, 1, 2, 3})
        self.assertEqual(self.b.latest[0]['generation'], 0)
        self.assertEqual(len(self.b.owner_pets.snapshot()['records']), 6)
        generation = self.b.entry_generation
        self.assertGreater(generation, 0)
        self.assertEqual(self.b.world['pet_roster_entry_generation'], generation)
        self.assertEqual([e['entry_generation'] for e in self.b.events if e['type'] == 'owner_pets'],
                         [generation] * 6)
        for key, raw in self.raw_pets.items():
            row = self.b.world['pets'][key]
            self.assertEqual(row['origin']['record_hex'], raw[1:].hex())
            self.assertEqual(row['record_hex'], raw[1:].hex())
            self.assertEqual(row['raw_hash'], pet_entry(raw)['raw_hash'])
        await self.b.on_packet(next(body for body in self.packets if body[0] == 0x68), 101)
        self.assertTrue(self.b.world['pets_snapshot_complete'])
        self.assertTrue(self.b.ready)
        self.assertEqual(self.sent, [b'\x69'])

    async def test_complete_sections_still_require_current_active_motion(self):
        # Fresh67 owns the roster; manager data may precede a recall. Lose a
        # motion for an actually enumerated active pet, not an imagined slot.
        for body in self.packets[:-1]:
            await self.b.on_packet(body, 100)
        motion = self.b.latest.pop(3)
        self.assertIn('0:2', self.b.world['pets'])
        await self.b.on_packet(self.packets[-1], 100)
        self.assertTrue(self.b.pet_snapshot.complete)
        self.assertFalse(self.b.ready)
        self.assertEqual(self.sent, [])
        self.b.latest[3] = motion
        await self.b.on_packet(self.packets[-1], 101)
        self.assertTrue(self.b.ready)
        self.assertEqual(self.sent, [b'\x69'])

    async def test_initial_conflicting_67_and_prebarrier_control_reject_atomically(self):
        await self.b.on_packet(self.packets[0], 100)
        await self.b.on_packet(self.raw_pets['0:2'], 100)
        changed = bytearray(self.raw_pets['0:2'])
        changed[-1] ^= 1
        for body in (changed, b'\x53\x02', b'\x91\x00', b'\x90\x00'):
            before = self.owner_state()
            with self.assertRaises(ValueError):
                await self.b.on_packet(body, 101)
            self.assertEqual(self.owner_state(), before)
        self.assertFalse(self.b.ready)
        self.assertEqual(self.sent, [])

    async def test_53_retired_stats_8e_8f_preserve_origin_and_replace_actor_generation(self):
        await self.enter()
        origin = copy.deepcopy(self.b.world['pets']['0:2']['origin'])
        generation = self.b.latest[3]['generation']
        self.b.latest[3].update(route=[[9, 9]], deadline=999, motion_revision=7)
        self.b.pending = {'id': 8, 'slots': [0, 3], 'targets': [[8, 8], [9, 9]], 'received': [3]}
        with patch('pet_view.pet_entry', side_effect=AssertionError('invented 67')):
            offset = len(self.b.events)
            await self.b.on_packet(b'\x53\x02', 200)
            self.assertNotIn(3, self.b.latest)
            self.assertNotIn('0:2', self.b.world['pets'])
            self.assertEqual(self.b.pending, {'id': 8, 'slots': [0], 'targets': [[8, 8]], 'received': []})
            emitted = self.b.events[offset:]
            # Roster removal must precede the newly available capability update.
            # A later skill-state event must not hide or replace lifecycle data.
            owner_events = [e for e in emitted if e['type'] == 'owner_pets']
            self.assertEqual(len(owner_events), 1)
            event = owner_events[0]
            self.assertEqual(event['entry_generation'], self.b.entry_generation)
            states = [e for e in emitted if e['type'] == 'pet_target_state']
            self.assertEqual(len(states), 1)
            self.assertLess(emitted.index(event), emitted.index(states[0]))
            self.assertFalse(any(c['caster']['slot'] == 2 for c in states[0]['capabilities']['casters']))
            self.assertEqual(event['actors_removed'], [{'slot': 3, 'generation': generation}])
            self.assertEqual(event['pending_cancelled_slots'], [3])
            await self.b.on_packet(delta(value=777), 201)
            self.assertNotIn('0:2', self.b.world['pets'])
            await self.b.on_packet(conversion(0x8e), 202)
            pocket = self.b.world['pets']['1:7']
            self.assertEqual((pocket['origin'], pocket['hp']), (origin, 777))
            self.assertNotIn('record_hex', pocket)
            self.assertNotIn('raw_hash', pocket)
            self.assertEqual(pocket['equipment_durations'], [12, 34, 56])
            self.assertEqual(self.b.owner_pets.snapshot()['retired'], {})
            await self.b.on_packet(conversion(0x8f), 203)
        actor = self.b.latest[3]
        self.assertGreater(actor['generation'], generation)
        self.assertEqual(actor['motion_revision'], 0)
        self.assertIsNone(actor['deadline'])
        self.assertNotIn('route', actor)
        self.assertFalse(actor['position_valid'])  # Other member still awaits a move reply.
        self.assertEqual(actor['position_source'], 'owner_projection')
        self.assertEqual(self.b.world['pets']['0:2']['origin'], origin)
        self.assertFalse(self.b.world['pets']['0:2']['stats_current'])
        self.assertEqual(self.sent, [b'\x69'])

    async def test_bc_bd_change_pet_view_without_rewriting_player_or_actor_motion(self):
        await self.enter()
        actor = self.b.latest[3]
        actor.update(cell=[7, 8], target=[9, 10], budget=4, deadline=900,
                     route=[[8, 9]], motion_revision=8)
        before_actor, before_player = copy.deepcopy(actor), copy.deepcopy(self.b.world['player'])
        origin = copy.deepcopy(self.b.world['pets']['0:2']['origin'])
        for body in (stats(), delta(value=42)):
            await self.b.on_packet(body, 200)
            self.assertIs(self.b.latest[3], actor)
            self.assertEqual(actor, before_actor)
            self.assertEqual(self.b.world['player'], before_player)
            self.assertEqual(self.b.events[-1]['type'], 'owner_pets')
            self.assertEqual(self.b.events[-1]['actors_added'], [])
            self.assertEqual(self.b.events[-1]['actors_removed'], [])
        row = self.b.world['pets']['0:2']
        self.assertEqual((row['hp'], row['synergy']), (42, 255))
        self.assertEqual(row['origin'], origin)
        self.assertEqual(row['record_hex'], origin['record_hex'])
        self.assertTrue(row['stats_current'])
        self.assertEqual(self.sent, [b'\x69'])

    async def test_91_deletes_only_pocket_slot_and_does_not_force_resync(self):
        await self.enter()
        before = copy.deepcopy(self.b.world['pets'])
        actors = copy.deepcopy(self.b.latest)
        await self.b.on_packet(b'\x91\x02', 200)
        self.assertEqual(self.b.world['pets'], {k: v for k, v in before.items() if k != '1:2'})
        self.assertEqual(self.b.latest, actors)
        self.assertTrue(self.b.ready and self.b.world['pets_snapshot_complete'])
        self.assertFalse(self.aborted)
        self.assertEqual(self.sent, [b'\x69'])

    async def test_90_is_notice_not_ack_or_rejection_of_pending_core(self):
        await self.enter()
        await self.begin_core()
        operation = copy.deepcopy(self.b.world['inventory_operation'])
        pets, actors = copy.deepcopy((self.b.world['pets'], self.b.latest))
        start = len(self.b.events)
        await self.b.on_packet(b'\x90\x07', 201)
        self.assertEqual(self.b.world['inventory_operation'], operation)
        self.assertEqual((self.b.world['pets'], self.b.latest), (pets, actors))
        events = list(self.b.events)[start:]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['type'], 'pet_notice')
        self.assertEqual(events[0]['notice']['pocket_slot'], 7)
        self.assertNotIn('request_id', events[0])
        self.assertNotIn('status', events[0])
        self.assertFalse(self.aborted)
        self.assertEqual(self.sent, [b'\x69', b'\x81\x04\0'])

    async def test_phase_latch_ignores_all_buffered_owner_packets_until_new_66(self):
        await self.enter()
        self.b.set_phase('reconnecting')
        self.b.set_phase('online')  # Merely changing phase cannot recreate the entry context.
        before = self.owner_state()
        start = len(self.b.events)
        for body in (self.raw_pets['0:2'], b'\x53\x02', conversion(0x8e),
                     conversion(0x8f), stats(), delta(), b'\x91\x02', b'\x90\x07'):
            await self.b.on_packet(body, 200)
            self.assertEqual(self.owner_state(), before)
        self.assertEqual(len(self.b.events), start)
        self.assertFalse(self.b.ready)
        self.assertFalse(self.b.world['pets_snapshot_complete'])
        await self.b.on_packet(self.packets[0], 300)
        self.assertEqual(self.b.world['pets'], {})
        self.assertEqual(self.b.owner_pets.snapshot()['records'], {})
        await self.b.on_packet(self.raw_pets['0:2'], 301)
        self.assertIn('0:2', self.b.world['pets'])
        self.assertFalse(self.b.ready)

    async def test_each_stale_private_context_ignores_owner_packet(self):
        await self.enter()
        original = (self.b.epoch, self.b.client, self.b.world, self.b.client.zone, self.b.entry_generation)
        for boundary in ('epoch', 'client', 'world', 'zone', 'entry_generation'):
            with self.subTest(boundary=boundary):
                if boundary == 'zone':
                    self.b.client.zone = object()
                elif boundary in ('epoch', 'entry_generation'):
                    setattr(self.b, boundary, getattr(self.b, boundary) + 1)
                elif boundary == 'client':
                    self.b.client = copy.copy(self.b.client)
                else:
                    self.b.world = copy.deepcopy(self.b.world)
                before, start = self.owner_state(), len(self.b.events)
                for body in (self.raw_pets['0:2'], b'\x53\x02', stats(), delta(), b'\x91\x02'):
                    await self.b.on_packet(body, 200)
                    self.assertEqual(self.owner_state(), before)
                self.assertEqual(len(self.b.events), start)
                self.b.epoch, self.b.client, self.b.world, zone, self.b.entry_generation = original
                self.b.client.zone = zone

    async def test_converted_baseline_allows_core_without_fake_67_and_requires_new_raw_record(self):
        await self.enter()
        # A real active record becomes an occupied pocket view with its origin
        # intact. Admission must consume this lifecycle, not serialize a 67.
        with patch('pet_view.pet_entry', side_effect=AssertionError('invented view 67')), \
             patch('core_pickup.pet_entry', side_effect=AssertionError('invented core 67')):
            await self.b.on_packet(b'\x53\x02', 200)
            await self.b.on_packet(conversion(0x8e), 201)
            self.assertNotIn('record_hex', self.b.world['pets']['1:7'])
            await self.begin_core()
            await self.b.on_packet(self.own_ack, 202)
            self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        # Existing full 67 is still not new acquisition evidence.
        await self.b.on_packet(self.raw_pets['1:0'], 203)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        await self.b.on_packet(self.new_core, 204)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'confirmed')
        self.assertEqual(self.b.world['pets']['1:19']['record_hex'], self.new_core[1:].hex())
        self.assertEqual((await self.b.api_post('/api/core/pickup', self.core_request))['status'], 'confirmed')
        self.assertEqual(self.sent, [b'\x69', b'\x81\x04\0'])

    async def test_new_raw_67_needs_own_87_and_pending_91_remains_unconfirmed(self):
        await self.enter()
        await self.begin_core()
        await self.b.on_packet(self.new_core, 201)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        await self.b.on_packet(b'\x91\x02', 202)
        self.assertNotIn('1:2', self.b.world['pets'])
        self.assertIn('1:19', self.b.world['pets'])  # Actual authority is never rolled back.
        self.assertEqual(self.b.world['inventory_operation']['status'], 'unconfirmed')
        self.assertFalse(self.b.ready or self.b.world['pets_snapshot_complete'])
        self.assertTrue(self.aborted)
        await self.b.on_packet(self.own_ack, 203)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'unconfirmed')
        self.assertEqual(self.sent, [b'\x69', b'\x81\x04\0'])

    async def test_core_observer_receives_original_67_only_and_confirms_on_own_87(self):
        await self.enter()
        await self.begin_core()
        operation = self.b.inventory_intent
        with patch.object(operation, 'observe_pet', wraps=operation.observe_pet) as observe:
            await self.b.on_packet(stats(), 201)
            await self.b.on_packet(delta(), 202)
            await self.b.on_packet(b'\x90\x07', 203)
            observe.assert_not_called()
            await self.b.on_packet(self.new_core, 204)
            observe.assert_called_once_with(pet_entry(self.new_core))
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')
        await self.b.on_packet(self.own_ack, 205)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'confirmed')
        self.assertFalse(self.b.world['pickup_pending'])
        self.assertIsNone(self.b.inventory_intent)
        self.assertFalse(self.aborted)
        self.assertEqual(self.sent, [b'\x69', b'\x81\x04\0'])


if __name__ == '__main__':
    unittest.main()
