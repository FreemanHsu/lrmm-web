"""T215 synthetic A4 vectors, real owner reducer/dispatcher; no live evidence."""
import _paths
import copy
import json
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from pet_control import parse_pet_control
from pet_lifecycle import PetLifecycle
from pet_view import PetView
from pet_summon import PetSummon
import test_pet_summon_session
from test_owner_pet_session import packet, conversion, stats


def source(storage=1, slot=19, variant=1, hp=31, mp=17,
           max_hp=401, max_mp=233, equipment_slots=3):
    body = bytearray(packet(storage, slot, equipment_slots=equipment_slots))
    body[31] = variant  # opcode + record30; not sex or record31.
    struct.pack_into('<4H', body, 1 + 62 + 20, hp, mp, max_hp, max_mp)
    return bytes(body)


class PetReviveCodecTests(unittest.TestCase):
    def test_exact_slot_domain_and_independent_values(self):
        for slot in range(20):
            body = bytearray((0xa4, slot))
            event = parse_pet_control(body)
            self.assertEqual(event, {'opcode': 0xa4, 'kind': 'pocket_revived',
                                     'pocket_slot': slot})
            body[1] = 255
            self.assertEqual(event['pocket_slot'], slot)
            event['pocket_slot'] = -1
            self.assertEqual(parse_pet_control(bytes((0xa4, slot)))['pocket_slot'], slot)

    def test_wrong_length_type_and_every_invalid_slot(self):
        invalid = [None, True, 164, 'a400', [164, 0], (164, 0),
                   memoryview(b'\xa4\0'), b'', b'\xa4']
        invalid += [b'\xa4\0' + bytes(n) for n in (1, 2, 3, 13, 29, 120)]
        invalid += [bytes((0xa4, slot)) for slot in range(20, 256)]
        for body in invalid:
            with self.subTest(body=body), self.assertRaises(ValueError):
                parse_pet_control(body)


