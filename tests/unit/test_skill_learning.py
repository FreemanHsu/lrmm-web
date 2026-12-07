"""Synthetic ordinary-learning receipts only; no live learning or saving claim."""
import _paths
import copy
import itertools
import struct
import unittest

from skill_learning import SkillLearningIntent, learned_skill


CAP = 2 ** 53 - 1


def expected(**changes):
    return dict(gold=12000, skill_points=5, skills=[]) | changes


def profile(**changes):
    return dict(skill=1, prerequisite_group=0, learning_gold=3000, learning_sp=0) | changes


def intent(**changes):
    return SkillLearningIntent(**(dict(request_id='learn-1', skill=1, expected=expected(),
                                      profile=profile(), sequence=10) | changes))


def points(value=5):
    return b'\x46' + struct.pack('<H', value)


def gold(value=9000):
    return b'\xbe' + struct.pack('<I', value)


def learned(skill=1, level=0, allocated=0, tail=b'\xde\xad\xbe\xef'):
    return b'\x49' + struct.pack('<BBH', skill, level, allocated) + tail


def row(skill=1, level=0, allocated=0):
    return dict(skill=skill, level=level, allocated_sp=allocated)


class LearningCodecTests(unittest.TestCase):
    def test_exact_defined_fields_and_opaque_tail_discarded(self):
        self.assertEqual(learned_skill(bytes.fromhex('4901000000deadbeef')), row())
        self.assertEqual(learned_skill(learned(31, 9, 65535)), row(31, 9, 65535))
        for tail in (b'\0' * 4, b'ABCD', b'\xff' * 4):
            self.assertEqual(learned_skill(bytearray(learned(1, 0, 256, tail))), row(1, 0, 256))

    def test_bad_type_opcode_length_id_level(self):
        wire = learned()
        invalid = [None, True, [], list(wire), memoryview(wire), '4901000000deadbeef',
                   b'\x4a' + wire[1:], wire + b'\0']
        invalid += [wire[:i] for i in range(len(wire))]
        invalid += [learned(skill=i) for i in (0, 32, 255)]
        invalid += [learned(level=i) for i in (10, 255)]
        for packet in invalid:
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                learned_skill(packet)


