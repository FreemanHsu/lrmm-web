"""T1124 fixed synthetic wire vectors, not live equipment/restore evidence."""
import _paths
import unittest

from pet_equipment import equip_request, unequip_request, parse_pet_equipment, parse_pocket_pet_stats

EQUIP = bytes.fromhex('4e1302341278563412')
REMOVE = bytes.fromhex('4c011302ff')
TIMER = bytes.fromhex('3d000202efcdab90')
FAILURE = bytes.fromhex('4bffff')
STATS = bytes.fromhex('bc1d0000010000013412ffff020003000400050006000700080009000a00ff')
EXPECTED_STATS = [0, 1, 256, 0x1234, 65535, 2, 3, 4, 5, 6, 7, 8, 9, 10]


class PetEquipmentRequestTests(unittest.TestCase):
    def test_literal_request_order_and_boundaries(self):
        self.assertEqual(equip_request(0, 0, 0), b'\x4f\x00\x00\x00')
        self.assertEqual(equip_request(19, 2, 79).hex(), '4f13024f')
        self.assertEqual(equip_request(5, 1, 23).hex(), '4f050117')
        self.assertIs(type(equip_request(0, 0, 0)), bytes)

    def test_all_legal_slots(self):
        for pocket in range(20):
            for equipment in range(3):
                for bag in range(80):
                    self.assertEqual(equip_request(pocket, equipment, bag),
                                     bytes((0x4f, pocket, equipment, bag)))

    def test_no_coercion_or_out_of_range_arguments(self):
        for index, maximum in enumerate((19, 2, 79)):
            for bad in (-1, maximum + 1, 255, 256, 1 << 64, True, False,
                        0.0, float('nan'), '0', b'0', None, [], {}):
                args = [0, 0, 0]
                args[index] = bad
                with self.subTest(index=index, bad=bad), self.assertRaises(ValueError):
                    equip_request(*args)

    def test_no_implicit_or_extra_request_arguments(self):
        for args in ((), (0,), (0, 0), (0, 0, 0, 0)):
            with self.assertRaises(TypeError):
                equip_request(*args)


class PetUnequipRequestTests(unittest.TestCase):
    def test_exact_three_bytes_and_all_addresses(self):
        for pocket in range(20):
            for equipment in range(3):
                self.assertEqual(unequip_request(pocket, equipment), bytes((0x4d, pocket, equipment)))
        self.assertIs(type(unequip_request(19, 2)), bytes)

    def test_strict_types_bounds_and_no_bag_argument(self):
        for index, maximum in enumerate((19, 2)):
            for bad in (-1, maximum + 1, 256, True, False, 0.0, '0', None, [], {}):
                args = [0, 0]
                args[index] = bad
                with self.subTest(index=index, bad=bad), self.assertRaises(ValueError):
                    unequip_request(*args)
        for args in ((), (0,), (0, 0, 0)):
            with self.assertRaises(TypeError):
                unequip_request(*args)


class PetEquipmentEventTests(unittest.TestCase):
    def test_exact_event_shapes(self):
        for literal, expected in (
            (EQUIP, {'opcode': 0x4e, 'pocket_slot': 19, 'equipment_slot': 2,
                     'item': 0x1234, 'duration': 0x12345678}),
            (REMOVE, {'opcode': 0x4c, 'storage': 1, 'slot': 19,
                      'equipment_slot': 2, 'reason': 255}),
            (TIMER, {'opcode': 0x3d, 'storage': 0, 'slot': 2,
                     'equipment_slot': 2, 'duration': 0x90abcdef}),
            (FAILURE, {'opcode': 0x4b, 'kind': 255, 'code': 255}),
        ):
            with self.subTest(literal=literal.hex()):
                self.assertEqual(parse_pet_equipment(literal), expected)

    def test_wire_zero_and_maximum_are_not_profile_rules(self):
        for literal, item, duration in (('4e0000000000000000', 0, 0),
                                        ('4e0000ffffffffffff', 65535, 0xffffffff)):
            result = parse_pet_equipment(bytes.fromhex(literal))
            self.assertEqual((result['item'], result['duration']), (item, duration))
        for value in (0, 0xffffffff):
            frame = bytes((0x3d, 1, 19, 2)) + value.to_bytes(4, 'little')
            self.assertEqual(parse_pet_equipment(frame)['duration'], value)

    def test_all_failure_values_are_preserved_not_classified(self):
        for kind in range(256):
            for code in range(256):
                self.assertEqual(parse_pet_equipment(bytes((0x4b, kind, code))),
                                 {'opcode': 0x4b, 'kind': kind, 'code': code})

    def test_all_storage_addresses_and_reason_values(self):
        for storage, count in ((0, 3), (1, 20)):
            for slot in range(count):
                for equipment in range(3):
                    for reason in range(256):
                        frame = bytes((0x4c, storage, slot, equipment, reason))
                        self.assertEqual(parse_pet_equipment(frame), {
                            'opcode': 0x4c, 'storage': storage, 'slot': slot,
                            'equipment_slot': equipment, 'reason': reason})
                    timer = bytes((0x3d, storage, slot, equipment)) + b'\xff' * 4
                    self.assertEqual(parse_pet_equipment(timer)['duration'], 0xffffffff)

    def test_invalid_equipment_and_storage_addresses(self):
        bad_frames = ['4e1400000000000000', '4e0003000000000000',
                      '4eff00000000000000', '4e00ff000000000000']
        for opcode, tail in ((0x4c, b'\0'), (0x3d, b'\0' * 4)):
            for storage, slot, equipment in ((2, 0, 0), (255, 0, 0), (0, 3, 0),
                                             (0, 19, 0), (1, 20, 0), (1, 255, 0),
                                             (0, 0, 3), (1, 19, 255)):
                bad_frames.append((bytes((opcode, storage, slot, equipment)) + tail).hex())
        for literal in bad_frames:
            with self.subTest(literal=literal), self.assertRaises(ValueError):
                parse_pet_equipment(bytes.fromhex(literal))

    def test_mutable_input_and_independent_results(self):
        for frame in (EQUIP, REMOVE, TIMER, FAILURE):
            buffer = bytearray(frame)
            first = parse_pet_equipment(buffer)
            expected = parse_pet_equipment(frame)
            buffer[:] = bytes(len(buffer))
            self.assertEqual(first, expected)
            first['opcode'] = -1
            self.assertEqual(parse_pet_equipment(frame), expected)


