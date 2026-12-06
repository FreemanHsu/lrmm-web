"""Offline synthetic 98/99/9A vectors; no real identity or game connection."""
import _paths
import struct
import unittest

from skill_cast import self_heal_request, skill_alarm, skill_broadcast


def alarm(caster=3, target=3, entity=22, result=1, skill=6, value=0):
    return struct.pack('<BHBHH', 0x99, caster << 13 | target << 10 | entity,
                       result, skill, value)


def broadcast(source_kind=3, source=22, target_kind=3, target=22,
              result=1, skill=6, value=0, level=5):
    return struct.pack('<BHHBHHB', 0x9a, source_kind << 13 | source,
                       target_kind << 13 | target, result, skill, value, level)


class SelfHealRequestTests(unittest.TestCase):
    def test_literal_fabricated_identity_vector(self):
        # Deliberately fabricated uid 0x12345678 and character slot 2.
        self.assertEqual(self_heal_request(22, bytes.fromhex('7856341202')),
                         bytes.fromhex('9803060316007856341202'))

    def test_entity_boundaries_and_fixed_action(self):
        for entity in (0, 1, 255, 256, 1023):
            with self.subTest(entity=entity):
                result = self_heal_request(entity, b'\0' * 5)
                self.assertIs(type(result), bytes)
                self.assertEqual(result[:4], b'\x98\x03\x06\x03')
                self.assertEqual(result[4:6], entity.to_bytes(2, 'little'))
                self.assertEqual(result[6:], b'\0' * 5)
                self.assertEqual(len(result), 11)

    def test_identity_is_opaque_five_bytes(self):
        for identity in (b'\0' * 5, b'\xff' * 5, b'\x01\x02\x03\x04\xff'):
            with self.subTest(identity=identity):
                self.assertEqual(self_heal_request(0, identity)[6:], identity)

    def test_invalid_entity_types_and_ranges(self):
        class IntSubclass(int):
            pass
        for entity in (True, False, 0.0, '22', None, [], IntSubclass(22),
                       -1, 1024, 65535, 2 ** 64):
            with self.subTest(entity=entity), self.assertRaises(ValueError):
                self_heal_request(entity, b'\0' * 5)

    def test_identity_requires_exact_bytes_and_length_without_leaking_it(self):
        class BytesSubclass(bytes):
            pass
        for identity in (None, True, 5, '', 'ABCDE', list(b'ABCDE'),
                         bytearray(b'ABCDE'), memoryview(b'ABCDE'),
                         BytesSubclass(b'ABCDE'), b'', b'ABCD', b'ABCDEF'):
            with self.subTest(input_type=type(identity).__name__):
                with self.assertRaises(ValueError) as caught:
                    self_heal_request(22, identity)
                self.assertEqual(str(caught.exception),
                                 'Invalid self-heal identity type or length')


class SkillAlarmTests(unittest.TestCase):
    def test_literal_vector_and_exact_exported_fields(self):
        self.assertEqual(skill_alarm(bytes.fromhex('99166c0106000000')), {
            'caster_kind': 3, 'target_kind': 3, 'target_id': 22,
            'raw_result': 1, 'skill': 6})

    def test_all_valid_kinds_entity_and_skill_boundaries(self):
        for caster in range(4):
            for target in range(5):
                for entity in (0, 1, 255, 256, 1023):
                    for skill in (1, 6, 17, 31):
                        parsed = skill_alarm(alarm(caster, target, entity, skill=skill))
                        self.assertEqual(parsed, {'caster_kind': caster,
                            'target_kind': target, 'target_id': entity,
                            'raw_result': 1, 'skill': skill})

    def test_invalid_kinds_and_skill_ids(self):
        invalid = [alarm(caster=k) for k in range(4, 8)]
        invalid += [alarm(target=k) for k in range(5, 8)]
        invalid += [alarm(skill=s) for s in (0, 32, 255, 256, 65535)]
        for packet in invalid:
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                skill_alarm(packet)

    def test_all_result_codes_retained_without_classification_or_value(self):
        for result in range(256):
            expected = skill_alarm(alarm(result=result))
            self.assertEqual(expected['raw_result'], result)
            self.assertEqual(set(expected), {'caster_kind', 'target_kind',
                                            'target_id', 'raw_result', 'skill'})
            for value in (0, 1, 0x1234, 0xffff):
                self.assertEqual(skill_alarm(alarm(result=result, value=value)), expected)

    def test_error_messages_do_not_export_ignored_value(self):
        for value in (0, 0x1234, 0xffff):
            for result in (1, 2, 4, 14, 254):
                with self.assertRaises(ValueError) as caught:
                    skill_alarm(alarm(result=result, skill=0, value=value))
                self.assertEqual(str(caught.exception), 'Invalid skill reply skill ID')


