"""Synthetic offline T107 vectors; no game or lifecycle acceptance claims."""
import _paths
import struct
import unittest

from pet_control import (parse_pet_control, pocket_move_request, recall_request,
                         summon_request)


def conversion(opcode, active=2, pocket=19, durations=(0, 1, 0xffffffff)):
    indices = (active, pocket) if opcode == 0x8e else (pocket, active)
    return struct.pack('<BBB3I', opcode, *indices, *durations)


def stats_frame(active=2, stats=tuple(range(14)), synergy=255):
    return struct.pack('<BB14HB', 0xbc, active, *stats, synergy)


FRAMES = (b'\x53\x02', conversion(0x8e), conversion(0x8f),
          b'\x90\x13', b'\x91\x13', stats_frame(), b'\xbd\x02\x0a\x34\x12')


class PetControlRequestTests(unittest.TestCase):
    def test_literal_boundaries_and_order(self):
        self.assertEqual(summon_request(0, 0).hex(), '8d0000')
        self.assertEqual(summon_request(19, 2).hex(), '8d1302')
        self.assertEqual(recall_request(0).hex(), '8c00')
        self.assertEqual(recall_request(2).hex(), '8c02')
        self.assertEqual(pocket_move_request(0, 19).hex(), '83010013')
        self.assertEqual(pocket_move_request(19, 0).hex(), '83011300')

    def test_all_valid_slot_combinations(self):
        for pocket in range(20):
            for active in range(3):
                self.assertEqual(summon_request(pocket, active), bytes((0x8d, pocket, active)))
            for target in range(20):
                if target != pocket:
                    self.assertEqual(pocket_move_request(pocket, target),
                                     bytes((0x83, 1, pocket, target)))
        for active in range(3):
            self.assertEqual(recall_request(active), bytes((0x8c, active)))

    def test_every_same_source_target_rejected(self):
        for slot in range(20):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                pocket_move_request(slot, slot)

    def test_pocket_arguments_reject_types_and_ranges(self):
        for bad in (-1, 20, 255, 256, 1 << 64, True, False, 0.0, 19.0,
                    '1', b'1', None, [], {}, float('nan')):
            for encode in (lambda v: summon_request(v, 0),
                           lambda v: pocket_move_request(v, 1),
                           lambda v: pocket_move_request(1, v)):
                with self.subTest(bad=bad, encode=encode), self.assertRaises(ValueError):
                    encode(bad)

    def test_active_arguments_reject_types_and_ranges(self):
        for bad in (-1, 3, 19, 255, 256, 1 << 64, True, False, 0.0, 2.0,
                    '1', b'1', None, [], {}, float('nan')):
            for encode in (lambda v: summon_request(0, v), recall_request):
                with self.subTest(bad=bad, encode=encode), self.assertRaises(ValueError):
                    encode(bad)

    def test_recall_has_no_destination_and_move_has_no_count(self):
        with self.assertRaises(TypeError):
            recall_request(0, 19)
        with self.assertRaises(TypeError):
            pocket_move_request(0, 19, 1)


