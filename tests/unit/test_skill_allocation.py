"""Independent synthetic wire receipts; offline, no live allocation claims."""
import _paths
import copy
import struct
import unittest

from skill_allocation import SkillAllocationIntent, allocation_request, allocation_result


CAP = 2 ** 53 - 1


def expected(**changes):
    return dict(level=1, allocated_sp=3, skill_points=100) | changes


def profile(**changes):
    return dict(skill=1, max_level=4, thresholds=[3, 8, 16, 24]) | changes


def intent(**changes):
    args = dict(request_id='skill-1', skill=1, points=2, expected=expected(),
                profile=profile(), sequence=10)
    return SkillAllocationIntent(**(args | changes))


def balance(points=98):
    return b'\x46' + struct.pack('<H', points)


def result(success=(), failure=(), tail=b'\xde\xad\xbe\xef'):
    # Independent construction; opaque row bytes are deliberately nonzero.
    return (bytes((0x47, 0, len(success)))
            + b''.join(struct.pack('<BBH', *row) + tail for row in success)
            + bytes((len(failure),))
            + b''.join(bytes(row) for row in failure))


def success(skill=1, level=1, allocated=5, **kwargs):
    return result([(skill, level, allocated)], **kwargs)


class AllocationCodecTests(unittest.TestCase):
    def test_fixed_single_flag0_request_and_bounds(self):
        self.assertEqual(allocation_request(1, 1), bytes.fromhex('480100010100'))
        self.assertEqual(allocation_request(31, 65535), bytes.fromhex('4801001fffff'))
        self.assertEqual(intent().payload, bytes.fromhex('480100010200'))
        for field, bounds in [('skill', (0, 32)), ('points', (0, 65536))]:
            for bad in (None, True, False, -1, 1.0, '1', [], b'\x48', *bounds):
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                    allocation_request(**(dict(skill=1, points=1) | {field: bad}))
        for kwargs in ({'count': 1}, {'flag': 0}, {'body': b'\x48'}):
            with self.assertRaises(TypeError):
                allocation_request(1, 1, **kwargs)

    def test_complete_result_shape_unknown_reason_and_discarded_tail(self):
        self.assertEqual(allocation_result(b'\x47\x01'),
                         dict(status=1, success=[], failure=[]))
        packet = result([(1, 0, 65535), (31, 9, 256)], [(2, 254)])
        parsed = allocation_result(packet)
        self.assertEqual(parsed, dict(status=0, success=[
            dict(skill=1, level=0, allocated_sp=65535),
            dict(skill=31, level=9, allocated_sp=256)], failure=[dict(skill=2, reason=254)]))
        self.assertEqual(parsed, allocation_result(result(
            [(1, 0, 65535), (31, 9, 256)], [(2, 254)], tail=b'\x00' * 4)))
        self.assertEqual(allocation_result(result()), dict(status=0, success=[], failure=[]))

    def test_strict_lengths_counts_ids_levels_and_global_layout(self):
        wire = success()
        invalid = [None, [], [0x47, 1], '4701', b'', b'\x46\x01', b'\x47\x01\x00']
        invalid += [wire[:i] for i in range(len(wire))] + [wire + b'\0']
        invalid += [bytes((0x47, status)) for status in range(2, 256)]
        invalid += [b'\x47\x00\x21' + b'\0' * 265, b'\x47\x00\x00\x21' + b'\1' * 66]
        invalid += [success(skill=i) for i in (0, 32, 255)]
        invalid += [success(level=i) for i in (10, 255)]
        invalid += [result(failure=[(i, 1)]) for i in (0, 32, 255)]
        invalid += [result([(1, 1, 3), (1, 2, 8)]), result(failure=[(1, 1), (1, 2)]),
                    result([(1, 1, 3)], [(1, 2)])]
        for packet in invalid:
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                allocation_result(packet)
        # All usable IDs fit; counts do not permit duplicate or out-of-range IDs.
        parsed = allocation_result(result([(i, 9, 65535) for i in range(1, 32)]))
        self.assertEqual(len(parsed['success']), 31)