class PetReviveLifecycleTests(unittest.TestCase):
    def test_only_proven_fields_change_without_origin_or_generation_replacement(self):
        for hp, mp, max_hp, max_mp in ((0, 0, 401, 233), (31, 17, 401, 233),
                                      (65535, 65535, 0, 65535), (401, 233, 401, 233)):
            lifecycle = PetLifecycle(7)
            lifecycle.apply(source(hp=hp, mp=mp, max_hp=max_hp, max_mp=max_mp), 7, 1)
            before = lifecycle.snapshot()
            with patch('pet_view.pet_entry', side_effect=AssertionError('invented 67')):
                self.assertIsNone(lifecycle.apply(b'\xa4\x13', 7, 2))
            after = lifecycle.snapshot()
            expected = copy.deepcopy(before)
            expected.update(revision=2, last_sequence=2)
            projection = expected['records']['1:19']['projection']
            projection.update(revision=1, provenance='revive')
            projection['view'].update(variant=0, hp=max_hp)
            projection['view']['stats'][10:12] = [max_hp, max_mp]
            self.assertEqual(after, expected)
            self.assertEqual(before['records']['1:19']['projection']['view']['variant'], 1)
            after['records']['1:19']['projection']['view']['stats'][10] = 12345
            self.assertEqual(lifecycle.snapshot(), expected)

    def test_no_source_active_only_retired_and_other_variants_reject_atomically(self):
        for initial in (None, source(storage=0, slot=0),
                        *(source(slot=0, variant=v) for v in (0, 2, 255))):
            lifecycle = PetLifecycle(7)
            if initial is not None:
                lifecycle.apply(initial, 7, 1)
            before = lifecycle.snapshot()
            with self.assertRaises(ValueError):
                lifecycle.apply(b'\xa4\0', 7, 2)
            self.assertEqual(lifecycle.snapshot(), before)
        lifecycle = PetLifecycle(7)
        lifecycle.apply(source(storage=0, slot=0), 7, 1)
        lifecycle.apply(b'\x53\0', 7, 2)
        before = lifecycle.snapshot()
        with self.assertRaises(ValueError):
            lifecycle.apply(b'\xa4\0', 7, 3)
        self.assertEqual(lifecycle.snapshot(), before)
        with self.assertRaises(ValueError):
            PetView(source(storage=0, slot=0)).revived()

    def test_duplicate_new_sequence_rejects_but_old_epoch_or_sequence_is_ignored(self):
        lifecycle = PetLifecycle(7)
        lifecycle.apply(source(), 7, 10)
        lifecycle.apply(b'\xa4\x13', 7, 11)
        before = lifecycle.snapshot()
        for epoch, sequence in ((7, 10), (7, 11), (8, 12)):
            lifecycle.apply(b'\xa4\x13', epoch, sequence)
            self.assertEqual(lifecycle.snapshot(), before)
        for body in (b'\xa4\x13', b'\xa4', b'\xa4\x13\0', b'\xa4\x14'):
            with self.assertRaises(ValueError):
                lifecycle.apply(body, 7, 12)
            self.assertEqual(lifecycle.snapshot(), before)

    def test_new_same_bytes_67_is_new_generation_and_a4_targets_current_source(self):
        lifecycle = PetLifecycle(7)
        body = source()
        lifecycle.apply(body, 7, 1)
        first = lifecycle.snapshot()['records']['1:19']
        lifecycle.apply(b'\xa4\x13', 7, 2)
        lifecycle.apply(body, 7, 3)
        replacement = lifecycle.snapshot()['records']['1:19']
        self.assertGreater(replacement['generation'], first['generation'])
        self.assertEqual(replacement['projection']['origin'], first['projection']['origin'])
        lifecycle.apply(b'\xa4\x13', 7, 4)
        current = lifecycle.snapshot()['records']['1:19']
        self.assertEqual(current['generation'], replacement['generation'])
        self.assertEqual(current['projection']['view']['variant'], 0)
        # No wire generation/serial exists: this is current-source reduction,
        # not proof of attribution to a historical revival request.

    def test_removed_or_converted_pocket_source_cannot_be_revived(self):
        for movement in (b'\x91\x13', conversion(0x8f, pocket=19)):
            lifecycle = PetLifecycle(7)
            lifecycle.apply(source(), 7, 1)
            lifecycle.apply(movement, 7, 2)
            before = lifecycle.snapshot()
            with self.assertRaises(ValueError):
                lifecycle.apply(b'\xa4\x13', 7, 3)
            self.assertEqual(lifecycle.snapshot(), before)

    def test_converted_source_preserves_stats_barrier_origin_and_updates_status_alias(self):
        lifecycle = PetLifecycle(7)
        lifecycle.apply(source(storage=0, slot=2), 7, 1)
        lifecycle.observe_state(2, 1, 7, 2)
        lifecycle.apply(b'\x53\x02', 7, 3)
        lifecycle.apply(conversion(0x8e, active=2, pocket=19), 7, 4)
        before = lifecycle.snapshot()['records']['1:19']
        lifecycle.apply(b'\xa4\x13', 7, 5)
        after = lifecycle.snapshot()['records']['1:19']
        self.assertFalse(after['projection']['stats_current'])
        self.assertEqual(after['projection']['view']['status'], 0)
        self.assertEqual(after['projection']['origin'], before['projection']['origin'])
        self.assertEqual(after['generation'], before['generation'])
        self.assertEqual(after['projection']['view']['stats'][10:14], [401, 233, 401, 233])

    def test_revival_changes_state_without_inventing_positive_hp_or_expanding_capacity(self):
        for equipment_slots, max_hp in ((0, 401), (1, 401), (2, 401), (3, 0), (3, 401), (4, 401)):
            lifecycle = PetLifecycle(7)
            lifecycle.apply(source(equipment_slots=equipment_slots, max_hp=max_hp), 7, 1)
            with self.assertRaises(ValueError):
                PetSummon('before', 19, 2, lifecycle)
            lifecycle.apply(b'\xa4\x13', 7, 2)
            self.assertEqual(lifecycle.snapshot()['records']['1:19']['projection']['view']['hp'], max_hp)
            # T675: original summon uses state, not a positive-HP requirement.
            if 0 <= equipment_slots <= 3:
                self.assertEqual(PetSummon('after', 19, 2, lifecycle).payload, b'\x8d\x13\x02')
            else:
                with self.assertRaises(ValueError):
                    PetSummon('after', 19, 2, lifecycle)


class PetReviveDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_pet_summon_session.PetSummonSessionTests.asyncSetUp(self)

    async def asyncTearDown(self):
        await test_pet_summon_session.PetSummonSessionTests.asyncTearDown(self)

    def owner_state(self):
        return copy.deepcopy((self.b.world, self.b.latest, self.b.pending,
                              self.b.owner_pets.snapshot(), vars(self.b.pet_snapshot),
                              list(self.b.events)))

    async def test_ordinary_death_recall_revive_can_summon_once_then_requires_bc(self):
        await self.b.on_packet(source(storage=0, slot=2, variant=0), 201)
        origin = copy.deepcopy(self.b.world['pets']['0:2']['origin'])
        identity = (2 << 13) | self.b.world['player']['entity_id']
        await self.b.on_packet(struct.pack('<BHB7B', 0x6e, identity, 1, *([0] * 7)), 202)
        dead = self.b.world['pets']['0:2']
        self.assertEqual((dead['variant'], dead['status'], dead['hp']), (1, 1, 0))
        await self.b.on_packet(b'\x53\x02', 203)
        await self.b.on_packet(conversion(0x8e, pocket=18), 204)
        recalled = copy.deepcopy(self.b.world['pets']['1:18'])
        request = {**self.obj, 'pocket_slot': 18, 'expected_source': recalled}
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/pets/summon', request)
        self.assertEqual(self.frames, [])
        await self.b.on_packet(b'\xa4\x12', 205)
        revived = copy.deepcopy(self.b.world['pets']['1:18'])
        self.assertEqual((revived['variant'], revived['status'], revived['hp']), (0, 0, 401))
        self.assertEqual(revived['generation'], recalled['generation'])
        self.assertEqual(revived['origin'], origin)
        self.assertFalse(revived['stats_current'])
        self.assertNotIn('record_hex', revived)  # Still the original active record.
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/pets/summon', request)  # Old selected projection.
        request['expected_source'] = revived
        self.assertEqual((await self.b.api_post('/api/pets/summon', request))['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        await self.b.on_packet(conversion(0x8f, pocket=18), 206)
        self.assertEqual(self.b.world['pet_operation']['status'], 'pending')
        await self.b.on_packet(stats(), 207)
        self.assertEqual(self.b.world['pet_operation']['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.world['pets']['0:2']['status'], 0)
        self.assertFalse(self.aborted)

    async def test_public_state_and_owner_sse_preserve_origin_without_actor_or_send(self):
        await self.b.on_packet(source(), 201)
        before = copy.deepcopy(self.b.world['pets']['1:19'])
        motion = copy.deepcopy(self.b.latest)
        snapshot = copy.deepcopy(vars(self.b.pet_snapshot))
        count = len(self.b.events)
        with patch('pet_view.pet_entry', side_effect=AssertionError('invented 67')):
            await self.b.on_packet(b'\xa4\x13', 202)
        row = self.b.state()['world']['pets']['1:19']
        self.assertEqual((row['variant'], row['hp'], row['stats'][11]), (0, 401, 233))
        for field in ('generation', 'origin', 'record_hex', 'raw_hash', 'stats_current'):
            self.assertEqual(row[field], before[field])
        self.assertEqual(row['projection_revision'], before['projection_revision'] + 1)
        self.assertEqual(row['provenance'], 'revive')
        self.assertEqual(self.b.latest, motion)
        self.assertEqual(vars(self.b.pet_snapshot), snapshot)
        events = list(self.b.events)[count:]
        self.assertEqual([event['type'] for event in events], ['owner_pets'])
        event = events[0]
        self.assertEqual(event['pets'], self.b.world['pets'])
        for field in ('actors_added', 'actors_removed', 'pending_cancelled_slots'):
            self.assertEqual(event[field], [])
        event['pets']['1:19']['stats'][10] = 1
        self.assertEqual(row['stats'][10], 401)
        self.assertEqual(self.frames, [])
        self.assertFalse(self.aborted)
        self.assertIsNone(self.b.world['pet_operation'])

    async def test_invalid_missing_non1_duplicate_and_prebarrier_are_atomic(self):
        await self.b.on_packet(source(), 201)
        for body in (b'\xa4', b'\xa4\x13\0', b'\xa4\x14', b'\xa4\0'):
            before = self.owner_state()
            with self.assertRaises(ValueError):
                await self.b.on_packet(body, 202)
            self.assertEqual(self.owner_state(), before)
        self.b.pet_snapshot.complete = False
        before = self.owner_state()
        with self.assertRaises(ValueError):
            await self.b.on_packet(b'\xa4\x13', 203)
        self.assertEqual(self.owner_state(), before)
        self.b.pet_snapshot.complete = True
        await self.b.on_packet(b'\xa4\x13', 204)
        before = self.owner_state()
        with self.assertRaises(ValueError):
            await self.b.on_packet(b'\xa4\x13', 205)
        self.assertEqual(self.owner_state(), before)
        self.assertEqual(self.frames, [])

    async def test_every_owner_context_coordinate_and_nononline_latch_isolates_a4(self):
        await self.b.on_packet(source(), 201)
        for coordinate in ('epoch', 'entry_generation', 'client', 'world', 'zone', 'context'):
            saved = (self.b.epoch, self.b.entry_generation, self.b.client,
                     self.b.world, self.b.client.zone, self.b.owner_pet_context)
            if coordinate == 'epoch': self.b.epoch += 1
            elif coordinate == 'entry_generation': self.b.entry_generation += 1
            elif coordinate == 'client': self.b.client = SimpleNamespace(zone=saved[4])
            elif coordinate == 'world': self.b.world = copy.deepcopy(self.b.world)
            elif coordinate == 'zone': self.b.client.zone = object()
            else: self.b.invalidate_owner_pet_context()
            before = self.owner_state()
            await self.b.on_packet(b'\xa4\x13', 202)
            self.assertEqual(self.owner_state(), before, coordinate)
            (self.b.epoch, self.b.entry_generation, self.b.client,
             self.b.world, zone, self.b.owner_pet_context) = saved
            self.b.client.zone = zone
        self.b.set_phase('offline')
        before = self.owner_state()
        await self.b.on_packet(b'\xa4\x13', 203)
        self.assertEqual(self.owner_state(), before)
        self.assertEqual(self.frames, [])

    async def test_fresh_entry_requires_its_own_source_and_barrier(self):
        await self.b.on_packet(source(), 201)
        previous = self.b.owner_pets
        previous_state = previous.snapshot()
        self.b.set_phase('offline')
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        bodies = [bytes.fromhex(body) for body in fixture['entry_packets']]
        await self.b.on_packet(next(body for body in bodies if body[0] == 0x66), 202)
        self.assertEqual(self.b.world['pets'], {})
        self.assertIsNot(self.b.owner_pets, previous)
        await self.b.on_packet(source(max_hp=111), 203)
        before = self.owner_state()
        with self.assertRaises(ValueError):
            await self.b.on_packet(b'\xa4\x13', 204)
        self.assertEqual(self.owner_state(), before)
        for body in bodies:
            if body[0] not in (0x66, 0x67):
                await self.b.on_packet(body, 205)
        self.assertTrue(self.b.ready)
        self.assertTrue(self.b.pet_snapshot.complete)
        frames = list(self.frames)
        await self.b.on_packet(b'\xa4\x13', 206)
        self.assertEqual(self.b.world['pets']['1:19']['variant'], 0)
        self.assertEqual(self.b.world['pets']['1:19']['hp'], 111)
        self.assertEqual(self.b.owner_pets.snapshot()['epoch'], self.b.epoch)
        self.assertEqual(previous.snapshot(), previous_state)
        self.assertEqual(self.frames, frames)

    async def test_a4_does_not_confirm_summon_before_or_after_conversion(self):
        await self.b.on_packet(source(slot=17), 201)
        await self.b.on_packet(source(slot=18), 202)
        result = await self.b.api_post('/api/pets/summon', self.obj)
        self.assertEqual(result['status'], 'pending')
        await self.b.on_packet(b'\xa4\x11', 203)
        self.assertEqual(self.b.world['pet_operation']['status'], 'pending')
        await self.b.on_packet(conversion(0x8f, pocket=19), 204)
        await self.b.on_packet(b'\xa4\x12', 205)
        self.assertEqual(self.b.world['pet_operation']['status'], 'pending')
        self.assertFalse(self.b.world['pets']['0:2']['stats_current'])
        await self.b.on_packet(stats(), 206)
        self.assertEqual(self.b.world['pet_operation']['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(self.aborted)


if __name__ == '__main__':
    unittest.main()
