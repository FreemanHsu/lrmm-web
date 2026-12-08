"""Synthetic, offline T119 projection vectors; not captured/live acceptance."""
import _paths
import hashlib
import struct
import unittest
from dataclasses import FrozenInstanceError
from unittest.mock import patch

from entry import pet_entry
from pet_control import parse_pet_control
from pet_view import PetView


def packet(storage=1, slot=1, equipment_slots=3):
    record = bytearray(range(120))
    record[0:2] = bytes((storage, slot))
    struct.pack_into('<H', record, 2, 543)
    record[4:29] = b'pet\0' + bytes(21)
    record[29:31] = bytes((2, 7))
    record[61] = 37
    struct.pack_into('<14H', record, 62, *range(1000, 1014))
    record[91] = 91
    record[100:102] = bytes((231, equipment_slots))
    for offset, item, duration in ((102, 0, 0xffffffff),
                                   (108, 65535, 0), (114, 4321, 0x12345678)):
        struct.pack_into('<HI', record, offset, item, duration)
    return b'\x67' + record


class PetViewTests(unittest.TestCase):
    def test_packet_public_contract_and_exact_origin_boundary(self):
        body = packet()
        projection = PetView.from_packet(body)
        actual = projection.public()
        original = pet_entry(body)
        expected_view = {k: v for k, v in original.items()
                         if k not in ('record_hex', 'raw_hash')}
        expected_view.update(experience='3182683917923067429',
                             base_experience='3761405300627680813',
                             next_experience='4340126683332294197')
        expected_view.update(hp=1010, max_hp=1012, synergy=231, equipment_slots=3,
                             equipment_items=[0, 65535, 4321],
                             equipment_durations=[0xffffffff, 0, 0x12345678])
        self.assertEqual(actual, {
            'origin': {'record_hex': body[1:].hex(),
                       'raw_hash': hashlib.sha256(body[1:]).hexdigest(),
                       'storage': 1, 'slot': 1},
            'view': expected_view, 'revision': 0, 'provenance': 'packet',
            'stats_current': True,
        })
        self.assertEqual(len(bytes.fromhex(actual['origin']['record_hex'])), 120)
        self.assertNotEqual(actual['origin']['raw_hash'], hashlib.sha256(body).hexdigest())

    def test_every_origin_byte_including_unknown_fields_is_hashed(self):
        body = packet()
        initial = PetView.from_packet(body).public()['origin']
        for index in range(120):
            changed = bytearray(body)
            changed[index + 1] ^= 1  # 1:1 and 0:1 both legal addresses.
            with self.subTest(index=index):
                origin = PetView.from_packet(changed).public()['origin']
                self.assertEqual(origin['record_hex'], changed[1:].hex())
                self.assertEqual(origin['raw_hash'], hashlib.sha256(changed[1:]).hexdigest())
                self.assertNotEqual(origin['raw_hash'], initial['raw_hash'])

    def test_all_truncations_trailing_bytes_wrong_opcode_and_types(self):
        body = packet()
        invalid = [body[:length] for length in range(len(body))]
        invalid += [body + b'\0', body + body, body[1:], b'\x68' + body[1:]]
        invalid += [None, True, False, 121, 121.0, body.hex(), list(body), tuple(body),
                    memoryview(body), {}, set(body)]
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                PetView.from_packet(value)

    def test_all_received_address_domains(self):
        for storage in range(256):
            for slot in ((0, 2, 3, 19, 20, 255) if storage < 2 else (0, 255)):
                body = packet(storage, slot)
                with self.subTest(storage=storage, slot=slot):
                    if storage == 0 and slot < 3 or storage == 1 and slot < 20:
                        self.assertEqual(PetView.from_packet(body).public()['view']['slot'], slot)
                    else:
                        with self.assertRaises(ValueError):
                            PetView.from_packet(body)

    def test_summon_bc_recall_keeps_latest_view_and_original_evidence(self):
        pocket = PetView.from_packet(packet())
        pocket_before = pocket.public()
        durations = [0, 0xffffffff, 42]
        active = pocket.converted(0, 2, durations)
        active_before = active.public()
        stats = list(range(200, 214))
        refreshed = active.updated_stats(stats, 255)
        refreshed_before = refreshed.public()
        recalled = refreshed.converted(1, 19, [9, 8, 7])
        self.assertEqual(pocket.public(), pocket_before)
        self.assertEqual(active.public(), active_before)
        self.assertEqual(refreshed.public(), refreshed_before)
        durations[0] = 99
        stats[10] = 99
        for obj, revision, provenance, current in (
                (active, 1, 'conversion', False), (refreshed, 2, 'stats', True),
                (recalled, 3, 'conversion', False)):
            result = obj.public()
            self.assertEqual(result['origin'], pocket_before['origin'])
            self.assertEqual((result['revision'], result['provenance'], result['stats_current']),
                             (revision, provenance, current))
            self.assertEqual(result['view']['equipment_items'], [0, 65535, 4321])
            self.assertEqual((result['view']['budget'], result['view']['record91']), (37, 91))
        self.assertEqual(active.public()['view']['equipment_durations'], [0, 0xffffffff, 42])
        view = recalled.public()['view']
        self.assertEqual((view['storage'], view['slot']), (1, 19))
        self.assertEqual(view['stats'], list(range(200, 214)))
        self.assertEqual((view['hp'], view['max_hp'], view['synergy']), (210, 212, 255))
        self.assertEqual(view['equipment_durations'], [9, 8, 7])

    def test_all_cross_storage_addresses_and_zero_maximum_durations(self):
        for pocket_slot in range(20):
            source = PetView.from_packet(packet(1, pocket_slot))
            for active_slot in range(3):
                active = source.converted(0, active_slot, (0, 0, 0))
                self.assertEqual(active.public()['view']['slot'], active_slot)
                recalled = active.converted(1, pocket_slot, (0xffffffff,) * 3)
                self.assertEqual(recalled.public()['view']['slot'], pocket_slot)
                self.assertEqual(recalled.public()['view']['equipment_durations'], [0xffffffff] * 3)

    def test_same_storage_moves_and_bad_addresses_are_atomic(self):
        for storage, slot in ((0, 2), (1, 19)):
            source = PetView.from_packet(packet(storage, slot))
            before = source.public()
            addresses = [(storage, 0), (storage, slot), (0, 3), (1, 20), (0, -1), (1, -1)]
            bad_values = [-1, 2, 256, True, False, 0.0, '0', None, [], {}]
            addresses += [(value, 0) for value in bad_values]
            addresses += [(1 - storage, value) for value in bad_values if type(value) is not int or value not in (2,)]
            for target_storage, target_slot in addresses:
                with self.subTest(address=(target_storage, target_slot)), self.assertRaises(ValueError):
                    source.converted(target_storage, target_slot, [1, 2, 3])
                self.assertEqual(source.public(), before)

    def test_unknown_equipment_slot_counts_parse_but_never_convert(self):
        for count in range(256):
            if count <= 3:
                continue
            for storage in (0, 1):
                source = PetView.from_packet(packet(storage, 0, count))
                before = source.public()
                self.assertEqual(before['view']['equipment_slots'], count)
                with self.subTest(count=count, storage=storage), self.assertRaises(ValueError):
                    source.converted(1 - storage, 0, [0, 0, 0])
                self.assertEqual(source.public(), before)

    def test_bad_duration_sequences_and_each_element_are_atomic(self):
        source = PetView.from_packet(packet())
        before = source.public()
        invalid = [None, True, 3, '123', b'123', bytearray(3), {0: 1, 1: 2, 2: 3},
                   {1, 2, 3}, iter([1, 2, 3]), [], [1, 2], [1, 2, 3, 4]]
        for index in range(3):
            for bad in (-1, 1 << 32, True, False, 1.0, '1', None, [], {}):
                values = [0, 0, 0]
                values[index] = bad
                invalid.append(values)
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                source.converted(0, 0, value)
            self.assertEqual(source.public(), before)

    def test_stats_only_active_and_full_u8_synergy_u16_boundaries(self):
        pocket = PetView.from_packet(packet())
        with self.assertRaises(ValueError):
            pocket.updated_stats([0] * 14, 0)
        active = PetView.from_packet(packet(0, 0))
        for synergy in range(256):
            updated = active.updated_stats((0, 65535) * 7, synergy).public()
            self.assertEqual(updated['view']['stats'], [0, 65535] * 7)
            self.assertEqual(updated['view']['synergy'], synergy)
            self.assertEqual((updated['view']['hp'], updated['view']['max_hp']), (0, 0))
        self.assertEqual(active.updated_stats([65535] * 14, 0).public()['view']['hp'], 65535)

    def test_invalid_stats_and_synergy_are_atomic(self):
        source = PetView.from_packet(packet(0, 1))
        before = source.public()
        invalid = [None, True, 14, '0' * 14, bytes(14), bytearray(14), {},
                   set(range(14)), iter(range(14)), [], list(range(13)), list(range(15))]
        for index in range(14):
            for bad in (-1, 65536, True, False, 1.0, '1', None, [], {}):
                values = [0] * 14
                values[index] = bad
                invalid.append(values)
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                source.updated_stats(value, 0)
            self.assertEqual(source.public(), before)
        for value in (-1, 256, True, False, 1.0, '1', None, [], {}):
            with self.subTest(synergy=value), self.assertRaises(ValueError):
                source.updated_stats([0] * 14, value)
            self.assertEqual(source.public(), before)

    def test_bc_changes_only_stats_hp_and_synergy_even_when_values_repeat(self):
        active = PetView.from_packet(packet(0, 0, 255))
        before = active.public()
        stats = [65535] * 12 + [0, 1]  # Preserve wire values; no local HP clamp.
        updated = active.updated_stats(stats, 0)
        expected = active.public()
        expected['view'].update(stats=stats, hp=65535, max_hp=0, synergy=0)
        expected.update(revision=1, provenance='stats', stats_current=True)
        self.assertEqual(updated.public(), expected)
        repeated = updated.updated_stats(stats, 0)
        expected['revision'] = 2
        self.assertEqual(repeated.public(), expected)
        self.assertIsNot(repeated, updated)
        self.assertEqual(active.public(), before)

    def test_conversion_changes_only_address_and_durations(self):
        source = PetView.from_packet(packet())
        expected = source.public()
        converted = source.converted(0, 2, [11, 12, 13])
        expected['view'].update(storage=0, slot=2, equipment_durations=[11, 12, 13])
        expected.update(revision=1, provenance='conversion', stats_current=False)
        self.assertEqual(converted.public(), expected)

    def test_bd_updates_only_one_stat_and_derived_vitals(self):
        active = PetView.from_packet(packet(0, 2))
        before = active.public()
        for index in range(14):
            for value in (0, 0xffff):
                with self.subTest(index=index, value=value):
                    expected = active.public()
                    expected['view']['stats'][index] = value
                    expected['view']['hp'] = expected['view']['stats'][10]
                    expected['view']['max_hp'] = expected['view']['stats'][12]
                    expected.update(revision=1, provenance='stat_delta')
                    updated = active.updated_stat(index, value)
                    self.assertEqual(updated.public(), expected)
                    repeated = updated.updated_stat(index, value)
                    expected['revision'] = 2
                    self.assertEqual(repeated.public(), expected)
                    exposed = updated.public()
                    exposed['view']['stats'].clear()
                    exposed['origin'].clear()
                    self.assertEqual(repeated.public(), expected)
                    self.assertEqual(active.public(), before)

    def test_bd_never_promotes_partial_stats_even_after_all_indices(self):
        pocket = PetView.from_packet(packet())
        active = pocket.converted(0, 0, [0, 0, 0])
        with patch('pet_view.pet_entry', side_effect=AssertionError('67 parser reused')):
            for index in range(14):
                active = active.updated_stat(index, 600 + index)
                self.assertFalse(active.stats_current)
            recalled = active.converted(1, 19, [1, 2, 3])
            summoned = recalled.converted(0, 2, [4, 5, 6])
        self.assertEqual(summoned.public()['view']['stats'], list(range(600, 614)))
        self.assertEqual(summoned.public()['view']['hp'], 610)
        self.assertEqual(summoned.public()['view']['max_hp'], 612)
        self.assertEqual(summoned.public()['origin'], pocket.public()['origin'])
        full = summoned.updated_stats([65535] * 14, 17)
        self.assertTrue(full.updated_stat(10, 0).stats_current)
        self.assertEqual(full.updated_stat(10, 0).public()['view']['synergy'], 17)

    def test_bd_requires_active_and_strict_index_value_without_mutation(self):
        pocket = PetView.from_packet(packet())
        with self.assertRaises(ValueError):
            pocket.updated_stat(10, 0)
        active = PetView.from_packet(packet(0, 0))
        before = active.public()
        class IntegerSubclass(int):
            pass
        for bad in (-1, 14, 255, 65536, True, False, 1.0, '1', None, [], {}, IntegerSubclass(1)):
            with self.subTest(index=bad), self.assertRaises(ValueError):
                active.updated_stat(bad, 0)
            self.assertEqual(active.public(), before)
        for bad in (-1, 65536, True, False, 1.0, '1', None, [], {}, IntegerSubclass(1)):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                active.updated_stat(0, bad)
            self.assertEqual(active.public(), before)

    def test_public_arrays_origin_and_input_buffer_are_independent(self):
        buffer = bytearray(packet())
        source = PetView.from_packet(buffer)
        expected = source.public()
        buffer[:] = bytes(len(buffer))
        exported = source.public()
        exported['origin'].update(record_hex='fake', raw_hash='fake', slot=0)
        exported['view']['stats'][0] = -1
        exported['view']['equipment_items'][0] = -1
        exported['view']['equipment_durations'][0] = -1
        exported['view']['storage'] = 9
        exported['revision'] = 900
        self.assertEqual(source.public(), expected)
        derived = source.converted(0, 0, [1, 2, 3])
        exposed = derived.public()
        exposed['view']['stats'].clear()
        exposed['origin'].clear()
        self.assertEqual(source.public(), expected)
        self.assertEqual(len(derived.public()['view']['stats']), 14)
        with self.assertRaises(FrozenInstanceError):
            source.revision = 100
        with self.assertRaises(TypeError):
            source._origin['raw_hash'] = 'fake'

    def test_equal_records_are_independent_and_new_packets_reset_origin(self):
        first = PetView.from_packet(packet())
        second = PetView.from_packet(packet())
        self.assertIsNot(first, second)
        self.assertNotEqual(first, second)
        self.assertEqual(first.public(), second.public())
        derived = first.converted(0, 0, [5, 6, 7]).updated_stats([0] * 14, 0)
        replacement = PetView.from_packet(packet(0, 0))
        self.assertNotEqual(derived.public()['origin'], replacement.public()['origin'])
        self.assertEqual(replacement.public()['revision'], 0)
        self.assertEqual(replacement.public()['provenance'], 'packet')
        self.assertTrue(replacement.public()['stats_current'])
        self.assertNotIn('serial', replacement.public()['view'])
        self.assertEqual(second.public()['revision'], 0)

    def test_conversions_and_stats_never_reparse_or_manufacture_67(self):
        source = PetView.from_packet(packet())
        with patch('pet_view.pet_entry', side_effect=AssertionError('67 parser reused')):
            active = source.converted(0, 2, [0, 1, 2])
            stats = active.updated_stats([0] * 14, 255)
            recalled = stats.converted(1, 19, [3, 4, 5])
        self.assertEqual(recalled.public()['origin'], source.public()['origin'])

    def test_control_codec_output_fits_projection_without_lifecycle_claims(self):
        source = PetView.from_packet(packet())
        summon = parse_pet_control(struct.pack('<BBB3I', 0x8f, 1, 2, 10, 20, 30))
        active = source.converted(0, summon['active_slot'], summon['equipment_durations'])
        bc = parse_pet_control(struct.pack('<BB14HB', 0xbc, 2, *range(14), 200))
        refreshed = active.updated_stats(bc['stats'], bc['synergy'])
        recall = parse_pet_control(struct.pack('<BBB3I', 0x8e, 2, 19, 7, 8, 9))
        recalled = refreshed.converted(1, recall['pocket_slot'], recall['equipment_durations'])
        self.assertEqual(recalled.public()['view']['synergy'], 200)
        self.assertFalse(recalled.public()['stats_current'])
        self.assertNotIn('success', recalled.public())


if __name__ == '__main__':
    unittest.main()
