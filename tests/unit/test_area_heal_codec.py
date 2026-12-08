"""Synthetic original-wire vectors, including private request exclusion."""
import _paths
import struct
import unittest

from area_heal_codec import area_heal_request, area_heal_result, area_heal_capture
from area_skill import area_stun_capture


def packet(rows=(), *, source_kind=3, source_id=22, target_kind=3,
           target_id=22, result=1, skill=12, level=2):
    return (bytes([0x95]) + struct.pack('<HBHBHBH', source_kind << 13 | source_id,
            target_kind, target_id, result, skill, level, len(rows))
            + b''.join(struct.pack('<BHHB', raw, kind << 13 | owner, value, raw)
                       for kind, owner, raw, value in rows))


class AreaHealCodecTests(unittest.TestCase):
    def test_exact_private_request_all_centers_boundaries(self):
        for owner in (0, 255, 256, 1023):
            for kind in range(4):
                value = area_heal_request(owner, kind, b'FAKE!')
                self.assertEqual(value, bytes((0x98, 3, 12, kind))
                                 + owner.to_bytes(2, 'little') + b'FAKE!')
                self.assertEqual(len(value), 11)
                self.assertIsNone(area_heal_capture(value))

    def test_request_strict_types_and_private_error_redaction(self):
        for owner in (-1, 1024, True, 22.0, '22', None):
            with self.assertRaises(ValueError):
                area_heal_request(owner, 3, b'FAKE!')
        for kind in (-1, 4, True, 0.0, '0', None):
            with self.assertRaises(ValueError):
                area_heal_request(22, kind, b'FAKE!')
        class BytesSubclass(bytes):
            pass
        for identity in (None, 'FAKE!', bytearray(b'FAKE!'), memoryview(b'FAKE!'),
                         BytesSubclass(b'FAKE!'), b'FAKE', b'FAKE!!'):
            with self.assertRaisesRegex(ValueError, '^Invalid area-heal identity type or length$'):
                area_heal_request(22, 3, identity)

    def test_complete_rows_nominal_value_and_capture_shape(self):
        rows = [(kind, 8191, raw, value) for kind, raw, value in
                ((0, 1, 65535), (1, 14, 0), (2, 255, 100), (3, 1, 200), (4, 0, 3))]
        for level in (1, 2):
            body = packet(rows, source_id=8191, target_id=65535, level=level)
            parsed = area_heal_result(bytearray(body))
            self.assertEqual(parsed, dict(source_kind=3, source_id=8191,
                target_kind=3, target_id=65535, raw_result=1, skill=12, level=level,
                results=[dict(kind=k, id=i, raw_result=r, value=v) for k, i, r, v in rows]))
            safe = area_heal_capture(body)
            decoded = area_heal_result(bytes.fromhex(safe['data']))
            self.assertEqual([r['value'] for r in decoded['results']], [65535,0,0,200,0])
            self.assertEqual([r['offset'] for r in safe['redactions']], [21,27,39])
            self.assertIsNone(area_stun_capture(body))
        self.assertEqual(area_heal_result(packet())['results'], [])
        duplicate = packet([(3, 22, 1, 0)] * 2)
        self.assertEqual(len(area_heal_result(duplicate)['results']), 2)
        many = packet([(3, 22, 1, 0)] * 101)
        self.assertEqual(len(area_heal_result(many)['results']), 101)

    def test_success_values_preserved_but_unknown_total_cannot_export_opaque_values(self):
        body = packet([(3,22,1,65000)])
        self.assertEqual(area_heal_capture(body), {'data':body.hex(),'redactions':[]})
        captured = area_heal_capture(packet([(3,22,1,65000)],result=255))
        self.assertEqual(area_heal_result(bytes.fromhex(captured['data']))['results'][0]['value'],0)
        self.assertEqual(len(captured['redactions']),1)

    def test_malformed_or_unknown_never_capture_raw(self):
        good = packet([(3, 22, 1, 100)])
        invalid = [None, [], good.hex(), memoryview(good), good[1:], good + b'\0',
                   packet(skill=11, level=1), packet(skill=13), packet(level=0),
                   packet(level=3), packet(source_kind=5), packet(target_kind=5),
                   packet([(5, 22, 1, 100)]), good[:-1] + b'\x02']
        invalid += [good[:length] for length in range(len(good))]
        for body in invalid:
            with self.assertRaises(ValueError):
                area_heal_result(body)
            self.assertIsNone(area_heal_capture(body))
        old = packet([(4, 22, 1, 65535)], skill=11, level=1)
        captured = area_stun_capture(old)
        self.assertEqual(bytes.fromhex(captured['data'])[15:17], b'\0\0')
        self.assertEqual(len(captured['redactions']), 1)


if __name__ == '__main__':
    unittest.main()
