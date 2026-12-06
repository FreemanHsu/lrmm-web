"""Synthetic offline bodies through real codecs; never captured server evidence."""
import _paths
import hashlib
import json
import struct
import unittest
from unittest.mock import patch

from pet_lifecycle import PetLifecycle
from pet_view import PetView


def packet(storage=1, slot=0, equipment_slots=3, marker=0):
    record = bytearray(120)
    record[:2] = bytes((storage, slot))
    struct.pack_into('<H', record, 2, 543)
    record[4:8] = b'pet\0'
    record[31] = marker
    record[61] = 37
    struct.pack_into('<14H', record, 62, *range(100, 114))
    record[91] = 91
    record[100:102] = bytes((231, equipment_slots))
    for offset, item, duration in ((102, 0, 0xffffffff),
                                   (108, 65535, 0), (114, 4321, 42)):
        struct.pack_into('<HI', record, offset, item, duration)
    return b'\x67' + record


def conversion(opcode, active=0, pocket=0, durations=(0, 0xffffffff, 9)):
    first, second = (active, pocket) if opcode == 0x8e else (pocket, active)
    return struct.pack('<BBB3I', opcode, first, second, *durations)


def stats(active=0, values=tuple(range(200, 214)), synergy=255):
    return struct.pack('<BB14HB', 0xbc, active, *values, synergy)


class PetLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.lifecycle = PetLifecycle(7)

    def apply(self, body, sequence, epoch=7):
        return self.lifecycle.apply(body, epoch, sequence)

    def record(self, key):
        return self.lifecycle.snapshot()['records'][key]

    def assert_rejected_atomically(self, body, sequence=100):
        before = self.lifecycle.snapshot()
        with self.assertRaises(ValueError):
            self.apply(body, sequence)
        self.assertEqual(self.lifecycle.snapshot(), before)

    def test_initial_shape_and_strict_integer_inputs(self):
        self.assertEqual(self.lifecycle.snapshot(), {
            'epoch': 7, 'revision': 0, 'last_sequence': None,
            'next_generation': 1, 'records': {}, 'retired': {},
        })
        class IntegerSubclass(int):
            pass
        for value in (True, False, 7.0, '7', None, [], {}, IntegerSubclass(7)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    PetLifecycle(value)
                before = self.lifecycle.snapshot()
                for epoch, sequence in ((value, 1), (7, value), (99, value)):
                    with self.assertRaises(ValueError):
                        self.lifecycle.apply(packet(), epoch, sequence)
                    self.assertEqual(self.lifecycle.snapshot(), before)
        negative = PetLifecycle(-5)
        negative.apply(packet(), -5, -100)
        self.assertEqual(negative.snapshot()['last_sequence'], -100)

    def test_complete_recall_chain_preserves_latest_retired_stats_then_new_67(self):
        origin_body = packet(0, 2)
        self.apply(origin_body, 1)
        original = self.record('0:2')
        self.apply(stats(2), 2)
        self.apply(b'\x53\x02', 3)
        removed = self.lifecycle.snapshot()
        self.assertNotIn('0:2', removed['records'])
        self.assertEqual(removed['retired']['2']['generation'], original['generation'])
        latest = [65535] * 12 + [0, 1]
        self.apply(stats(2, latest, 129), 4)
        self.apply(conversion(0x8e, 2, 19, (10, 20, 30)), 5)
        recalled = self.record('1:19')
        self.assertEqual(self.lifecycle.snapshot()['retired'], {})
        self.assertGreater(recalled['generation'], original['generation'])
        projection = recalled['projection']
        self.assertEqual(projection['origin'], original['projection']['origin'])
        self.assertEqual(projection['view']['stats'], latest)
        self.assertEqual((projection['view']['hp'], projection['view']['max_hp'],
                          projection['view']['synergy']), (65535, 0, 129))
        self.assertEqual(projection['view']['equipment_durations'], [10, 20, 30])
        self.assertEqual((projection['revision'], projection['provenance'],
                          projection['stats_current']), (3, 'conversion', False))
        received = packet(1, 19, marker=99)
        self.apply(received, 6)
        replacement = self.record('1:19')
        self.assertGreater(replacement['generation'], recalled['generation'])
        self.assertEqual(replacement['projection'], PetView.from_packet(received).public())
        self.assertEqual(replacement['projection']['origin']['raw_hash'],
                         hashlib.sha256(received[1:]).hexdigest())

    def test_summon_then_bc_retains_origin_without_forging_67(self):
        self.apply(packet(1, 19), 1)
        original = self.record('1:19')
        with patch('pet_view.pet_entry', side_effect=AssertionError('forged 67')):
            self.apply(conversion(0x8f, 2, 19), 2)
            active = self.record('0:2')
            self.assertFalse(active['projection']['stats_current'])
            self.apply(stats(2), 3)
            refreshed = self.record('0:2')
            self.apply(b'\x53\x02', 4)
            self.apply(conversion(0x8e, 2, 18), 5)
        self.assertNotIn('1:19', self.lifecycle.snapshot()['records'])
        self.assertGreater(active['generation'], original['generation'])
        self.assertEqual(refreshed['generation'], active['generation'])
        self.assertTrue(refreshed['projection']['stats_current'])
        for entry in (active, refreshed, self.record('1:18')):
            self.assertEqual(entry['projection']['origin'], original['projection']['origin'])
            self.assertEqual(entry['projection']['view']['equipment_items'], [0, 65535, 4321])
        self.assertEqual(refreshed['projection']['view']['stats'], list(range(200, 214)))

    def test_stale_epoch_sequence_duplicates_ignore_even_invalid_bodies(self):
        self.apply(packet(), 10)
        before = self.lifecycle.snapshot()
        for epoch, sequence in ((6, 11), (8, 11), (7, 10), (7, 9), (7, -5)):
            for body in (None, b'', b'bad', packet(0, 0), conversion(0x8f)):
                self.assertIsNone(self.apply(body, sequence, epoch))
                self.assertEqual(self.lifecycle.snapshot(), before)
        self.apply(conversion(0x8f), 11)
        converted = self.lifecycle.snapshot()
        self.apply(conversion(0x8f), 11)
        self.assertEqual(self.lifecycle.snapshot(), converted)
        self.assert_rejected_atomically(conversion(0x8f), 12)

    def test_full_67_always_allocates_even_same_bytes_and_clears_retired(self):
        body = packet(0, 0)
        self.apply(body, 0)
        first = self.record('0:0')
        self.apply(body, 1)
        second = self.record('0:0')
        self.assertEqual(first['projection'], second['projection'])
        self.assertGreater(second['generation'], first['generation'])
        self.apply(b'\x53\x00', 2)
        self.apply(stats(), 3)
        self.apply(body, 4)
        self.assertEqual(self.lifecycle.snapshot()['retired'], {})
        self.assertGreater(self.record('0:0')['generation'], second['generation'])
        self.assertEqual(self.record('0:0')['projection'], first['projection'])
        self.assert_rejected_atomically(conversion(0x8e), 5)

    def test_slot_reuse_does_not_restore_prior_generation_or_old_stats(self):
        self.apply(packet(), 1)
        self.apply(conversion(0x8f), 2)
        old = self.record('0:0')
        self.apply(b'\x53\x00', 3)
        self.apply(conversion(0x8e, pocket=1), 4)
        self.apply(packet(1, 2, marker=12), 5)
        self.apply(conversion(0x8f, pocket=2), 6)
        current = self.record('0:0')
        self.assertGreater(current['generation'], old['generation'])
        self.assertNotEqual(current['projection']['origin'], old['projection']['origin'])
        self.apply(stats(values=(1,) * 14), 2)
        self.assertEqual(self.record('0:0'), current)
        self.assert_rejected_atomically(conversion(0x8e, pocket=3), 7)

    def test_same_resource_and_same_origin_hash_are_independent_slots(self):
        body = packet()
        self.apply(body, 1)
        self.apply(conversion(0x8f, active=0), 2)
        self.apply(body, 3)
        self.apply(conversion(0x8f, active=1), 4)
        first, second = self.record('0:0'), self.record('0:1')
        self.assertEqual(first['projection']['origin'], second['projection']['origin'])
        self.assertNotEqual(first['generation'], second['generation'])
        self.apply(stats(0), 5)
        self.assertEqual(self.record('0:1'), second)
        self.apply(b'\x53\x00', 6)
        self.apply(conversion(0x8e, 0, 19), 7)
        self.assertEqual(self.record('0:1'), second)
        self.assertEqual(self.record('1:19')['projection']['origin'], second['projection']['origin'])

    def test_repeated_53_retains_preimage_and_does_not_allocate_generation(self):
        self.apply(packet(0, 0), 1)
        self.apply(b'\x53\x00', 2)
        self.apply(stats(), 3)
        before = self.lifecycle.snapshot()
        self.apply(b'\x53\x00', 4)
        after = self.lifecycle.snapshot()
        self.assertEqual(after['retired'], before['retired'])
        self.assertEqual(after['records'], {})
        self.assertEqual(after['next_generation'], before['next_generation'])
        self.assertEqual((after['revision'], after['last_sequence']), (4, 4))

    def test_pocket_removed_is_idempotent_and_leaves_retired_alone(self):
        self.apply(packet(0, 0), 1)
        self.apply(b'\x53\x00', 2)
        self.apply(packet(), 3)
        self.apply(b'\x91\x00', 4)
        before = self.lifecycle.snapshot()
        self.apply(b'\x91\x00', 5)
        after = self.lifecycle.snapshot()
        self.assertEqual(after['records'], {})
        self.assertEqual(after['retired'], before['retired'])
        self.assertEqual(after['next_generation'], before['next_generation'])
        self.assertEqual((after['revision'], after['last_sequence']), (5, 5))

    def test_90_notice_has_no_intent_or_generation_attribution(self):
        for sequence in (1, 2):
            notice = self.apply(b'\x90\x13', sequence)
            self.assertEqual(notice, {'opcode': 0x90, 'kind': 'summon_level_rejected',
                                      'pocket_slot': 19})
            notice['pocket_slot'] = 0
            notice['success'] = True
        self.assertEqual(self.lifecycle.snapshot(), {
            'epoch': 7, 'revision': 2, 'last_sequence': 2,
            'next_generation': 1, 'records': {}, 'retired': {},
        })
        self.assertIsNone(self.apply(b'\x90\x13', 2))

    def test_unknown_sources_and_recall_without_53_are_atomic(self):
        for body in (b'\x53\x00', stats(), conversion(0x8e), conversion(0x8f)):
            self.assert_rejected_atomically(body)
        self.apply(packet(0, 0), 1)
        self.assert_rejected_atomically(conversion(0x8e), 2)
        self.assert_rejected_atomically(stats(1), 2)
        self.assert_rejected_atomically(b'\x53\x01', 2)
        self.apply(b'\x53\x00', 2)
        self.assert_rejected_atomically(conversion(0x8e, active=1), 3)
        self.apply(conversion(0x8e), 3)
        self.assert_rejected_atomically(conversion(0x8e), 4)
        self.assert_rejected_atomically(stats(), 4)

    def test_summon_rejects_occupied_or_unconsumed_retired_target(self):
        self.apply(packet(), 1)
        self.apply(packet(0, 0), 2)
        self.assert_rejected_atomically(conversion(0x8f), 3)
        self.apply(b'\x53\x00', 3)
        self.assert_rejected_atomically(conversion(0x8f), 4)
        self.apply(conversion(0x8e, pocket=1), 4)
        self.apply(conversion(0x8f), 5)
        self.assertEqual(self.record('0:0')['projection']['view']['storage'], 0)

    def test_full_active_and_pocket_containers_never_overwrite_conversion_targets(self):
        for slot in range(3):
            self.apply(packet(0, slot), slot + 1)
        for slot in range(20):
            self.apply(packet(1, slot), slot + 4)
        self.assertEqual(len(self.lifecycle.snapshot()['records']), 23)
        for active in range(3):
            self.assert_rejected_atomically(conversion(0x8f, active, 19), 24)
        self.apply(b'\x53\x00', 24)
        for pocket in range(20):
            self.assert_rejected_atomically(conversion(0x8e, 0, pocket), 25)
        self.apply(b'\x91\x13', 25)
        self.apply(conversion(0x8e, 0, 19), 26)
        self.assertEqual(len(self.lifecycle.snapshot()['records']), 22)

    def test_unknown_equipment_slot_profiles_fail_atomically_in_both_directions(self):
        for count in (0, 1, 2, 4, 255):
            with self.subTest(count=count):
                self.lifecycle = PetLifecycle(7)
                self.apply(packet(equipment_slots=count), 1)
                self.assert_rejected_atomically(conversion(0x8f), 2)
                self.apply(packet(0, 0, count), 2)
                self.apply(b'\x53\x00', 3)
                self.assert_rejected_atomically(conversion(0x8e, pocket=1), 4)

    def test_bad_packets_slots_and_lengths_do_not_advance_sequence(self):
        self.apply(packet(0, 0), 1)
        self.apply(packet(), 2)
        valid = (packet(), b'\x53\x00', conversion(0x8e), conversion(0x8f),
                 b'\x90\x00', b'\x91\x00', stats())
        invalid = [None, True, 121, 1.0, '67', [], {}, memoryview(packet()),
                   b'\x8d\x00\x00', b'\x6b', b'\x83\x01\x00\x01',
                   packet(2, 0), packet(0, 3), packet(1, 20),
                   b'\x53\x03', b'\x90\x14', b'\x91\x14', stats(3),
                   conversion(0x8f, active=3), conversion(0x8e, pocket=20)]
        for body in valid:
            invalid.extend(body[:end] for end in range(len(body)))
            invalid.extend((body + b'\0', body + body))
        for body in invalid:
            with self.subTest(body=body):
                self.assert_rejected_atomically(body, 3)
        self.apply(stats(), 3)
        self.assertEqual(self.lifecycle.snapshot()['last_sequence'], 3)

    def test_snapshot_and_bytearray_are_deeply_independent_json(self):
        mutable = bytearray(packet(0, 0))
        self.apply(mutable, 1)
        self.apply(b'\x53\x00', 2)
        self.apply(packet(1, 19), 3)
        before = self.lifecycle.snapshot()
        mutable[:] = bytes(len(mutable))
        exposed = self.lifecycle.snapshot()
        self.assertEqual(json.loads(json.dumps(exposed)), before)
        for record in (exposed['records']['1:19'], exposed['retired']['0']):
            record['generation'] = -1
            record['projection']['origin'].clear()
            for field in ('stats', 'equipment_items', 'equipment_durations'):
                record['projection']['view'][field].clear()
            record['projection']['view']['slot'] = 99
        exposed['records'].clear()
        exposed['retired'].clear()
        exposed['next_generation'] = 999
        self.assertEqual(self.lifecycle.snapshot(), before)

    def test_two_epochs_and_instances_do_not_share_state(self):
        other = PetLifecycle(8)
        self.apply(packet(), 1)
        other.apply(packet(0, 2), 8, 1)
        before = other.snapshot()
        other.apply(conversion(0x8f), 7, 100)
        self.assertEqual(other.snapshot(), before)
        self.apply(conversion(0x8f), 2)
        self.assertEqual(other.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
