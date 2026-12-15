"""Synthetic offline fake Bridge; real entry/control codecs and lifecycle.

These bytes are constructed test vectors, not observed game-server evidence.
"""
import _paths
import copy
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core_pickup import CorePickup
from entry import pet_entry
from owner_pet_session import OwnerPetSession
from owner_move_plan import build_owner_move_plan
from pet_snapshot import PetSnapshot


def packet(storage=1, slot=7, marker=0, equipment_slots=3, budget=37):
    record = bytearray(120)
    record[:2] = bytes((storage, slot))
    struct.pack_into('<H', record, 2, 543)
    record[4:8] = b'pet\0'
    record[31] = marker
    record[61] = budget
    struct.pack_into('<14H', record, 62, *range(100, 114))
    record[100:102] = bytes((231, equipment_slots))
    return b'\x67' + record


def conversion(opcode, active=2, pocket=7):
    first, second = (active, pocket) if opcode == 0x8e else (pocket, active)
    return struct.pack('<BBB3I', opcode, first, second, 12, 34, 56)


def stats(active=2):
    return struct.pack('<BB14HB', 0xbc, active, *range(200, 214), 255)


def delta(active=2, index=10, value=42):
    return struct.pack('<BBBH', 0xbd, active, index, value)


class FakeBridge(OwnerPetSession):
    def __init__(self):
        self.epoch = 7
        self.entry_generation = 11
        self.client = SimpleNamespace(zone=object())
        self.world = {'player': {'cell': [1, 2]}, 'pets': {},
                      'clock': {'server_tick': 777},
                      'combat': {'target': None, 'events': []}}
        self.latest = {0: {'slot': 0, 'cell': [1, 2], 'target': [1, 2],
                           'budget': 5, 'deadline': 777, 'position_valid': True}}
        self.pending = None
        self.loaded = False
        self.phase = 'entering'
        self.motion_proof = True
        self.motion_attack_tainted = False
        self.skill_rx_seq = 0
        self.pet_snapshot = PetSnapshot()
        self.events = []
        self.init_owner_pet_session()
        self.reset_owner_pet_entry()

    def emit(self, kind, **data):
        # Deliberately retain references, as a real event queue can do.
        self.events.append({'type': kind, 'epoch': self.epoch, **data})

    def receive(self, body):
        self.skill_rx_seq += 1
        return self.observe_owner_pet(body, 1234)

    def finish(self):
        self.pet_snapshot.finish()
        self.loaded = True
        self.phase = 'online'

    def state(self):
        return copy.deepcopy({'world': self.world, 'latest': self.latest,
                              'pending': self.pending, 'events': self.events,
                              'snapshot': vars(self.pet_snapshot),
                              'lifecycle': self.owner_pets.snapshot()})


