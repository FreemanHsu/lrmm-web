"""Synthetic read-only vectors, not captured synthesis results."""
import _paths
import unittest
from pet_synthesis import (synthesis_open_request, synthesis_query_request,
                           parse_synthesis_service, parse_synthesis_result)


class CodecTests(unittest.TestCase):
    def test_exact_read_payload_and_boundaries(self):
        self.assertEqual(synthesis_open_request(63), bytes.fromhex('9b3f01'))
        self.assertEqual(synthesis_query_request(0, 0, 19), bytes.fromhex('c10000135050'))
        for args in ((64, 0, 1), (True, 0, 1), (0, 0, 20), (0, 0, 0), (0, -1, 1)):
            with self.assertRaises(ValueError): synthesis_query_request(*args)
        for npc in (-1, 64, True, 1.0, '1'):
            with self.assertRaises(ValueError): synthesis_open_request(npc)

    def test_zero_255_and_all_five_raw_bytes_preserved(self):
        for rate in (0, 1, 100, 101, 255):
            self.assertEqual(parse_synthesis_result(bytes((0xc2, rate, 255, 0, 255, 0))),
                dict(effective_rate=rate, skill_level=255, base_rate=0, min_loss=255, loss_span=0))
        self.assertEqual(parse_synthesis_service(bytes.fromhex('9c3f01ff')),
                         dict(npc=63, mode=1, tax_ratio_raw=255))

    def test_malformed_no_silent_truncation(self):
        for body in (b'', b'\xc2'*5, b'\xc2'*7, b'\xc1'+bytes(5), 'c20000000304'):
            with self.assertRaises(ValueError): parse_synthesis_result(body)
        for body in (bytes.fromhex('9c000064'), bytes.fromhex('9c400164'), bytes.fromhex('9c00016400')):
            with self.assertRaises(ValueError): parse_synthesis_service(body)


if __name__ == '__main__': unittest.main()
