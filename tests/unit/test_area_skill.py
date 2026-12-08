"""Synthetic 95/98 vectors only; no real game connection or identity."""
import _paths
import struct
import unittest

from area_skill import area_stun_capture, area_stun_request, area_stun_result


def packet(rows=((4, 23, 1, 0),), *, source_kind=3, source_id=4095,
           target_kind=4, target_id=22, result=1, skill=11, level=1):
    return (struct.pack('<BHBHBHBH', 0x95, source_kind << 13 | source_id,
                        target_kind, target_id, result, skill, level, len(rows))
            + b''.join(struct.pack('<BHHB', raw, kind << 13 | entity, value, raw)
                       for kind, entity, raw, value in rows))


class AreaSkillTests(unittest.TestCase):
    def test_fixed_request_and_strict_entity(self):
        self.assertEqual(area_stun_request(22), bytes.fromhex('98030b0416000000000000'))
        for entity in (0, 1, 255, 256, 1023):
            self.assertEqual(area_stun_request(entity),
                             b'\x98\x03\x0b\x04' + entity.to_bytes(2, 'little') + b'\0' * 5)
        for entity in (True, False, -1, 1024, 8191, 22.0, '22', None):
            with self.assertRaises(ValueError):
                area_stun_request(entity)

    def test_literal_mixed_result_vector_full_identity_and_center_u16(self):
        body = bytes.fromhex('95ff7f04ffff010b0001020001ff9f3412010e012078560e')
        self.assertEqual(area_stun_result(body), {
            'source_kind': 3, 'source_id': 8191, 'target_kind': 4,
            'target_id': 65535, 'raw_result': 1, 'skill': 11, 'level': 1,
            'results': [{'kind': 4, 'id': 8191, 'raw_result': 1},
                        {'kind': 1, 'id': 1, 'raw_result': 14}]})

    def test_all_kinds_13_bit_ids_and_independent_u16_center(self):
        for kind in range(5):
            for entity in (0, 1, 1023, 1024, 4095, 8191):
                parsed = area_stun_result(packet(((4-kind, entity, 1, 65535),),
                    source_kind=kind, source_id=entity, target_kind=4-kind,
                    target_id=65535-entity))
                self.assertEqual((parsed['source_kind'], parsed['source_id']), (kind, entity))
                self.assertEqual((parsed['target_kind'], parsed['target_id']),
                                 (4-kind, 65535-entity))
                self.assertEqual(parsed['results'], [{'kind': 4-kind, 'id': entity,
                                                      'raw_result': 1}])

    def test_raw_results_duplicates_empty_and_u16_count_not_capped_at_100(self):
        for raw in range(256):
            rows = ((4, 22, raw, 65535), (4, 22, raw, 1234))
            parsed = area_stun_result(packet(rows, result=raw))
            self.assertEqual(parsed['raw_result'], raw)
            self.assertEqual(parsed['results'], [{'kind': 4, 'id': 22, 'raw_result': raw}] * 2)
        for count in (0, 101, 65535):
            parsed = area_stun_result(packet(((4, 22, 1, 0),) * count))
            self.assertEqual(len(parsed['results']), count)

    def test_value_never_exported_and_mutable_input_isolated(self):
        expected = area_stun_result(packet())
        for value in (0, 1, 0x1234, 65535):
            body = bytearray(packet(((4, 23, 1, value),)))
            before = bytes(body)
            actual = area_stun_result(body)
            self.assertEqual(actual, expected)
            self.assertEqual(body, before)
            body[:] = b'\xff' * len(body)
            actual['results'][0]['id'] = 0
            self.assertEqual(area_stun_result(before), expected)

    def test_strict_lengths_opcodes_and_input_types(self):
        body = packet(((4, 22, 1, 1234), (0, 8191, 14, 65535)))
        invalid = [body[:n] for n in range(len(body))] + [body+b'\0', body*2]
        invalid += [bytes((op,)) + body[1:] for op in range(256) if op != 0x95]
        invalid += [None, True, 18, '', body.hex(), list(body), memoryview(body), {}]
        altered = bytearray(body)
        altered[10:12] = b'\x01\0'
        invalid.append(altered)
        for value in invalid:
            with self.subTest(value_type=type(value).__name__):
                with self.assertRaises(ValueError):
                    area_stun_result(value)
                self.assertIsNone(area_stun_capture(value))

    def test_invalid_kind_fixed_skill_level_or_repeated_result(self):
        invalid = [packet(source_kind=k) for k in (5, 6, 7)]
        invalid += [packet(target_kind=k) for k in (5, 7, 255)]
        invalid += [packet(((k, 8191, 1, 0),)) for k in (5, 6, 7)]
        invalid += [packet(skill=s) for s in (0, 1, 4, 12, 31, 65535)]
        invalid += [packet(level=l) for l in (0, 2, 255)]
        mismatch = bytearray(packet(((4, 22, 1, 0x1234),)))
        mismatch[-1] = 14
        invalid.append(mismatch)
        for body in invalid:
            with self.assertRaises(ValueError) as caught:
                area_stun_result(body)
            self.assertNotIn('1234', str(caught.exception))
            self.assertIsNone(area_stun_capture(body))

    def test_capture_only_zeroes_values_with_exact_reason(self):
        body = bytearray(packet(((4, 8191, 0, 0x1234), (1, 8191, 255, 0xabcd)), result=254))
        before = bytes(body)
        capture = area_stun_capture(body)
        expected = bytearray(before)
        expected[15:17] = expected[21:23] = b'\0\0'
        self.assertEqual(capture, {'data': expected.hex(), 'redactions': [
            {'offset': offset, 'length': 2, 'reason': 'value_not_exposed_for_area_stun'}
            for offset in (15, 21)]})
        self.assertEqual(body, before)
        self.assertEqual(area_stun_result(bytes.fromhex(capture['data'])), area_stun_result(before))
        self.assertEqual(area_stun_capture(packet(())), {'data': packet(()).hex(), 'redactions': []})


if __name__ == '__main__':
    unittest.main()
