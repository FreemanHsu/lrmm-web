"""Offline growth receipts: independently packed protocol bytes, no live claims."""
import _paths
import copy
import struct
import unittest

from growth_intent import GrowthIntent, growth_request


CAP = 2 ** 53 - 1
STATS = [0x1234, 71, 81, 91, 101, 0, 65535, 7, 8, 9, 400, 50, 500, 60]


def expected(**changes):
    return {'level': 200, 'free_points': 3, 'stats': STATS[:], **changes}


def intent(**changes):
    return GrowthIntent(**{'request_id': 'growth-1', 'attribute': 'power',
                           'expected': expected(), 'sequence': 10, **changes})


def bc(points=2, stats=None, budget=0x9a, actor=3):
    # Independent wire construction, not the implementation's parser/encoder.
    return bytes((0xbc, actor)) + b''.join(
        struct.pack('<H', value) for value in (STATS if stats is None else stats)
    ) + struct.pack('<HB', points, budget)


class GrowthIntentTests(unittest.TestCase):
    def test_four_fixed_encodings_and_no_raw_wire_arguments(self):
        for attribute, wire in [('power', 'bb0301'), ('quick', 'bb0302'),
                                ('accuracy', 'bb0303'), ('luck', 'bb0304')]:
            with self.subTest(attribute=attribute):
                self.assertEqual(growth_request(attribute), bytes.fromhex(wire))
                self.assertEqual(intent(attribute=attribute).payload, bytes.fromhex(wire))
        for bad in (None, True, False, 0, 1, 4, 5, -1, 255, 1.0, '1', '',
                    'POWER', 'power ', 'strength', [], {}, b'power'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                growth_request(bad)
            with self.assertRaises(ValueError):
                intent(attribute=bad)
        with self.assertRaises(TypeError):
            growth_request('power', source=0)
        with self.assertRaises(TypeError):
            growth_request('power', count=2)

    def test_exact_initial_public_and_expected_field_allowlist(self):
        self.assertEqual(intent().public(), dict(kind='allocate_stat', request_id='growth-1',
                         attribute='power', expected=expected(), status='pending', observed=None))
        for bad in (None, [], {}, {**expected(), 'budget': 1},
                    {**expected(), 'source': 3}, {**expected(), 'count': 1}):
            with self.assertRaises(ValueError):
                intent(expected=bad)
        for field in expected():
            bad = expected()
            del bad[field]
            with self.assertRaises(ValueError):
                intent(expected=bad)

    def test_strict_constructor_bounds_for_every_numeric_field(self):
        for field in ('level', 'free_points'):
            for bad in (None, True, False, 0, -1, 65536, 1.0, '1'):
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                    intent(expected=expected(**{field: bad}))
        for stats in (None, {}, tuple(STATS), [], STATS[:-1], STATS + [0]):
            with self.assertRaises(ValueError):
                intent(expected=expected(stats=stats))
        for index in range(14):
            for bad in (None, True, False, -1, 65536, 1.0, '1'):
                stats = STATS[:]
                stats[index] = bad
                with self.subTest(index=index, bad=bad), self.assertRaises(ValueError):
                    intent(expected=expected(stats=stats))
        for sequence in (None, True, False, -1, CAP + 1, 1.0, '1'):
            with self.assertRaises(ValueError):
                intent(sequence=sequence)
        for request_id in (None, True, 1, [], {}, '', 'a' * 81, 'a b', 'a\n', '中文'):
            with self.assertRaises(ValueError):
                intent(request_id=request_id)
        for level in (1, 65535):
            for points in (1, 65535):
                use = intent(expected=expected(level=level, free_points=points), sequence=0)
                self.assertEqual(use.observe(bc(points - 1), sequence=CAP, level=level), 'confirmed')

    def test_confirm_records_full_little_endian_server_values_without_formula(self):
        for attribute in ('power', 'quick', 'accuracy', 'luck'):
            for stats in (STATS[:], [65535 - i * 256 for i in range(14)], [0] * 14):
                use = intent(attribute=attribute)
                self.assertEqual(use.observe(bc(stats=stats), sequence=11, level=200), 'confirmed')
                self.assertEqual(use.public()['observed'],
                                 dict(stats=stats, free_points=2, budget=0x9a))
                self.assertEqual(use.public()['expected'], expected())

    def test_same_points_never_confirm_even_changed_stats_and_repeated_bc(self):
        use = intent()
        changed = [value // 2 for value in STATS]
        for sequence in (11, 12, 13):
            self.assertIsNone(use.observe(bc(3, changed, budget=0), sequence=sequence, level=200))
            self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(use.public()['observed'], dict(stats=changed, free_points=3, budget=0))
        self.assertEqual(use.finish(), 'unconfirmed')

    def test_pending_same_value_then_new_single_point_receipt(self):
        use = intent()
        self.assertIsNone(use.observe(bc(3), sequence=11, level=200))
        self.assertEqual(use.observe(bc(2), sequence=12, level=200), 'confirmed')

    def test_other_point_changes_and_level_changes_conflict(self):
        for points in (0, 1, 4, 65535):
            use = intent()
            self.assertEqual(use.observe(bc(points), sequence=11, level=200), 'conflict')
            self.assertEqual(use.public()['observed']['free_points'], points)
        for level in (1, 199, 201, 65535):
            for points in (2, 3):
                use = intent()
                self.assertEqual(use.observe(bc(points), sequence=11, level=level), 'conflict')

    def test_wrong_actor_bd_and_new_entry_cannot_confirm(self):
        use = intent()
        before = use.public()
        for actor in (0, 1, 2, 4, 255):
            self.assertIsNone(use.observe(bc(actor=actor), sequence=11, level=200))
        for body in (bytes.fromhex('bd030ae803'), b'\x66' + b'\x00' * 120, b'\x46\x01'):
            self.assertIsNone(use.observe(body, sequence=12, level=200))
        self.assertEqual(use.public(), before)
        self.assertEqual(use.finish(), 'unconfirmed')

    def test_old_and_duplicate_sequences_ignored_before_packet_validation(self):
        use = intent()
        for sequence in (0, 9, 10):
            self.assertIsNone(use.observe(bc(), sequence=sequence, level=201))
            self.assertIsNone(use.observe(None, sequence=sequence, level=None))
        self.assertEqual(use.public(), intent().public())
        use.observe(bc(3), sequence=12, level=200)
        before = use.public()
        for sequence in (11, 12):
            self.assertIsNone(use.observe(bc(), sequence=sequence, level=200))
            self.assertIsNone(use.observe(None, sequence=sequence, level=None))
        self.assertEqual(use.public(), before)
        self.assertEqual(use.observe(bc(), sequence=13, level=200), 'confirmed')

    def test_malformed_packets_are_atomic_and_do_not_consume_sequence(self):
        invalid = [None, [], [0xbc, 3], 'bc03', b'']
        invalid += [bc()[:length] for length in range(1, 33)]
        invalid += [bc() + b'\x00', bc() + b'\x00' * 33]
        for body in invalid:
            with self.subTest(body=body):
                use = intent()
                use.observe(bc(3), sequence=11, level=200)
                before = use.public()
                with self.assertRaises(ValueError):
                    use.observe(body, sequence=12, level=200)
                self.assertEqual(use.public(), before)
                self.assertEqual(use.observe(bc(), sequence=12, level=200), 'confirmed')

    def test_invalid_sequence_and_level_are_atomic(self):
        for field, bad_values in (
                ('sequence', (None, True, False, -1, CAP + 1, 11.0, '11')),
                ('level', (None, True, False, 0, -1, 65536, 200.0, '200'))):
            for value in bad_values:
                use = intent()
                before = use.public()
                arguments = dict(sequence=11, level=200)
                arguments[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    use.observe(bc(), **arguments)
                self.assertEqual(use.public(), before)
                self.assertEqual(use.observe(bc(), sequence=11, level=200), 'confirmed')

    def test_all_terminal_results_stable_including_late_malformed_input(self):
        for status in ('confirmed', 'conflict', 'unconfirmed'):
            use = intent()
            if status == 'confirmed':
                use.observe(bc(), sequence=11, level=200)
            else:
                use.finish(status)
            before = use.public()
            for call in (lambda: use.observe(bc(0), sequence=12, level=201),
                         lambda: use.observe(bc(), sequence=13, level=200),
                         lambda: use.observe(None, sequence=None, level=None),
                         lambda: use.finish(), lambda: use.finish('conflict'),
                         lambda: use.finish('confirmed'), lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), before)

    def test_finish_cannot_forge_success_or_definitive_rejection(self):
        for status in ('confirmed', 'pending', 'rejected', '', None, True, 1, []):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public(), intent().public())
        self.assertEqual(intent().finish(), 'unconfirmed')
        self.assertEqual(intent().finish('conflict'), 'conflict')

    def test_no_input_or_public_aliases_mutate_receipt(self):
        source = expected()
        frozen = copy.deepcopy(source)
        use = intent(expected=source)
        wire = bytearray(bc(3))
        original_wire = wire[:]
        use.observe(wire, sequence=11, level=200)
        self.assertEqual(source, frozen)
        self.assertEqual(wire, original_wire)
        before = use.public()
        source['stats'][0] = 0
        source['free_points'] = 99
        wire[:] = bc(2)
        public = use.public()
        public['expected']['stats'].clear()
        public['expected']['free_points'] = 0
        public['observed']['stats'][0] = 0
        public['observed']['free_points'] = 0
        public['status'] = 'confirmed'
        self.assertEqual(use.public(), before)
        self.assertEqual(use.observe(wire, sequence=12, level=200), 'confirmed')
        self.assertEqual(use.public()['expected'], frozen)


if __name__ == '__main__':
    unittest.main()