class AllocationIntentTests(unittest.TestCase):
    def test_public_contract_and_read_only_payload_preview(self):
        use = intent()
        self.assertEqual(use.public(), dict(kind='allocate_skill_sp', request_id='skill-1',
            skill=1, points=2, expected=expected(), status='pending', observed=None))
        self.assertEqual(use.preview, dict(level=1, allocated_sp=5, spent=2, remaining=98))
        with self.assertRaises(AttributeError):
            use.payload = b'\x48'
        with self.assertRaises(AttributeError):
            use.preview = {}

    def test_partial_exact_cross_level_and_maximum_clipping(self):
        for points, level, allocated, spent in [(2, 1, 5, 2), (5, 2, 8, 5),
                                               (13, 3, 16, 13), (21, 4, 24, 21),
                                               (100, 4, 24, 21)]:
            with self.subTest(points=points):
                use = intent(points=points)
                self.assertEqual(use.preview, dict(level=level, allocated_sp=allocated,
                                                  spent=spent, remaining=100 - spent))
                self.assertIsNone(use.observe(balance(100 - spent), sequence=11))
                self.assertEqual(use.observe(success(level=level, allocated=allocated),
                                             sequence=12), 'confirmed')
                self.assertEqual(use.public()['expected'], expected())

    def test_zero_and_equal_thresholds_and_original_forward_scan(self):
        cases = [(expected(level=0, allocated_sp=0), profile(thresholds=[0, 0, 5, 10]),
                  2, dict(level=2, allocated_sp=2, spent=2, remaining=98)),
                 (expected(level=3, allocated_sp=0), profile(),
                  2, dict(level=3, allocated_sp=2, spent=2, remaining=98)),
                 (expected(level=1, allocated_sp=17), profile(),
                  2, dict(level=3, allocated_sp=19, spent=2, remaining=98))]
        for current, config, points, preview in cases:
            use = intent(expected=current, profile=config, points=points)
            self.assertEqual(use.preview, preview)
            use.observe(success(level=preview['level'], allocated=preview['allocated_sp']), sequence=11)
            self.assertEqual(use.observe(balance(preview['remaining']), sequence=12), 'confirmed')
        with self.assertRaises(ValueError):
            intent(expected=expected(level=0, allocated_sp=0),
                   profile=profile(thresholds=[0, 0, 0, 0]))

    def test_expected_and_profile_exact_allowlists(self):
        for name, original in [('expected', expected()), ('profile', profile())]:
            invalid = [None, [], {}, original | {'extra': 1}]
            invalid += [{key: value for key, value in original.items() if key != missing}
                        for missing in original]
            for value in invalid:
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    intent(**{name: value})

    def test_strict_constructor_types_bounds_and_profile_consistency(self):
        fields = [('expected', 'level', (10, 65535)),
                  ('expected', 'allocated_sp', (65536,)),
                  ('expected', 'skill_points', (65536,)),
                  ('profile', 'skill', (0, 32)), ('profile', 'max_level', (0, 10))]
        for section, field, extras in fields:
            for bad in (None, True, False, -1, 1.0, '1', *extras):
                value = (expected() if section == 'expected' else profile()) | {field: bad}
                with self.subTest(section=section, field=field, bad=bad), self.assertRaises(ValueError):
                    intent(**{section: value})
        for thresholds in (None, {}, (), [], [3, 8], [3, 8, 16, 24, 30],
                           [3, 8, 7, 24], [3, 8, -1, 24], [3, 8, 65536, 65536],
                           [3, True, 16, 24], [3, 8.0, 16, 24], [3, '8', 16, 24]):
            with self.subTest(thresholds=thresholds), self.assertRaises(ValueError):
                intent(profile=profile(thresholds=thresholds))
        for changes in [dict(profile=profile(skill=2)), dict(expected=expected(level=4)),
                        dict(expected=expected(level=5)), dict(points=101),
                        dict(expected=expected(skill_points=0)),
                        dict(expected=expected(allocated_sp=65535)),
                        dict(expected=expected(allocated_sp=24)),
                        dict(expected=expected(allocated_sp=25))]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                intent(**changes)
        for request_id in (None, True, 1, [], {}, '', 'a' * 81, 'a b', 'a\n', '中文'):
            with self.assertRaises(ValueError):
                intent(request_id=request_id)
        for sequence in (None, True, False, -1, CAP + 1, 1.0, '1'):
            with self.assertRaises(ValueError):
                intent(sequence=sequence)
        use = intent(points=65535, expected=expected(level=0, allocated_sp=0, skill_points=65535),
                     profile=profile(max_level=1, thresholds=[65535]), sequence=0)
        self.assertEqual(use.preview, dict(level=1, allocated_sp=65535, spent=65535, remaining=0))
        use.observe(balance(0), sequence=CAP - 1)
        self.assertEqual(use.observe(success(level=1, allocated=65535), sequence=CAP), 'confirmed')

    def test_both_receipt_orders_and_original_balance_before_consumption(self):
        for packets in [(balance(), success()), (success(), balance()),
                        (success(), balance(100), success(), balance()),
                        (balance(100), balance(), balance(), success())]:
            use = intent()
            for index, packet in enumerate(packets):
                self.assertEqual(use.observe(packet, sequence=11 + index),
                                 'confirmed' if index == len(packets) - 1 else None)
            self.assertEqual(use.public()['observed'], dict(skill_points=98,
                             result=allocation_result(success())))

    def test_missing_receipt_unrelated_packets_and_4a_never_confirm(self):
        for packet in (None, balance(), success(), balance(100)):
            use = intent()
            if packet is not None:
                self.assertIsNone(use.observe(packet, sequence=11))
            before = use.public()
            for other in (b'\x4a', b'\x4a' + success() + balance(), b'\x99\0', b'\xbc\x03'):
                self.assertIsNone(use.observe(other, sequence=12))
            self.assertEqual(use.public(), before)
            self.assertEqual(use.finish(), 'unconfirmed')

    def test_known_global_and_item_rejections_without_consumption(self):
        for packet in (b'\x47\x01', *(result(failure=[(1, r)]) for r in (1, 2, 3))):
            for original_balance in (False, True):
                use = intent()
                if original_balance:
                    use.observe(balance(100), sequence=11)
                self.assertEqual(use.observe(packet, sequence=12), 'rejected')
                self.assertEqual(use.public()['observed']['result'], allocation_result(packet))

    def test_rejection_after_either_kind_of_consumption_evidence_conflicts(self):
        for evidence in (balance(), success()):
            for reject in (b'\x47\x01', *(result(failure=[(1, r)]) for r in (1, 2, 3))):
                use = intent()
                use.observe(evidence, sequence=11)
                self.assertEqual(use.observe(reject, sequence=12), 'conflict')

    def test_unknown_reason_wrong_skill_missing_mixed_and_wrong_prediction_conflict(self):
        packets = [result(), success(skill=2), success(level=2), success(allocated=6),
                   result([(1, 1, 5), (2, 0, 0)]), result([(1, 1, 5)], [(2, 2)]),
                   result(failure=[(2, 1)]), result(failure=[(1, 1), (2, 1)])]
        packets += [result(failure=[(1, r)]) for r in (0, 4, 254, 255)]
        for packet in packets:
            for consumed in (False, True):
                use = intent()
                if consumed:
                    use.observe(balance(), sequence=11)
                self.assertEqual(use.observe(packet, sequence=12), 'conflict')

    def test_balance_mismatch_and_consumed_balance_rollback_conflict(self):
        for points in (0, 97, 99, 101, 65535):
            use = intent()
            self.assertEqual(use.observe(balance(points), sequence=11), 'conflict')
            self.assertEqual(use.public()['observed']['skill_points'], points)
        use = intent()
        use.observe(balance(), sequence=11)
        self.assertEqual(use.observe(balance(100), sequence=12), 'conflict')

    def test_changed_result_conflicts_but_undefined_tail_does_not(self):
        use = intent()
        use.observe(success(), sequence=11)
        self.assertIsNone(use.observe(success(tail=b'ABCD'), sequence=12))
        self.assertEqual(use.observe(success(allocated=6), sequence=13), 'conflict')

    def test_stale_sequence_ignored_and_new_relevant_sequences_monotonic(self):
        use = intent()
        for sequence in (0, 9, 10):
            self.assertIsNone(use.observe(None, sequence=sequence))
        use.observe(success(), sequence=12)
        before = use.public()
        for sequence in (10, 11, 12):
            self.assertIsNone(use.observe(balance(), sequence=sequence))
            self.assertIsNone(use.observe(None, sequence=sequence))
        self.assertEqual(use.public(), before)
        self.assertEqual(use.observe(balance(), sequence=13), 'confirmed')

    def test_malformed_current_input_atomic_and_same_sequence_remains_usable(self):
        wire = success()
        invalid = [None, [], '460062', b'', b'\x46', b'\x46\x62', balance() + b'\0',
                   b'\x47\x02', b'\x47\x01\x00', result([(1, 1, 5)], [(1, 1)])]
        invalid += [wire[:i] for i in range(1, len(wire))] + [wire + b'\0']
        for packet in invalid:
            use = intent()
            use.observe(balance(), sequence=11)
            before = use.public()
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                use.observe(packet, sequence=12)
            self.assertEqual(use.public(), before)
            self.assertEqual(use.observe(success(), sequence=12), 'confirmed')
        for sequence in (None, True, False, -1, CAP + 1, 11.0, '11'):
            use = intent()
            before = use.public()
            with self.assertRaises(ValueError):
                use.observe(balance(), sequence=sequence)
            self.assertEqual(use.public(), before)

    def test_finish_cannot_forge_success_or_rejection(self):
        for status in ('confirmed', 'pending', 'rejected', '', None, True, 1, []):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public(), intent().public())
        self.assertEqual(intent().finish(), 'unconfirmed')
        self.assertEqual(intent().finish('conflict'), 'conflict')

    def test_all_terminal_states_are_stable(self):
        for status in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            use = intent()
            if status == 'confirmed':
                use.observe(balance(), sequence=11)
                use.observe(success(), sequence=12)
            elif status == 'rejected':
                use.observe(b'\x47\x01', sequence=11)
            else:
                use.finish(status)
            before = use.public()
            for call in (lambda: use.observe(balance(100), sequence=13),
                         lambda: use.observe(success(allocated=9), sequence=14),
                         lambda: use.observe(None, sequence=None), lambda: use.finish(),
                         lambda: use.finish('conflict'), lambda: use.finish('confirmed'),
                         lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), before)

    def test_inputs_public_preview_and_parser_outputs_have_no_mutable_aliases(self):
        current, config = expected(), profile()
        use = intent(expected=current, profile=config)
        frozen = copy.deepcopy(current)
        wire = bytearray(success())
        use.observe(wire, sequence=11)
        before, preview = use.public(), use.preview
        current['allocated_sp'] = 99
        config['thresholds'].clear()
        config['max_level'] = 1
        wire[:] = success(allocated=99)
        public = use.public()
        public['expected'].clear()
        public['observed']['result']['success'][0]['level'] = 9
        public['observed']['skill_points'] = 0
        public['status'] = 'confirmed'
        use.preview.clear()
        self.assertEqual(use.public(), before)
        self.assertEqual(use.preview, preview)
        parsed = allocation_result(bytearray(success()))
        parsed['success'][0]['allocated_sp'] = 9
        self.assertEqual(use.observe(balance(), sequence=12), 'confirmed')
        self.assertEqual(use.public()['expected'], frozen)
        self.assertEqual(use.public()['observed']['result']['success'][0]['allocated_sp'], 5)
        self.assertNotIn('profile', use.public())
        self.assertNotIn('thresholds', repr(use.public()))


if __name__ == '__main__':
    unittest.main()
