import _paths
import unittest
from skill_packet_capture import skill_capture
from skills import skill_list
from skill_allocation import allocation_result
from skill_cast import skill_alarm
from skill_learning import learned_skill


class SkillCaptureTests(unittest.TestCase):
    def test_undefined_tails_redacted_defined_fields_preserved(self):
        samples = [(bytes.fromhex('4902000000deadbeef'), learned_skill, 5, 4),
                   (bytes.fromhex('4a0101020800deadbeef'), skill_list, 6, 4),
                   (bytes.fromhex('47000101020800deadbeef00'), allocation_result, 7, 4),
                   (bytes.fromhex('99006c010100dead'), skill_alarm, 6, 2)]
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

    def test_private_unknown_malformed_never_recorded(self):
        for body in (b'', b'\x98private', b'\x49opaque', b'\x99bad', b'\x4a\x02',
                     b'\x47\x00\x01', b'\x46', b'\x45', None):
            self.assertIsNone(skill_capture(body))


if __name__ == '__main__':
    unittest.main()