class PocketStatsTests(unittest.TestCase):
    def test_literal_stats_shape_endianness_and_all_actors(self):
        for actor in range(10, 30):
            frame = STATS[:1] + bytes([actor]) + STATS[2:]
            self.assertEqual(parse_pocket_pet_stats(frame), {
                'opcode': 0xbc, 'pocket_slot': actor - 10,
                'stats': EXPECTED_STATS, 'synergy': 255})

    def test_every_nonpocket_actor_rejected(self):
        for actor in set(range(256)) - set(range(10, 30)):
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                parse_pocket_pet_stats(STATS[:1] + bytes([actor]) + STATS[2:])
        with self.assertRaises(ValueError):
            parse_pocket_pet_stats(b'\xbc\x03' + bytes(31))  # Hero layout: 33B.

    def test_stats_zero_and_maximum_values(self):
        for byte, value in ((0, 0), (255, 65535)):
            self.assertEqual(parse_pocket_pet_stats(bytes((0xbc, 10)) + bytes([byte]) * 29),
                             {'opcode': 0xbc, 'pocket_slot': 0,
                              'stats': [value] * 14, 'synergy': byte})

    def test_stats_and_buffer_do_not_alias(self):
        buffer = bytearray(STATS)
        first, second = parse_pocket_pet_stats(buffer), parse_pocket_pet_stats(buffer)
        buffer[:] = bytes(len(buffer))
        first['stats'][0] = 999
        self.assertEqual(second['stats'], EXPECTED_STATS)
        self.assertEqual(parse_pocket_pet_stats(STATS), second)


class MalformedBodiesTests(unittest.TestCase):
    def test_reject_nonbytes_without_coercion(self):
        for parse, frame in ((parse_pet_equipment, EQUIP), (parse_pocket_pet_stats, STATS)):
            for bad in (None, True, False, 31, 31.0, frame.hex(), list(frame),
                        tuple(frame), memoryview(frame), {}, b'', bytearray()):
                with self.subTest(parse=parse.__name__, bad=bad), self.assertRaises(ValueError):
                    parse(bad)

    def test_every_truncation_and_trailing_byte(self):
        for parse, frames in ((parse_pet_equipment, (EQUIP, REMOVE, TIMER, FAILURE)),
                              (parse_pocket_pet_stats, (STATS,))):
            for frame in frames:
                for size in range(len(frame)):
                    with self.subTest(opcode=frame[0], size=size), self.assertRaises(ValueError):
                        parse(frame[:size])
                for extra in (b'\0', frame):
                    with self.assertRaises(ValueError):
                        parse(frame + extra)

    def test_no_other_opcodes_or_cross_parser_acceptance(self):
        for opcode in set(range(256)) - {0x4e, 0x4b, 0x4c, 0x3d}:
            with self.assertRaises(ValueError):
                parse_pet_equipment(bytes([opcode]) + EQUIP[1:])
        for opcode in set(range(256)) - {0xbc}:
            with self.assertRaises(ValueError):
                parse_pocket_pet_stats(bytes([opcode]) + STATS[1:])
        for frame in (STATS, bytes.fromhex('4d0000'), equip_request(0, 0, 0)):
            with self.assertRaises(ValueError):
                parse_pet_equipment(frame)


if __name__ == '__main__':
    unittest.main()
