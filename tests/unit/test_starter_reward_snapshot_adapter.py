"""Synthetic bytes through existing parsers/session reducers, without transport."""
import _paths
import copy
import struct
import unittest
from types import SimpleNamespace

from entry import map_entry
from gameplay import inventory_delta, inventory_entry
from owner_pet_session import OwnerPetSession
from pet_snapshot import PetSnapshot
from quest_session import QuestSession
from shop import gold_update
from skills import skill_list, skill_points
from starter_reward_snapshot import normalize_snapshot
from starter_reward_snapshot_adapter import StarterRewardSnapshotAdapter


def entry_packet():
    record = bytearray(106)
    record[:10] = b'1707120701'
    struct.pack_into('<H', record, 14, 130)
    record[16:18] = bytes((134, 157))
    return b'\x66' + struct.pack('<IH', 777, 9) + record + b'\0' * 7


def pet_packet(storage=1, slot=0):
    record = bytearray(120)
    record[:2] = bytes((storage, slot))
    struct.pack_into('<H', record, 2, 208)
    record[4:7] = b'pet'
    record[30] = 1
    record[101] = 3
    return b'\x67' + record


class Host(StarterRewardSnapshotAdapter, OwnerPetSession, QuestSession):
    """The production reducers run; only dispatch and transport are absent."""
    def __init__(self, reset=True):
        self.epoch = 7
        self.entry_generation = 3
        self.client = SimpleNamespace(zone=object(), character={
            'slot': 1, 'name': '1707120701', 'type': 0, 'pets': []})
        self.skill_rx_seq = 1
        self.world = map_entry(entry_packet(), 0)
        self.world.update(inventory={'pocket': {}, 'equipment': {}},
                          pets_snapshot_complete=False, skills=[],
                          skill_points=None, skills_snapshot_complete=False,
                          combat={'target': None})
        cell = self.world['player']['cell']
        self.latest = {0: {'cell': cell, 'target': cell, 'position_valid': True}}
        self.pending = None
        self.motion_proof = True
        self.motion_attack_tainted = False
        self.loaded = self.ready = False
        self.skill_change_resync = False
        self.seen = {0x66}
        self.pet_snapshot = PetSnapshot()
        self.gold_context = self.epoch, self.client, self.world
        self.init_owner_pet_session()
        self.reset_owner_pet_entry()
        self.init_quest_session()
        self.reset_quest_entry()
        self.init_starter_snapshot_adapter()
        if reset:
            self.reset_starter_snapshot_entry(entry_packet())

    def emit(self, *args, **kwargs):
        pass

    def receive(self, body, observe=True):
        self.skill_rx_seq += 1
        op = body[0]
        if op == 0x68:
            self.world['inventory'] = inventory_entry(body)
            self.pet_snapshot.finish()
            self.world['pets_snapshot_complete'] = True
        elif op == 0x4a:
            self.world['skills'] = skill_list(body)
        elif op == 0x46:
            self.world['skill_points'] = skill_points(body)
        elif op in (0x42, 0x43, 0x57):
            if not self.observe_quest(body):
                return
        elif op == 0xbe:
            self.world['player']['gold'] = gold_update(body)
        elif op == 0x85:
            slot, item = inventory_delta(body)
            if item is None:
                self.world['inventory']['pocket'].pop(str(slot), None)
            else:
                self.world['inventory']['pocket'][str(slot)] = item
        else:
            self.observe_owner_pet(body, 123)
        self.seen.add(op)
        if op in (0x4a, 0x46):
            self.world['skills_snapshot_complete'] = {0x4a, 0x46} <= self.seen
        if observe:
            self.observe_starter_snapshot_packet(body)

    def complete(self, omit=None):
        for packet in (b'\x68\0\0', b'\x4a\0', b'\x46\0\0', b'\x43\0\0'):
            if packet[0] != omit:
                self.receive(packet)
        return self


