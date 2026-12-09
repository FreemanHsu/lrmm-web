import _paths
import unittest
from skill_packet_capture import skill_capture
from skills import skill_list
from skill_allocation import allocation_result
from skill_cast import skill_alarm, skill_broadcast
from skill_learning import learned_skill


class SkillCaptureTests(unittest.TestCase):
    def test_undefined_tails_redacted_defined_fields_preserved(self):
        samples = [(bytes.fromhex('4902000000deadbeef'), learned_skill, 5, 4),
                   (bytes.fromhex('4a0101020800deadbeef'), skill_list, 6, 4),
                   (bytes.fromhex('47000101020800deadbeef00'), allocation_result, 7, 4),
                   (bytes.fromhex('99006c010100dead'), skill_alarm, 6, 2),
                   (bytes.fromhex('9a0c002580011400dead02'), skill_broadcast, 8, 2)]
        for body, decoder, offset, length in samples:
            with self.subTest(opcode=body[0]):
                before = bytes(body)
                record = skill_capture(body)
                safe = bytes.fromhex(record['data'])
                self.assertEqual(decoder(safe), decoder(body))
                self.assertEqual(safe[offset:offset+length], bytes(length))
                self.assertEqual(record['redactions'][0]['offset'], offset)
                self.assertEqual(body, before)

    def test_effect_start_and_end_unchanged(self):
        for body in (bytes.fromhex('4503000000010101'), bytes.fromhex('4503000001010101')):
            self.assertEqual(skill_capture(body), {'data':body.hex(),'redactions':[]})

    def test_multirow_and_rejection(self):
        record = skill_capture(bytes.fromhex('4a0201020800deadbeef02010400aabbccdd'))
        self.assertEqual([r['offset'] for r in record['redactions']], [6, 14])
        self.assertEqual(skill_capture(bytes.fromhex('4701')), {'data':'4701','redactions':[]})
        self.assertEqual(skill_capture(bytes.fromhex('460600')), {'data':'460600','redactions':[]})

    def test_fixed_fireball_damage_requires_trusted_level_and_success(self):
        import struct
        body=struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|23,1,8,4321)
        self.assertEqual(skill_capture(body,fireball_level=5),dict(data=body.hex(),redactions=[]))
        for level in (None,True,5.0,0,6,'5'):
            self.assertEqual(bytes.fromhex(skill_capture(body,fireball_level=level)['data'])[6:],b'\0\0')
        for caster,target,skill,result in [(3,4,8,r) for r in (0,2,3,4,5,6,7,8,9,14,255)]+[(0,4,8,1),(3,3,8,1),(3,4,6,1)]:
            packet=struct.pack('<BHBHH',0x99,(caster<<13)|(target<<10)|23,result,skill,0xbeef)
            self.assertEqual(bytes.fromhex(skill_capture(packet,fireball_level=5)['data'])[6:],b'\0\0')

    def test_private_unknown_malformed_never_recorded(self):
        for body in (b'', b'\x98private', b'\x49opaque', b'\x99bad', b'\x4a\x02',
                     b'\x47\x00\x01', b'\x46', b'\x45', None):
            self.assertIsNone(skill_capture(body))


if __name__ == '__main__':
    unittest.main()