class LearningIntentTests(unittest.TestCase):
    def test_public_shape_without_payload_profile_or_prediction(self):
        use = intent()
        self.assertEqual(use.public(), dict(kind='learn_skill', request_id='learn-1', skill=1,
                                           expected=expected(), status='pending', observed=None))
        self.assertFalse(hasattr(use, 'payload'))
        self.assertFalse(hasattr(use, 'cancel'))

    def test_actual_zero_sp_cost_all_orders_require_three_receipts(self):
        for packets in itertools.permutations((points(), gold(), learned())):
            use = intent()
            for index, packet in enumerate(packets):
                self.assertEqual(use.observe(packet, sequence=11 + index),
                                 'confirmed' if index == 2 else None)
            self.assertEqual(use.public()['observed'], dict(gold=9000, skill_points=5, skill=row()))
            self.assertEqual(use.public()['expected'], expected())

    def test_nonzero_cost_original_balances_then_consumption_in_every_order(self):
        for packets in itertools.permutations((points(3), gold(), learned(allocated=2))):
            use = intent(profile=profile(learning_sp=2))
            self.assertIsNone(use.observe(points(), sequence=11))
            self.assertIsNone(use.observe(gold(12000), sequence=12))
            for index, packet in enumerate(packets):
                self.assertEqual(use.observe(packet, sequence=13 + index),
                                 'confirmed' if index == 2 else None)
            self.assertEqual(use.public()['observed'],
                             dict(gold=9000, skill_points=3, skill=row(allocated=2)))

    def test_missing_evidence_and_same_value_gold_are_not_implicit_receipts(self):
        for missing in range(3):
            use = intent(profile=profile(learning_gold=0))
            packets = (points(), gold(12000), learned())
            for index, packet in enumerate(packets):
                if index != missing:
                    self.assertIsNone(use.observe(packet, sequence=11 + index))
            self.assertEqual(use.finish(), 'unconfirmed')
            self.assertIsNone(use.public()['observed'][('skill_points', 'gold', 'skill')[missing]])
        use = intent(expected=expected(gold=0, skill_points=0),
                     profile=profile(learning_gold=0))
        use.observe(gold(0), sequence=11)
        use.observe(points(0), sequence=12)
        self.assertEqual(use.observe(learned(), sequence=13), 'confirmed')

    def test_duplicate_evidence_and_tail_variants_are_idempotent(self):
        use = intent()
        use.observe(learned(), sequence=11)
        before = use.public()
        self.assertIsNone(use.observe(learned(tail=b'ABCD'), sequence=12))
        self.assertEqual(use.public(), before)
        use.observe(points(), sequence=13)
        before = use.public()
        self.assertIsNone(use.observe(points(), sequence=14))
        self.assertEqual(use.public(), before)
        self.assertEqual(use.observe(gold(), sequence=15), 'confirmed')

    def test_gold_and_sp_consumption_rollback_and_unexpected_balances_conflict(self):
        for packet in (gold(8999), gold(9001), gold(12001), points(2), points(4), points(6)):
            use = intent(profile=profile(learning_sp=2))
            self.assertEqual(use.observe(packet, sequence=11), 'conflict')
        for consumed, original in ((gold(), gold(12000)), (points(3), points())):
            use = intent(profile=profile(learning_sp=2))
            self.assertIsNone(use.observe(consumed, sequence=11))
            self.assertEqual(use.observe(original, sequence=12), 'conflict')

    def test_wrong_skill_level_allocation_competing_47_and_4a_conflict(self):
        competing = (b'\x47\x01', b'\x47\0\0\0', b'\x4a\0',
                     b'\x4a\x01' + learned()[1:])
        for packet in (learned(skill=2), learned(level=1), learned(allocated=1), *competing):
            use = intent()
            self.assertEqual(use.observe(packet, sequence=11), 'conflict')
            observed = use.public()['observed']
            self.assertEqual(observed, None if packet[0] != 0x49 else
                             dict(gold=None, skill_points=None, skill=learned_skill(packet)))
        use = intent()
        use.observe(learned(), sequence=11)
        self.assertEqual(use.observe(learned(level=1), sequence=12), 'conflict')

    def test_a7_success_and_refusal_text_never_decide_learning(self):
        use = intent()
        for text in ('你已经成功学习了', '不符合条件', 'GP不够！', ''):
            packet = b'\xa7\x00\x00\x01\x00\x00' + text.encode('gb18030') + b'\0'
            self.assertIsNone(use.observe(packet, sequence=20))
        self.assertIsNone(use.observe(b'\x99\0', sequence=21))
        self.assertEqual(use.public(), intent().public())
        # Unrelated input does not consume the relevant receive floor.
        self.assertIsNone(use.observe(points(), sequence=11))
        self.assertEqual(use.finish(), 'unconfirmed')

    def test_strict_rx_floor_and_relevant_monotonic_sequences(self):
        use = intent()
        for seq in (0, 9, 10):
            self.assertIsNone(use.observe(None, sequence=seq))
        use.observe(learned(), sequence=12)
        before = use.public()
        for seq in (10, 11, 12):
            self.assertIsNone(use.observe(gold(), sequence=seq))
            self.assertIsNone(use.observe(None, sequence=seq))
        self.assertEqual(use.public(), before)
        use.observe(points(), sequence=13)
        self.assertEqual(use.observe(gold(), sequence=14), 'confirmed')

    def test_malformed_relevant_packets_atomic_including_competing_parsers(self):
        invalid = [None, [], True, '', b'', b'\x46', points() + b'\0',
                   b'\xbe', gold() + b'\0', b'\x47', b'\x47\x01\0', b'\x4a',
                   b'\x4a\x02' + learned()[1:] * 2, b'\x4a\0\0',
                   learned(skill=0), learned(level=10), learned() + b'\0']
        invalid += [learned()[:i] for i in range(1, 9)]
        for packet in invalid:
            use = intent()
            use.observe(points(), sequence=11)
            use.observe(gold(), sequence=12)
            before = copy.deepcopy(use.__dict__)
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                use.observe(packet, sequence=13)
            self.assertEqual(use.__dict__, before)
            self.assertEqual(use.observe(learned(), sequence=13), 'confirmed')
        for seq in (None, True, False, -1, CAP + 1, 11.0, '11'):
            use = intent()
            before = copy.deepcopy(use.__dict__)
            with self.assertRaises(ValueError):
                use.observe(points(), sequence=seq)
            self.assertEqual(use.__dict__, before)

    def test_expected_profile_and_rows_exact_fields(self):
        for field, value in (('expected', expected()), ('profile', profile())):
            invalid = [None, [], {}, value | {'extra': 1}]
            invalid += [{k: v for k, v in value.items() if k != missing} for missing in value]
            for item in invalid:
                with self.subTest(field=field, item=item), self.assertRaises(ValueError):
                    intent(**{field: item})
        for skills in (None, {}, (), [None], [[]], [{}], [row(2) | {'tail': 'ABCD'}],
                       [dict(skill=2, level=0)], [row(2), row(2)], [row()], [row(1, 9)],
                       [row(2)] * 32):
            with self.subTest(skills=skills), self.assertRaises(ValueError):
                intent(expected=expected(skills=skills))
        # Complete raw 4A rows retain level zero and opaque threshold semantics.
        rows = [row(i, 9, 65535) for i in range(2, 32)]
        self.assertEqual(intent(expected=expected(skills=rows)).public()['expected']['skills'], rows)

    def test_strict_input_integer_bounds_and_prerequisites(self):
        fields = [('expected', 'gold', (2 ** 32,)),
                  ('expected', 'skill_points', (65536,)),
                  ('profile', 'skill', (0, 32)),
                  ('profile', 'prerequisite_group', (1, 255, 256)),
                  ('profile', 'learning_gold', (2 ** 32,)),
                  ('profile', 'learning_sp', (65536,))]
        for section, field, extras in fields:
            for bad in (None, True, False, -1, 1.0, '1', *extras):
                value = (expected() if section == 'expected' else profile()) | {field: bad}
                with self.subTest(section=section, field=field, bad=bad), self.assertRaises(ValueError):
                    intent(**{section: value})
        for field, extras in (('skill', (0, 32)), ('level', (10,)), ('allocated_sp', (65536,))):
            for bad in (None, True, False, -1, 1.0, '1', *extras):
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                    intent(expected=expected(skills=[row(2) | {field: bad}]))
        for skill in (None, True, False, 0, 32, -1, 1.0, '1'):
            with self.assertRaises(ValueError):
                intent(skill=skill)
        for seq in (None, True, False, -1, CAP + 1, 1.0, '1'):
            with self.assertRaises(ValueError):
                intent(sequence=seq)
        for request_id in (None, True, 1, [], {}, '', 'a' * 81, 'a b', 'a\n', '中文'):
            with self.assertRaises(ValueError):
                intent(request_id=request_id)
        for changes in (dict(profile=profile(skill=2)), dict(expected=expected(gold=2999)),
                        dict(profile=profile(learning_sp=6)),
                        dict(profile=profile(prerequisite_group=1),
                             expected=expected(skills=[row(2, 9, 65535)]))):
            with self.assertRaises(ValueError):
                intent(**changes)

    def test_maximum_bounds_and_zero_final_balances(self):
        use = intent(skill=31, expected=expected(gold=2 ** 32 - 1, skill_points=65535),
                     profile=profile(skill=31, learning_gold=2 ** 32 - 1, learning_sp=65535),
                     request_id='A' * 80, sequence=0)
        use.observe(points(0), sequence=CAP - 2)
        use.observe(gold(0), sequence=CAP - 1)
        self.assertEqual(use.observe(learned(31, 0, 65535), sequence=CAP), 'confirmed')

    def test_finish_only_conflict_unconfirmed_and_terminals_latch(self):
        for status in ('confirmed', 'rejected', 'pending', 'cancelled', '', None, True, 1, []):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public(), intent().public())
        for status in ('confirmed', 'conflict', 'unconfirmed'):
            use = intent()
            if status == 'confirmed':
                use.observe(points(), sequence=11)
                use.observe(gold(), sequence=12)
                use.observe(learned(), sequence=13)
            else:
                self.assertEqual(use.finish(status), status)
            before = copy.deepcopy(use.__dict__)
            for call in (lambda: use.observe(None, sequence=None),
                         lambda: use.observe(gold(12000), sequence=14),
                         lambda: use.observe(learned(skill=2), sequence=15),
                         lambda: use.finish(), lambda: use.finish('conflict'),
                         lambda: use.finish('confirmed'), lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.__dict__, before)

    def test_constructor_public_and_wire_have_no_mutable_aliases(self):
        current, config = expected(skills=[row(2)]), profile()
        use = intent(expected=current, profile=config)
        wire = bytearray(learned())
        use.observe(wire, sequence=11)
        before = use.public()
        current['skills'][0]['level'] = 9
        current['skills'].clear()
        current['gold'] = 1
        config['learning_sp'] = 5
        config.clear()
        wire[:] = learned(skill=2)
        public = use.public()
        public['expected']['skills'][0]['allocated_sp'] = 65535
        public['expected'].clear()
        public['observed']['skill']['allocated_sp'] = 9
        public['observed']['gold'] = 0
        public['status'] = 'confirmed'
        self.assertEqual(use.public(), before)
        self.assertEqual(use._profile, profile())
        parsed = learned_skill(learned())
        parsed['level'] = 9
        use.observe(points(), sequence=12)
        self.assertEqual(use.observe(gold(), sequence=13), 'confirmed')
        self.assertEqual(use.public()['observed']['skill'], row())
        self.assertNotIn('profile', use.public())


if __name__ == '__main__':
    unittest.main()