class OwnerPetSessionTests(unittest.TestCase):
    def setUp(self):
        self.bridge = FakeBridge()

    def assert_rejected_atomically(self, body, bridge=None):
        bridge = bridge or self.bridge
        before = bridge.state()
        lifecycle, snapshot = bridge.owner_pets, bridge.pet_snapshot
        with self.assertRaises(ValueError):
            bridge.receive(body)
        self.assertEqual(bridge.state(), before)
        self.assertIs(bridge.owner_pets, lifecycle)
        self.assertIs(bridge.pet_snapshot, snapshot)

    def summon(self):
        self.bridge.receive(packet())
        self.bridge.finish()
        self.bridge.receive(conversion(0x8f))

    def test_entry_reset_sets_player_generation_and_private_context(self):
        b = self.bridge
        self.assertEqual(b.latest[0]['generation'], 0)
        self.assertEqual(b.world['pet_roster_revision'], 0)
        self.assertEqual(b.world['pet_roster_entry_generation'], 11)
        self.assertEqual(b.owner_pets.snapshot()['epoch'], b.epoch)
        self.assertIs(b.owner_pet_context[1], b.client)
        self.assertIs(b.owner_pet_context[2], b.world)
        self.assertIs(b.owner_pet_context[3], b.client.zone)
        b.receive(packet())
        b.epoch += 1
        b.entry_generation += 1
        b.latest = {0: b.latest[0]}
        b.pet_snapshot = PetSnapshot()
        b.reset_owner_pet_entry()
        self.assertEqual(b.world['pets'], {})
        self.assertEqual(b.owner_pets.snapshot()['revision'], 0)
        b.receive(packet())
        self.assertEqual(b.world['pet_roster_entry_generation'], 12)
        self.assertEqual([e['entry_generation'] for e in b.events], [11, 12])

    def test_each_old_context_and_strict_integer_alias_ignores_even_malformed_body(self):
        mutations = (
            lambda b: setattr(b, 'epoch', 8),
            lambda b: setattr(b, 'epoch', 7.0),
            lambda b: setattr(b, 'client', SimpleNamespace(zone=b.client.zone)),
            lambda b: setattr(b, 'world', copy.deepcopy(b.world)),
            lambda b: setattr(b.client, 'zone', object()),
            lambda b: setattr(b, 'entry_generation', 12),
            lambda b: setattr(b, 'entry_generation', 11.0),
            lambda b: b.invalidate_owner_pet_context(),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                b = FakeBridge()
                b.receive(packet())
                mutation(b)
                before = b.state()
                self.assertIsNone(b.receive(b''))
                self.assertEqual(b.state(), before)

    def test_invalid_reset_is_atomic(self):
        b = self.bridge
        before = b.state()
        context, lifecycle = b.owner_pet_context, b.owner_pets
        b.client.zone = None
        with self.assertRaises(ValueError):
            b.reset_owner_pet_entry()
        self.assertEqual(b.state(), before)
        self.assertIs(b.owner_pet_context, context)
        self.assertIs(b.owner_pets, lifecycle)

    def test_invalidation_latches_until_real_reset(self):
        b = self.bridge
        b.receive(packet())
        b.invalidate_owner_pet_context()
        b.phase = 'online'  # A phase label alone cannot restore ownership.
        before = b.state()
        self.assertIsNone(b.receive(packet(0, 2)))
        self.assertEqual(b.state(), before)
        b.pet_snapshot = PetSnapshot()
        b.reset_owner_pet_entry()
        self.assertIsNotNone(b.receive(packet(0, 2)))

    def test_initial_67_returns_unmodified_parse_preserves_barrier_identity(self):
        b = self.bridge
        snapshot = b.pet_snapshot
        raw = packet(0, 2)
        parsed = b.receive(raw)
        self.assertEqual(parsed, pet_entry(raw))
        self.assertNotIn('generation', parsed)
        self.assertNotIn('origin', parsed)
        self.assertIs(b.pet_snapshot, snapshot)
        self.assertFalse(snapshot.complete)
        self.assertEqual(snapshot.records['0:2'], raw[1:].hex())
        self.assertEqual(set(b.latest), {0, 3})
        self.assertEqual(b.latest[3]['deadline'], 777)
        self.assertTrue(b.latest[3]['position_valid'])
        self.assertEqual(b.latest[3]['budget'], 31)
        self.assertEqual(b.world['pets']['0:2']['budget'], 37)
        self.assertEqual(b.world['pets']['0:2']['record_hex'], raw[1:].hex())
        self.assert_rejected_atomically(packet(0, 2, marker=5))

    def test_every_control_requires_complete_initial_barrier(self):
        for body in (b'\x53\x02', conversion(0x8e), conversion(0x8f),
                     stats(), delta(), b'\x90\x07', b'\x91\x07'):
            with self.subTest(body=body):
                self.assert_rejected_atomically(body)
        self.bridge.receive(packet())
        self.assert_rejected_atomically(conversion(0x8f))

    def test_sparse_active2_summon_uses_current_owner_not_old_world_cell(self):
        b = self.bridge
        b.receive(packet())
        origin = copy.deepcopy(b.world['pets']['1:7']['origin'])
        b.finish()
        b.latest[0].update(cell=[50, 60], target=[50, 60])
        self.assertIsNone(b.receive(conversion(0x8f)))
        self.assertEqual(set(b.latest), {0, 3})
        self.assertEqual(set(b.world['pets']), {'0:2'})
        self.assertEqual(b.latest[3]['cell'], [50, 60])
        self.assertEqual(b.latest[3]['target'], [50, 60])
        self.assertIsNone(b.latest[3]['deadline'])
        self.assertEqual(b.latest[3]['motion_revision'], 0)
        self.assertEqual(b.latest[3]['position_source'], 'owner_stationary_report')
        self.assertTrue(b.latest[3]['position_valid'])
        row = b.world['pets']['0:2']
        self.assertEqual(row['origin'], origin)
        self.assertNotIn('raw_hash', row)
        self.assertNotIn('record_hex', row)
        self.assertEqual(row['equipment_durations'], [12, 34, 56])
        self.assertFalse(row['stats_current'])
        plan = build_owner_move_plan(b.owner_pets.snapshot()['records'], b.latest,
                                     [{'slot': 0, 'generation': 0, 'target': [9, 10]},
                                      {'slot': 3, 'generation': row['generation'], 'target': [11, 12]}])
        self.assertEqual(plan.payload, bytes((0x72, 9, 10, 11, 12)))

    def test_dynamic_seed_is_explicit_projection_when_any_position_proof_is_missing(self):
        mutations = (
            lambda b: b.latest[0].update(target=[70, 80]),
            lambda b: b.latest[0].update(position_valid=False),
            lambda b: setattr(b, 'motion_proof', False),
            lambda b: setattr(b, 'motion_attack_tainted', True),
            lambda b: b.world['combat'].update(target='4:99'),
            lambda b: setattr(b, 'pending', {'id': 1, 'slots': [0],
                                            'targets': [[60, 70]], 'received': []}),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                b = FakeBridge()
                b.receive(packet())
                b.finish()
                b.latest[0].update(cell=[50, 60], target=[50, 60])
                mutation(b)
                b.receive(conversion(0x8f))
                self.assertEqual(b.latest[3]['cell'], [50, 60])
                self.assertFalse(b.latest[3]['position_valid'])
                self.assertEqual(b.latest[3]['position_source'], 'owner_projection')
                self.assertIsNone(b.latest[3]['deadline'])

    def test_bc_bd_preserve_actor_identity_route_budget_and_pending(self):
        self.summon()
        b = self.bridge
        actor = b.latest[3]
        actor.update(cell=[7, 8], target=[9, 10], budget=4, deadline=900,
                     route=[[8, 9]], motion_revision=8, position_valid=False)
        b.pending = {'id': 1, 'slots': [3], 'targets': [[9, 10]], 'received': []}
        pending = b.pending
        before = copy.deepcopy(actor)
        for body in (stats(), delta()):
            b.receive(body)
            self.assertIs(b.latest[3], actor)
            self.assertIs(b.pending, pending)
            self.assertEqual(b.latest[3], before)
            self.assertEqual(b.events[-1]['actors_added'], [])
            self.assertEqual(b.events[-1]['actors_removed'], [])
        self.assertEqual(b.world['pets']['0:2']['hp'], 42)
        self.assertEqual(b.world['pets']['0:2']['synergy'], 255)
        self.assertTrue(b.world['pets']['0:2']['stats_current'])

    def test_53_bd_8e_67_retired_never_remains_an_actor(self):
        b = self.bridge
        b.receive(packet(0, 2))
        origin = copy.deepcopy(b.world['pets']['0:2']['origin'])
        generation = b.latest[3]['generation']
        b.finish()
        b.receive(b'\x53\x02')
        self.assertEqual(set(b.latest), {0})
        self.assertEqual(b.world['pets'], {})
        self.assertEqual(b.events[-1]['actors_removed'], [{'slot': 3, 'generation': generation}])
        b.receive(delta(value=900))
        self.assertEqual(b.world['pets'], {})
        self.assertEqual(set(b.latest), {0})
        self.assertEqual(b.owner_pets.snapshot()['retired']['2']['projection']['view']['hp'], 900)
        b.receive(conversion(0x8e))
        row = b.world['pets']['1:7']
        self.assertEqual((row['hp'], row['origin']), (900, origin))
        self.assertNotIn('record_hex', row)
        self.assertEqual(set(b.latest), {0})
        raw = packet(1, 7, marker=5)
        self.assertEqual(b.receive(raw), pet_entry(raw))
        self.assertEqual(b.world['pets']['1:7']['record_hex'], raw[1:].hex())
        self.assertNotEqual(b.world['pets']['1:7']['origin'], origin)
        self.assertEqual(b.owner_pets.snapshot()['retired'], {})

    def test_same_resource_different_origins_keep_independent_slots_and_generations(self):
        b = self.bridge
        b.receive(packet(1, 4, marker=4))
        b.receive(packet(1, 7, marker=7))
        origins = {key: copy.deepcopy(row['origin']) for key, row in b.world['pets'].items()}
        b.finish()
        b.receive(conversion(0x8f, active=0, pocket=4))
        b.receive(conversion(0x8f, active=2, pocket=7))
        self.assertEqual(set(b.latest), {0, 1, 3})
        self.assertEqual(b.world['pets']['0:0']['resource'], b.world['pets']['0:2']['resource'])
        self.assertEqual(b.world['pets']['0:0']['origin'], origins['1:4'])
        self.assertEqual(b.world['pets']['0:2']['origin'], origins['1:7'])
        self.assertNotEqual(b.latest[1]['generation'], b.latest[3]['generation'])
        b.receive(delta())
        self.assertEqual(b.world['pets']['0:0']['hp'], 110)
        self.assertEqual(b.world['pets']['0:2']['hp'], 42)

    def test_pending_multi_member_removal_preserves_remaining_wait_without_ack(self):
        self.summon()
        b = self.bridge
        b.pending = {'id': 8, 'sent_ms': 123, 'slots': [0, 3],
                     'targets': [[20, 21], [22, 23]], 'received': [3]}
        b.receive(b'\x53\x02')
        self.assertEqual(b.pending, {'id': 8, 'sent_ms': 123, 'slots': [0],
                                     'targets': [[20, 21]], 'received': []})
        self.assertEqual(b.events[-1]['pending_cancelled_slots'], [3])
        self.assertNotIn('request_id', b.events[-1])
        self.assertNotIn('status', b.events[-1])

    def test_pending_single_member_removal_clears_wait_without_ack(self):
        self.summon()
        b = self.bridge
        b.pending = {'id': 8, 'slots': [3], 'targets': [[22, 23]], 'received': []}
        b.receive(b'\x53\x02')
        self.assertIsNone(b.pending)
        self.assertEqual(b.events[-1]['pending_cancelled_slots'], [3])
        self.assertEqual([e['type'] for e in b.events], ['owner_pets'] * 3)

    def test_removal_clears_wait_when_remaining_member_already_has_real_ack(self):
        self.summon()
        b = self.bridge
        b.pending = {'id': 8, 'sent_ms': 123, 'slots': [0, 3],
                     'targets': [[20, 21], [22, 23]], 'received': [0]}
        events_before = len(b.events)
        b.receive(b'\x53\x02')
        self.assertIsNone(b.pending)
        self.assertEqual(len(b.events), events_before + 1)
        event = b.events[-1]
        self.assertEqual(event['type'], 'owner_pets')
        self.assertEqual(event['pending_cancelled_slots'], [3])
        self.assertNotIn('request_id', event)
        self.assertNotIn('status', event)
        self.assertNotIn('received', event)

    def test_active_full_67_replaces_motion_generation_and_cancels_old_pending(self):
        self.summon()
        b = self.bridge
        old = b.latest[3]['generation']
        b.latest[3].update(route=[[9, 9]], budget=2, deadline=999, motion_revision=15)
        b.pending = {'id': 8, 'slots': [0, 3], 'targets': [[5, 5], [6, 6]], 'received': [0]}
        b.receive(packet(0, 2))
        self.assertGreater(b.latest[3]['generation'], old)
        self.assertEqual(b.latest[3]['motion_revision'], 0)
        self.assertEqual(b.latest[3]['budget'], 31)
        self.assertIsNone(b.latest[3]['deadline'])
        self.assertNotIn('route', b.latest[3])
        self.assertIsNone(b.pending)
        self.assertEqual(b.events[-1]['pending_cancelled_slots'], [3])
        self.assertEqual(b.events[-1]['actors_removed'], [{'slot': 3, 'generation': old}])
        self.assertEqual(b.events[-1]['actors_added'][0]['generation'], b.latest[3]['generation'])

    def test_repeated_initial_67_is_replacement_not_reuse_of_old_entry_motion(self):
        b = self.bridge
        raw = packet(0, 2)
        b.receive(raw)
        old = b.latest[3]['generation']
        b.receive(raw)
        self.assertGreater(b.latest[3]['generation'], old)
        self.assertIsNone(b.latest[3]['deadline'])
        self.assertFalse(b.pet_snapshot.complete)

    def test_pocket_91_does_not_remove_an_active_slot_or_ack(self):
        self.summon()
        b = self.bridge
        b.receive(packet(1, 2))
        actor = b.latest[3]
        b.receive(b'\x91\x02')
        self.assertNotIn('1:2', b.world['pets'])
        self.assertIn('0:2', b.world['pets'])
        self.assertIs(b.latest[3], actor)
        self.assertEqual(b.events[-1]['actors_removed'], [])

    def test_notice_is_unattributed_only_pet_notice(self):
        b = self.bridge
        b.finish()
        self.assertIsNone(b.receive(b'\x90\x07'))
        self.assertEqual(b.events, [{'type': 'pet_notice', 'epoch': 7,
                                     'notice': {'opcode': 0x90, 'kind': 'summon_level_rejected',
                                                'pocket_slot': 7}, 'received_ms': 1234}])
        self.assertEqual(b.world['pet_roster_revision'], 1)
        self.assertEqual(b.world['pets'], {})

    def test_only_returned_full_67_supplies_existing_core_pickup_evidence(self):
        b = self.bridge
        b.finish()
        drop = {'id': 4, 'kind': 1, 'resource': 543, 'variant': 0,
                'cell': [1, 2], 'generation': 1}
        operation = CorePickup('synthetic-pickup', drop, {}, 22)
        original = b.receive(packet())
        self.assertIsNone(operation.observe_pet(original))
        self.assertEqual(operation.observe_pickup(3, 22, 4), 'confirmed')
        with patch('pet_view.pet_entry', side_effect=AssertionError('invented 67')):
            self.assertIsNone(b.receive(conversion(0x8f)))
            self.assertIsNone(b.receive(stats()))
        with self.assertRaises(ValueError):
            CorePickup('synthetic-derived', drop, b.world['pets'], 22)

    def test_same_address_stats_keep_original_compatibility_bytes_not_new_stats_bytes(self):
        b = self.bridge
        raw = packet(0, 2)
        b.receive(raw)
        b.finish()
        b.receive(stats())
        row = b.world['pets']['0:2']
        self.assertEqual(row['record_hex'], raw[1:].hex())
        self.assertEqual(row['raw_hash'], pet_entry(raw)['raw_hash'])
        self.assertEqual(row['stats'][10], 210)
        self.assertEqual(row['origin']['record_hex'], row['record_hex'])
        self.assertEqual(row['provenance'], 'stats')

    def test_recalled_then_resummoned_actor_has_new_generation_and_fresh_motion(self):
        self.summon()
        b = self.bridge
        old = b.latest[3]['generation']
        b.latest[3].update(route=[[99, 99]], deadline=999, motion_revision=12)
        b.receive(b'\x53\x02')
        b.receive(conversion(0x8e))
        b.latest[0].update(cell=[40, 50], target=[40, 50])
        b.receive(conversion(0x8f))
        self.assertGreater(b.latest[3]['generation'], old)
        self.assertEqual(b.latest[3]['cell'], [40, 50])
        self.assertEqual(b.latest[3]['motion_revision'], 0)
        self.assertIsNone(b.latest[3]['deadline'])
        self.assertNotIn('route', b.latest[3])

    def test_public_events_returned_67_and_motion_arrays_do_not_alias_authority(self):
        b = self.bridge
        parsed = b.receive(packet(0, 2))
        authority = b.owner_pets.snapshot()
        parsed['stats'][10] = 888
        event = b.events[-1]
        event['pets']['0:2']['stats'][10] = 999
        event['pets']['0:2']['origin']['slot'] = 99
        event['actors_added'][0]['cell'][0] = 99
        self.assertEqual(b.world['pets']['0:2']['hp'], 110)
        self.assertEqual(b.world['pets']['0:2']['stats'][10], 110)
        self.assertEqual(b.world['pets']['0:2']['origin']['slot'], 2)
        self.assertEqual(b.latest[3]['cell'], [1, 2])
        b.latest[0]['cell'][0] = 77
        self.assertEqual(b.latest[3]['cell'], [1, 2])
        b.latest[3]['cell'][0] = 66
        self.assertEqual(b.latest[3]['target'], [1, 2])
        b.world['pets']['0:2']['stats'][10] = 777
        self.assertEqual(b.owner_pets.snapshot(), authority)

    def test_malformed_and_semantically_invalid_packets_are_atomic(self):
        for body in (None, [], b'', b'\x67', packet()[:-1], packet() + b'\0'):
            with self.subTest(body=body):
                self.assert_rejected_atomically(body)
        self.summon()
        for body in (b'\x53', b'\x53\x03', b'\x53\x00', stats()[:-1],
                     stats() + b'\0', delta(index=14), delta(active=3),
                     conversion(0x8f), conversion(0x8e), b'\x91\x14',
                     b'\x90\x14', b'\x92\x00'):
            with self.subTest(body=body):
                self.assert_rejected_atomically(body)

    def test_initial_snapshot_rollback_when_post_parse_seed_validation_fails(self):
        b = self.bridge
        b.latest[0]['cell'] = [True, 2]
        self.assert_rejected_atomically(packet(0, 2))
        self.assertEqual(b.pet_snapshot.records, {})

    def test_malformed_pending_does_not_partially_remove_actor(self):
        self.summon()
        b = self.bridge
        b.pending = {'id': 9, 'slots': [0, 3], 'targets': [[1, 2]], 'received': []}
        self.assert_rejected_atomically(b'\x53\x02')
        self.assertIn(3, b.latest)

    def test_unknown_conversion_profile_is_atomic(self):
        b = self.bridge
        b.receive(packet(equipment_slots=2))
        b.finish()
        self.assert_rejected_atomically(conversion(0x8f))

    def test_stale_and_invalid_sequence_never_mutate_initial_barrier(self):
        b = self.bridge
        b.receive(packet())
        before = b.state()
        self.assertIsNone(b.observe_owner_pet(packet(1, 8), 1234))
        self.assertEqual(b.state(), before)
        for value in (True, 2.0, '2', None):
            b.skill_rx_seq = value
            with self.assertRaises(ValueError):
                b.observe_owner_pet(packet(1, 8), 1234)
            self.assertEqual(b.state(), before)

    def test_emit_failure_propagates_without_swallowing_error(self):
        def fail(*args, **kwargs):
            raise OSError('synthetic event sink failure')
        self.bridge.emit = fail
        with self.assertRaisesRegex(OSError, 'synthetic event sink'):
            self.bridge.receive(packet())


if __name__ == '__main__':
    unittest.main()
