"""Synthetic offline T723 vectors, never live server evidence."""
import _paths
import struct
import unittest

from skill_cast import fireball_request, fireball_damage_alarm, skill_alarm


def packet(caster=3, target=4, entity=22, result=1, skill=8, value=1234):
    return struct.pack('<BHBHH', 0x99, caster << 13 | target << 10 | entity,
                       result, skill, value)


class FireballCodecTests(unittest.TestCase):
    def test_fixed_request_all_monster_ids_no_identity(self):
        for entity in range(1024):
            encoded = fireball_request(entity)
            self.assertIs(type(encoded), bytes)
            self.assertEqual(encoded, bytes.fromhex('98030804')
                             + entity.to_bytes(2, 'little') + b'\0' * 5)

    def test_request_strict_id(self):
        class Integer(int):
            pass
        for value in (-1, 1024, 65535, True, False, 0.0, '22', None, [], Integer(22)):
            with self.subTest(value=value), self.assertRaises(ValueError):
                fireball_request(value)

    def test_success_damage_boundaries_and_generic_parser_unchanged(self):
        for entity in (0, 22, 1023):
            for damage in (0, 1, 255, 256, 1234, 65535):
                raw = packet(entity=entity, value=damage)
                expected = {'caster_kind': 3, 'target_kind': 4,
                            'target_id': entity, 'skill': 8, 'raw_result': 1}
                self.assertEqual(skill_alarm(raw), expected)
                self.assertEqual(fireball_damage_alarm(raw, 5), expected | {'damage': damage})

    def test_every_failure_tail_is_ignored(self):
        for result in set(range(256)) - {1}:
            for tail in (0, 1, 0x1234, 65535):
                raw = packet(result=result, value=tail)
                self.assertEqual(fireball_damage_alarm(raw, 5), skill_alarm(raw))

    def test_unrelated_valid_alarm_never_exposes_tail(self):
        for caster in range(4):
            for target in range(5):
                for skill in range(1, 32):
                    if (caster, target, skill) == (3, 4, 8):
                        continue
                    raw = packet(caster=caster, target=target, skill=skill)
                    self.assertEqual(fireball_damage_alarm(raw, 5), skill_alarm(raw))

    def test_strict_level_even_for_unrelated_or_failure(self):
        class Integer(int):
            pass
        for level in (-1, 0, 1, 4, 6, 255, True, 5.0, '5', None, [], Integer(5)):
            for raw in (packet(), packet(result=0), packet(skill=6)):
                with self.assertRaises(ValueError):
                    fireball_damage_alarm(raw, level)

    def test_packet_type_length_opcode_and_layout(self):
        raw = packet()
        invalid = [raw[:n] for n in range(8)] + [raw + b'\0', raw * 2]
        invalid += [bytes((op,)) + raw[1:] for op in range(256) if op != 0x99]
        invalid += [packet(caster=k) for k in range(4, 8)]
        invalid += [packet(target=k) for k in range(5, 8)]
        invalid += [packet(skill=k) for k in (0, 32, 255, 65535)]
        invalid += [None, True, 8, 8.0, raw.hex(), list(raw), memoryview(raw), {}]
        for malformed in invalid:
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                fireball_damage_alarm(malformed, 5)

    def test_mutable_packet_is_not_mutated_or_retained(self):
        raw = bytearray(packet())
        parsed = fireball_damage_alarm(raw, 5)
        self.assertEqual(raw, packet())
        raw[:] = b'\xff' * 8
        self.assertEqual(parsed['damage'], 1234)


if __name__ == '__main__':
    unittest.main()
