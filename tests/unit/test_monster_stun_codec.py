"""Offline synthetic wire vectors; no current configuration or live claims."""
import _paths
import struct
import unittest

from skill_cast import monster_stun_request, skill_alarm, skill_broadcast
from skill_effects import skill_effects


def alarm(result=1, value=65535):
    return skill_alarm(struct.pack('<BHBHH', 0x99, 3 << 13 | 4 << 10 | 22,
                                   result, 4, value))


class MonsterStunCodecTests(unittest.TestCase):
    def test_fixed_wire_and_bounds(self):
        self.assertEqual(monster_stun_request(22).hex(), '9803040416000000000000')
        for entity in (0, 1, 255, 256, 1023):
            self.assertEqual(monster_stun_request(entity),
                             b'\x98\x03\x04\x04' + entity.to_bytes(2, 'little') + bytes(5))
        for entity in (-1, 1024, 65535, True, False, 22.0, '22', None):
            with self.assertRaises(ValueError):
                monster_stun_request(entity)

    def test_all_results_omit_tail_in_99_and_9a(self):
        for result in range(256):
            for value in (0, 0x1234, 65535):
                self.assertEqual(alarm(result, value), {'caster_kind': 3,
                    'target_kind': 4, 'target_id': 22, 'skill': 4, 'raw_result': result})
                packet = struct.pack('<BHHBHHB', 0x9a, 3 << 13 | 4095,
                                     4 << 13 | 22, result, 4, value, 6)
                self.assertEqual(skill_broadcast(packet), {'source_kind': 3,
                    'source_id': 4095, 'target_kind': 4, 'target_id': 22,
                    'skill': 4, 'raw_result': result, 'level': 6})

    def test_real_structure_45_and_strict_lengths(self):
        packet = bytes.fromhex('45041600010204040b04')
        self.assertEqual(skill_effects(packet), {'kind': 4, 'entity': 22, 'action': 1,
            'effects': [{'skill': 4, 'effect': 4}, {'skill': 11, 'effect': 4}]})
        vectors = [(skill_effects, packet),
                   (skill_alarm, bytes.fromhex('991670010400ffff')),
                   (skill_broadcast, bytes.fromhex('9a16601680010400ffff06'))]
        for parse, wire in vectors:
            for bad in [wire[:n] for n in range(len(wire))] + [wire + b'\0', None, []]:
                with self.assertRaises(ValueError):
                    parse(bad)


if __name__ == '__main__':
    unittest.main()