class SkillBroadcastTests(unittest.TestCase):
    def test_literal_vector_and_exact_exported_fields(self):
        self.assertEqual(skill_broadcast(bytes.fromhex('9a16601660010600000005')), {
            'source_kind': 3, 'source_id': 22, 'target_kind': 3, 'target_id': 22,
            'raw_result': 1, 'skill': 6, 'level': 5})

    def test_distinct_source_target_and_full_13_bit_ids(self):
        for kind in range(5):
            for entity in (0, 1, 1023, 1024, 4095, 8191):
                parsed = skill_broadcast(broadcast(kind, entity, 4 - kind, 8191 - entity))
                self.assertEqual((parsed['source_kind'], parsed['source_id']), (kind, entity))
                self.assertEqual((parsed['target_kind'], parsed['target_id']),
                                 (4 - kind, 8191 - entity))

    def test_same_packed_word_has_different_99_and_9a_meanings(self):
        # 0x6fff is caster3 / target3 / id1023 in 99, kind3 / id4095 in 9A.
        own = skill_alarm(bytes.fromhex('99ff6f0106000000'))
        effect = skill_broadcast(bytes.fromhex('9aff6fff6f010600000005'))
        self.assertEqual((own['caster_kind'], own['target_kind'], own['target_id']),
                         (3, 3, 1023))
        self.assertEqual((effect['source_kind'], effect['source_id'], effect['target_id']),
                         (3, 4095, 4095))

    def test_raw_u8_level_and_result_with_skill_boundaries(self):
        for raw in range(256):
            for skill in (1, 6, 17, 31):
                parsed = skill_broadcast(broadcast(result=raw, skill=skill, level=raw))
                self.assertEqual((parsed['raw_result'], parsed['level'], parsed['skill']),
                                 (raw, raw, skill))

    def test_value_omitted_for_success_and_other_results(self):
        for result in (0, 1, 2, 4, 14, 254, 255):
            expected = skill_broadcast(broadcast(result=result))
            for value in (0, 1, 0x1234, 65535):
                self.assertEqual(skill_broadcast(broadcast(result=result, value=value)), expected)

    def test_invalid_kinds_and_skill_ids(self):
        invalid = [broadcast(source_kind=k) for k in range(5, 8)]
        invalid += [broadcast(target_kind=k) for k in range(5, 8)]
        invalid += [broadcast(skill=s) for s in (0, 32, 255, 256, 65535)]
        for packet in invalid:
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                skill_broadcast(packet)


class ReplyValidationTests(unittest.TestCase):
    def test_all_truncations_and_trailing_bytes(self):
        for parse, packet in ((skill_alarm, alarm()), (skill_broadcast, broadcast())):
            for bad in [packet[:n] for n in range(len(packet))] + [packet + b'\0', packet * 2]:
                with self.subTest(parser=parse.__name__, length=len(bad)), self.assertRaises(ValueError):
                    parse(bad)

    def test_all_wrong_opcodes(self):
        for parse, packet in ((skill_alarm, alarm()), (skill_broadcast, broadcast())):
            for opcode in range(256):
                if opcode != packet[0]:
                    with self.subTest(parser=parse.__name__, opcode=opcode), self.assertRaises(ValueError):
                        parse(bytes((opcode,)) + packet[1:])

    def test_wrong_types_are_not_coerced(self):
        for parse, packet in ((skill_alarm, alarm()), (skill_broadcast, broadcast())):
            for bad in (None, True, False, 8, 11.0, '', packet.hex(), list(packet),
                        tuple(packet), memoryview(packet), {}):
                with self.subTest(parser=parse.__name__, input_type=type(bad).__name__), self.assertRaises(ValueError):
                    parse(bad)

    def test_bytearray_not_mutated_or_retained(self):
        for parse, packet in ((skill_alarm, alarm()), (skill_broadcast, broadcast())):
            mutable = bytearray(packet)
            expected = parse(packet)
            parsed = parse(mutable)
            self.assertEqual(bytes(mutable), packet)
            mutable[:] = b'\xff' * len(mutable)
            self.assertEqual(parsed, expected)
            parsed['skill'] = 31
            self.assertEqual(parse(packet), expected)


if __name__ == '__main__':
    unittest.main()