class StarterRewardSnapshotAdapterTests(unittest.TestCase):
    def test_complete_actual_reducers_make_exact_t233_baseline_without_ready(self):
        host = Host().complete()
        snapshot = host.current_starter_snapshot()
        self.assertEqual(set(snapshot), {'epoch', 'entry_generation', 'identity', 'world', 'barriers', 'owner'})
        self.assertTrue(normalize_snapshot(snapshot)['complete'])
        self.assertFalse(host.ready)
        self.assertEqual(host.current_starter_baseline()['profile'], 'starter383-first-grant-v1')

    def test_each_missing_section_is_incomplete_and_cannot_be_baseline(self):
        for op, barrier in ((0x68, 'inventory68'), (0x43, 'quests43'),
                            (0x4a, 'skills'), (0x46, 'skills')):
            with self.subTest(op=op):
                host = Host().complete(omit=op)
                host.ready = True
                result = normalize_snapshot(host.current_starter_snapshot())
                self.assertFalse(result['complete'])
                self.assertIn('barrier.' + barrier, result['missing'])
                with self.assertRaises(ValueError):
                    host.current_starter_baseline()

    def test_initial_entry_is_legal_partial_with_unknown_points(self):
        result = normalize_snapshot(Host().current_starter_snapshot())
        self.assertFalse(result['complete'])
        self.assertIn('skill_points', result['missing'])

    def test_ready_seen_and_world_flags_do_not_create_independent_evidence(self):
        host = Host()
        for body in (b'\x68\0\0', b'\x4a\0', b'\x46\0\0', b'\x43\0\0'):
            host.receive(body, observe=False)
        host.ready = True
        result = normalize_snapshot(host.current_starter_snapshot())
        for name in ('inventory68', 'pets', 'skills', 'quests43', 'owner'):
            self.assertIn('barrier.' + name, result['missing'])

    def test_uninitialized_or_invalidated_context_rejected(self):
        host = Host(reset=False)
        with self.assertRaises(ValueError):
            host.current_starter_snapshot()
        host = Host().complete()
        host.invalidate_starter_snapshot_context()
        with self.assertRaises(ValueError):
            host.current_starter_snapshot()

    def test_each_of_five_coordinates_and_integer_alias_rejected(self):
        mutations = (
            lambda h: setattr(h, 'epoch', 8),
            lambda h: setattr(h, 'epoch', 7.0),
            lambda h: setattr(h, 'client', SimpleNamespace(zone=h.client.zone, character=h.client.character)),
            lambda h: setattr(h, 'world', copy.deepcopy(h.world)),
            lambda h: setattr(h.client, 'zone', object()),
            lambda h: setattr(h, 'entry_generation', 4),
            lambda h: setattr(h, 'entry_generation', 3.0),
        )
        for mutate in mutations:
            host = Host().complete()
            mutate(host)
            with self.assertRaises(ValueError):
                host.current_starter_snapshot()
            host.skill_rx_seq += 1
            with self.assertRaises(ValueError):
                host.observe_starter_snapshot_packet(b'\x43\0\0')

    def test_owner_quest_gold_context_and_pet_barrier_replacements_rejected(self):
        for field in ('owner_pet_context', 'quest_context', 'gold_context'):
            for value in (None, (), (7, object(), {})):
                host = Host().complete()
                setattr(host, field, value)
                with self.assertRaises(ValueError):
                    host.current_starter_snapshot()
        host = Host().complete()
        host.pet_snapshot = copy.deepcopy(host.pet_snapshot)
        with self.assertRaises(ValueError):
            host.current_starter_snapshot()

    def test_selected_identity_is_allowlisted_and_must_match_player(self):
        host = Host().complete()
        host.client.character['secret'] = object()
        host.world['secret'] = object()
        host.world['player']['secret'] = object()
        self.assertEqual(host.current_starter_snapshot()['identity'],
                         {'slot': 1, 'name': '1707120701', 'type': 0})
        for key, value in (('slot', True), ('name', 'other'), ('type', 1)):
            host = Host().complete()
            host.client.character[key] = value
            with self.assertRaises(ValueError):
                host.current_starter_snapshot()

    def test_reset_requires_real_66_and_matching_reducer_initialization(self):
        for body in (b'', b'\x66', b'\x68\0\0', entry_packet() + b'\0'):
            host = Host(reset=False)
            with self.assertRaises(ValueError):
                host.reset_starter_snapshot_entry(body)
            self.assertIsNone(host._starter_snapshot_context)
        host = Host(reset=False)
        host.world['player']['gold'] = 1
        with self.assertRaises(ValueError):
            host.reset_starter_snapshot_entry(entry_packet())

    def test_failed_observations_are_atomic_and_do_not_satisfy_barriers(self):
        for body in (b'\x68', b'\x4a\x01', b'\x46', b'\x43\x01\0', b'\xbe'):
            host = Host()
            host.skill_rx_seq += 1
            before = (host._starter_snapshot_sequence, set(host._starter_snapshot_sections))
            with self.assertRaises(ValueError):
                host.observe_starter_snapshot_packet(body)
            self.assertEqual(before, (host._starter_snapshot_sequence, host._starter_snapshot_sections))
        for body in (b'\x68\0\0', b'\x46\0\0', b'\x43\0\0', b'\xbe\x01\0\0\0'):
            host = Host()
            host.skill_rx_seq += 1
            with self.assertRaises(ValueError):
                host.observe_starter_snapshot_packet(body)
            self.assertEqual(host._starter_snapshot_sections, {0x66})

    def test_quest_sequence_and_duplicate_observation_rejected(self):
        host = Host().complete()
        with self.assertRaises(ValueError):
            host.observe_starter_snapshot_packet(b'\x43\0\0')
        host.skill_rx_seq += 1
        with self.assertRaises(ValueError):
            host.observe_starter_snapshot_packet(b'\x43\0\0')

    def test_gold_and_skills_cannot_change_without_successful_observer(self):
        for body in (b'\xbe\x01\0\0\0', b'\x46\x01\0',
                     b'\x4a\x01' + struct.pack('<BBHI', 6, 1, 2, 0)):
            host = Host().complete()
            host.receive(body, observe=False)
            with self.assertRaises(ValueError):
                host.current_starter_snapshot()
            self.assertTrue(host.observe_starter_snapshot_packet(body))
            self.assertTrue(normalize_snapshot(host.current_starter_snapshot())['complete'])

    def test_valid_owner_control_preserves_origin_and_full_proofs(self):
        host = Host()
        host.receive(pet_packet())
        host.complete()
        original = copy.deepcopy(host.world['pets']['1:0']['origin'])
        host.receive(b'\xa4\0')
        snapshot = host.current_starter_snapshot()
        self.assertTrue(normalize_snapshot(snapshot)['complete'])
        row = snapshot['world']['pets']['1:0']
        self.assertEqual(row['origin'], original)
        self.assertEqual(row['variant'], 0)
        self.assertEqual(row['provenance'], 'revive')

    def test_reset_cannot_infer_new_entry_from_old_complete_world(self):
        host = Host().complete()
        with self.assertRaises(ValueError):
            host.reset_starter_snapshot_entry(entry_packet())
        # Caller latches the optional feature unavailable after hook failure.
        host.invalidate_starter_snapshot_context()
        with self.assertRaises(ValueError):
            host.current_starter_snapshot()

    def test_invalid_skill_rows_and_resync_cannot_form_complete_snapshot(self):
        for rows in ([{'skill': 0, 'level': 0, 'allocated_sp': 0}],
                     [{'skill': 6, 'level': 10, 'allocated_sp': 0}],
                     [{'skill': 6, 'level': 1, 'allocated_sp': False}]):
            host = Host().complete()
            host.world['skills'] = rows
            with self.assertRaises(ValueError):
                host.current_starter_snapshot()
        host = Host().complete()
        host.skill_change_resync = True
        self.assertIn('barrier.skills', normalize_snapshot(host.current_starter_snapshot())['missing'])
        with self.assertRaises(ValueError):
            host.receive(b'\x4a\0')

    def test_lifecycle_world_mismatch_wrong_epoch_revision_and_fake_owner_rejected(self):
        mutations = (lambda h: h.world['pets'].update({'1:0': {}}),
                     lambda h: h.world.update(pet_roster_revision=True),
                     lambda h: h.world.update(pet_roster_revision=1),
                     lambda h: setattr(h.owner_pets, '_epoch', 8),
                     lambda h: setattr(h, 'owner_pets', SimpleNamespace(snapshot=lambda: {})))
        for mutate in mutations:
            host = Host().complete()
            mutate(host)
            with self.assertRaises(ValueError):
                host.current_starter_snapshot()

    def test_received_pet_origin_preserved_and_deeply_detached(self):
        host = Host()
        raw = pet_packet()
        host.receive(raw)
        host.complete()
        snapshot = host.current_starter_snapshot()
        self.assertEqual(snapshot['owner']['pocket'], ['1:0'])
        self.assertEqual(snapshot['world']['pets']['1:0']['origin']['record_hex'], raw[1:].hex())
        snapshot['world']['pets']['1:0']['stats'][0] = 999
        snapshot['world']['player']['cell'][0] = 0
        snapshot['owner']['pocket'].clear()
        again = host.current_starter_snapshot()
        self.assertEqual(again['world']['pets']['1:0']['stats'][0], 0)
        self.assertEqual(again['world']['player']['cell'], [134, 157])
        self.assertEqual(again['owner']['pocket'], ['1:0'])

    def test_actual_retired_record_count_makes_snapshot_incomplete(self):
        host = Host()
        host.receive(pet_packet(storage=0))
        host.complete()
        host.receive(b'\x53\0')
        snapshot = host.current_starter_snapshot()
        self.assertEqual(snapshot['owner'], {'active': [], 'pocket': [], 'retired_count': 1})
        self.assertIn('owner_retired_records', normalize_snapshot(snapshot)['missing'])

    def test_valid_authoritative_deltas_preserve_full_entry_proofs(self):
        host = Host().complete()
        host.receive(b'\xbe' + struct.pack('<I', 123))
        host.receive(b'\x42\xa1\0\x02')
        host.receive(b'\x57\x01\0')
        host.receive(b'\x85\0\x01' + struct.pack('<HHBBIBB', 5904, 1, 0, 0, 0, 0, 0))
        host.receive(pet_packet())
        snapshot = host.current_starter_snapshot()
        self.assertTrue(normalize_snapshot(snapshot)['complete'])
        self.assertEqual(snapshot['world']['player']['gold'], 123)
        self.assertEqual(snapshot['world']['player']['nickname'], 1)
        self.assertEqual(snapshot['world']['quests'], {'161': 2})
        self.assertEqual(snapshot['world']['inventory']['pocket']['0']['item'], 5904)
        with self.assertRaises(ValueError):
            host.current_starter_baseline()


if __name__ == '__main__':
    unittest.main()
