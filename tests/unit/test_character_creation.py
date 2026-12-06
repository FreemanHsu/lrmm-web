"""T146 offline parser tests: every packet/record below is synthetic.

No captured templates, server defaults, enabled types or successful creation
are claimed by these fixtures. Tail bytes deliberately model unknown data.
"""
import _paths
import contextlib
import io
import random
import struct
import unittest

from character_creation import parse_creation_result, parse_creation_templates


def synthetic_templates(*records, tail=b'\0\0'):
    return bytes((0x03, len(records))) + b''.join(
        struct.pack('<B5H', *record) + tail for record in records)


class CreationTemplatesTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(parse_creation_templates(b'\x03\0'), [])
        self.assertIsNot(parse_creation_templates(b'\x03\0'),
                         parse_creation_templates(b'\x03\0'))

    def test_literal_offsets_and_unsigned_little_endian_values(self):
        # Synthetic literal independently checks all five u16 field offsets.
        body = bytes.fromhex('03010f3412cdab0080ff00ffffdead')
        self.assertEqual(parse_creation_templates(body), [{
            'type': 15, 'str': 0x1234, 'dex': 0xabcd, 'aim': 0x8000,
            'luck': 255, 'points': 65535}])

    def test_sixteen_unique_types_in_wire_order_without_defaults(self):
        records = [(kind, kind, 1, 2, 3, 65535) for kind in range(15, -1, -1)]
        parsed = parse_creation_templates(synthetic_templates(*records))
        self.assertEqual(parsed, [
            {'type': kind, 'str': kind, 'dex': 1, 'aim': 2,
             'luck': 3, 'points': 65535} for kind in range(15, -1, -1)])

    def test_each_stat_and_points_unsigned_boundaries(self):
        fields = ('str', 'dex', 'aim', 'luck', 'points')
        for index, field in enumerate(fields):
            for value in (0, 1, 255, 256, 32767, 32768, 65535):
                values = [0] * 5
                values[index] = value
                with self.subTest(field=field, value=value):
                    parsed = parse_creation_templates(synthetic_templates((0, *values)))
                    self.assertEqual(parsed, [dict(type=0, **dict(zip(fields, values)))])

    def test_random_unknown_tails_do_not_change_or_leak_into_public_output(self):
        body = synthetic_templates(*[(kind, 1, 2, 3, 4, 5) for kind in range(16)])
        expected = parse_creation_templates(body)
        rng = random.Random(146)
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            for trial in range(128):
                mutated = bytearray(body)
                for record in range(16):
                    offset = 2 + record * 13 + 11
                    mutated[offset:offset + 2] = bytes((rng.randrange(256), rng.randrange(256)))
                with self.subTest(trial=trial):
                    actual = parse_creation_templates(mutated)
                    self.assertEqual(actual, expected)
                    self.assertTrue(all(set(row) == {'type', 'str', 'dex', 'aim', 'luck', 'points'}
                                        for row in actual))
        self.assertEqual(stdout.getvalue(), '')
        self.assertEqual(stderr.getvalue(), '')

    def test_every_truncation_and_extra_byte_rejected(self):
        body = synthetic_templates(*[(kind, 0, 1, 2, 3, 4) for kind in range(16)])
        for length in range(len(body)):
            with self.subTest(length=length), self.assertRaises(ValueError):
                parse_creation_templates(body[:length])
        for extra in (b'\0', b'\xff', b'\0' * 13):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                parse_creation_templates(body + extra)
        with self.assertRaises(ValueError):
            parse_creation_templates(b'\x03\0\0')

    def test_count_mismatch_and_every_out_of_range_count(self):
        body = synthetic_templates((0, 0, 1, 2, 3, 4))
        for count in (0, *range(2, 17)):
            with self.subTest(mismatch=count), self.assertRaises(ValueError):
                parse_creation_templates(bytes((3, count)) + body[2:])
        for count in range(17, 256):
            with self.subTest(exact_length_count=count), self.assertRaises(ValueError):
                parse_creation_templates(bytes((3, count)) + body[2:] * count)

    def test_invalid_and_duplicate_final_type_fail_atomically(self):
        good = synthetic_templates((0, 1, 2, 3, 4, 5), (15, 5, 4, 3, 2, 1))
        previous = parse_creation_templates(good)
        for kind in (0, 15, *range(16, 256)):
            candidate = previous
            bad = bytearray(bytes((3, 3)) + good[2:] +
                            struct.pack('<B5H', kind, 9, 8, 7, 6, 5) + b'\xaa\xbb')
            before = bytes(bad)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                candidate = parse_creation_templates(bad)
            self.assertIs(candidate, previous)
            self.assertEqual(bytes(bad), before)
        self.assertEqual(parse_creation_templates(good), previous)

    def test_input_and_output_are_independent(self):
        body = bytearray(synthetic_templates((0, 1, 2, 3, 4, 5), (15, 6, 7, 8, 9, 10)))
        original = bytes(body)
        first = parse_creation_templates(body)
        second = parse_creation_templates(body)
        self.assertEqual(bytes(body), original)
        self.assertIsNot(first, second)
        self.assertIsNot(first[0], second[0])
        self.assertIsNot(first[0], first[1])
        body[:] = b'\xff' * len(body)
        self.assertEqual(first, second)
        first[0]['str'] = 999
        first[1].clear()
        first.append({})
        self.assertEqual(second, parse_creation_templates(original))


class CreationResultTests(unittest.TestCase):
    def test_all_known_outcomes(self):
        for result, outcome in enumerate(('created_unverified', 'name_taken', 'slot_occupied')):
            with self.subTest(result=result):
                self.assertEqual(parse_creation_result(bytes((5, result))),
                                 {'result': result, 'outcome': outcome})

    def test_all_unknown_results_rejected(self):
        for result in range(3, 256):
            with self.subTest(result=result), self.assertRaises(ValueError):
                parse_creation_result(bytes((5, result)))

    def test_every_truncation_and_extra_byte_rejected(self):
        for result in range(3):
            body = bytes((5, result))
            for bad in (body[:0], body[:1], body + b'\0', body + b'\xff' * 13):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    parse_creation_result(bad)

    def test_input_and_output_are_independent(self):
        for result in range(3):
            body = bytearray((5, result))
            original = bytes(body)
            first = parse_creation_result(body)
            second = parse_creation_result(body)
            self.assertEqual(bytes(body), original)
            self.assertIsNot(first, second)
            body[:] = b'\xff\xff'
            self.assertEqual(first, second)
            first.clear()
            self.assertEqual(second, parse_creation_result(original))


class CreationInputTests(unittest.TestCase):
    def test_all_wrong_opcodes_rejected(self):
        for parse, body in ((parse_creation_templates, synthetic_templates((0, 1, 2, 3, 4, 5))),
                            (parse_creation_result, b'\x05\0')):
            for opcode in range(256):
                if opcode != body[0]:
                    with self.subTest(parse=parse.__name__, opcode=opcode), self.assertRaises(ValueError):
                        parse(bytes((opcode,)) + body[1:])

    def test_non_bytes_input_rejected_without_coercion(self):
        for parse in (parse_creation_templates, parse_creation_result):
            for bad in (None, True, False, 0, 2.0, '', '0500', [], {},
                        [5, 0], (5, 0), memoryview(b'\x05\0')):
                with self.subTest(parse=parse.__name__, bad=bad), self.assertRaises(ValueError):
                    parse(bad)


if __name__ == '__main__':
    unittest.main()