class PetControlEventTests(unittest.TestCase):
    def test_literal_conversions_preserve_reversed_indices_and_u32_endian(self):
        for opcode, literal, kind in (
                (0x8e, '8e021378563412efcdab90ffffffff', 'recall_conversion'),
                (0x8f, '8f130278563412efcdab90ffffffff', 'summon_conversion')):
            self.assertEqual(parse_pet_control(bytes.fromhex(literal)), {
                'opcode': opcode, 'kind': kind, 'active_slot': 2, 'pocket_slot': 19,
                'equipment_durations': (0x12345678, 0x90abcdef, 0xffffffff),
            })

    def test_reversed_indices_stay_meaningful_when_both_are_in_range(self):
        for opcode in (0x8e, 0x8f):
            event = parse_pet_control(conversion(opcode, active=1, pocket=2))
            reverse = parse_pet_control(conversion(opcode, active=2, pocket=1))
            self.assertEqual((event['active_slot'], event['pocket_slot']), (1, 2))
            self.assertEqual((reverse['active_slot'], reverse['pocket_slot']), (2, 1))
            self.assertNotEqual(event, reverse)

    def test_simple_events_have_explicit_kinds_and_domains(self):
        for opcode, kind, field, slot in (
                (0x53, 'active_removed', 'active_slot', 2),
                (0x90, 'summon_level_rejected', 'pocket_slot', 19),
                (0x91, 'pocket_removed', 'pocket_slot', 19)):
            self.assertEqual(parse_pet_control(bytes((opcode, slot))),
                             {'opcode': opcode, 'kind': kind, field: slot})

    def test_all_valid_response_slots(self):
        for active in range(3):
            self.assertEqual(parse_pet_control(bytes((0x53, active)))['active_slot'], active)
            self.assertEqual(parse_pet_control(stats_frame(active))['active_slot'], active)
            for pocket in range(20):
                for opcode in (0x8e, 0x8f):
                    event = parse_pet_control(conversion(opcode, active, pocket))
                    self.assertEqual((event['active_slot'], event['pocket_slot']), (active, pocket))
        for pocket in range(20):
            for opcode in (0x90, 0x91):
                self.assertEqual(parse_pet_control(bytes((opcode, pocket)))['pocket_slot'], pocket)

    def test_all_three_duration_fields_preserve_full_u32(self):
        for durations in ((0, 0, 0), (0xffffffff,) * 3,
                          (0xffffffff, 0, 0), (0, 0xffffffff, 0), (0, 0, 0xffffffff)):
            for opcode in (0x8e, 0x8f):
                self.assertEqual(parse_pet_control(conversion(opcode, durations=durations))[
                    'equipment_durations'], durations)

    def test_pet_bc_preserves_fourteen_unnamed_u16_and_full_synergy(self):
        stats = (0, 0xffff, 0x1234, 0xabcd) + tuple(range(10))
        for synergy in range(256):
            self.assertEqual(parse_pet_control(stats_frame(stats=stats, synergy=synergy)), {
                'opcode': 0xbc, 'kind': 'active_stats', 'active_slot': 2,
                'stats': stats, 'synergy': synergy,
            })
        self.assertEqual(parse_pet_control(stats_frame(stats=(0xffff,) * 14))['stats'],
                         (0xffff,) * 14)

    def test_bd_all_owner_slots_indices_and_u16_boundaries(self):
        for active in range(3):
            for index in range(14):
                for value in (0, 1, 0x1234, 0xffff):
                    body = struct.pack('<BBBH', 0xbd, active, index, value)
                    self.assertEqual(parse_pet_control(body), {
                        'opcode': 0xbd, 'kind': 'active_stat_delta',
                        'active_slot': active, 'index': index, 'value': value,
                    })
        self.assertEqual(parse_pet_control(bytes.fromhex('bd020a3412'))['value'], 0x1234)

    def test_bd_rejects_other_actors_invalid_indices_and_seven_byte_layout(self):
        invalid = [bytes((0xbd, actor, 10, 0, 0)) for actor in range(3, 256)]
        invalid += [bytes((0xbd, 0, index, 0, 0)) for index in range(14, 256)]
        invalid += [bytes((0xbd, actor, 10, 0, 0, 0, 0)) for actor in range(5)]
        for body in invalid:
            with self.subTest(body=body.hex()), self.assertRaises(ValueError):
                parse_pet_control(body)

    def test_every_truncation_and_trailing_byte_rejected(self):
        for body in FRAMES:
            for length in range(len(body)):
                if body[0] == 0x8f and length in (3, 7, 11):
                    continue
                with self.subTest(opcode=body[0], length=length), self.assertRaises(ValueError):
                    parse_pet_control(body[:length])
            for tail in (b'\0', b'\0' * 4, b'\0' * 120):
                with self.subTest(opcode=body[0], tail=len(tail)), self.assertRaises(ValueError):
                    parse_pet_control(body + tail)

    def test_conversion_unsupported_equipment_counts_rejected(self):
        for opcode in (0x8e, 0x8f):
            for count in ((0, 1, 2, 4, 5, 20) if opcode == 0x8e else (4, 5, 20)):
                with self.subTest(opcode=opcode, count=count), self.assertRaises(ValueError):
                    parse_pet_control(bytes((opcode, 0, 0)) + b'\0' * (4 * count))

    def test_every_invalid_active_and_pocket_index_rejected(self):
        for active in range(3, 256):
            for body in (bytes((0x53, active)), stats_frame(active),
                         conversion(0x8e, active=active), conversion(0x8f, active=active)):
                with self.subTest(opcode=body[0], active=active), self.assertRaises(ValueError):
                    parse_pet_control(body)
        for pocket in range(20, 256):
            for body in (bytes((0x90, pocket)), bytes((0x91, pocket)),
                         conversion(0x8e, pocket=pocket), conversion(0x8f, pocket=pocket)):
                with self.subTest(opcode=body[0], pocket=pocket), self.assertRaises(ValueError):
                    parse_pet_control(body)

    def test_unknown_opcodes_rejected_at_each_known_width(self):
        for opcode in set(range(256)) - {0x53, 0x8e, 0x8f, 0x90, 0x91, 0xa4, 0xbc, 0xbd}:
            for width in (2, 5, 15, 31):
                with self.subTest(opcode=opcode, width=width), self.assertRaises(ValueError):
                    parse_pet_control(bytes((opcode,)) + b'\0' * (width - 1))

    def test_wrong_body_types_rejected_consistently_with_equipment(self):
        for bad in (None, True, False, 2, 2.0, '', '5300', [0x53, 0],
                    (0x53, 0), {}, memoryview(b'\x53\0'), b'', bytearray()):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_pet_control(bad)

    def test_player_bc_is_not_accepted_as_pet_stats(self):
        for body in (stats_frame(active=3), b'\xbc\x03' + b'\0' * 31,
                     b'\xbc\x00' + b'\0' * 31):
            with self.subTest(body=body.hex()), self.assertRaises(ValueError):
                parse_pet_control(body)

    def test_inputs_unchanged_and_outputs_do_not_alias_buffers_or_each_other(self):
        for frame in FRAMES:
            body = bytearray(frame)
            event = parse_pet_control(body)
            other = parse_pet_control(body)
            self.assertEqual(bytes(body), frame)
            body[:] = b'\0' * len(body)
            self.assertEqual(event, other)
            event['kind'] = 'local change'
            self.assertEqual(other, parse_pet_control(frame))
            self.assertTrue(all(isinstance(value, (int, str, tuple)) for value in other.values()))
            for field in ('equipment_durations', 'stats'):
                if field in other:
                    with self.assertRaises(TypeError):
                        other[field][0] = 1


if __name__ == '__main__':
    unittest.main()
