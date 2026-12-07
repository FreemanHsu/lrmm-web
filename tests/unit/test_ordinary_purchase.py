"""Offline synthetic profiles exercise algorithms; they grant no production access."""
import _paths
import copy
import unittest

from shop_purchase import OrdinaryPurchase, purchase_quote
from shop_purchase_profile import ordinary_purchase_profile


def profile(**changes):
    # Deliberately fictional; never add this fixture to the production provider.
    return {'profile_id': 'synthetic-stack-v1', 'item': 60000, 'max_count': 10,
            'generation': 'ordinary-zero-v1', 'expected_new_fields': {
                'option': 0, 'option_level': 0, 'duration': 0,
                'synergy': 0, 'synergy_level': 0}, **changes}


def record(slot, item=60000, count=1, **changes):
    return dict(slot=slot, item=item, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0) | changes


def baseline():
    # Insertion order differs from slot order. 1 cannot contain the whole q=4.
    return {'9': record(9, count=2), '4': record(4, count=6),
            '1': record(1, count=8), '0': record(0, 123, duration=99)}


def after():
    value = baseline()
    value['4']['count'] = 10
    return value


def intent(**changes):
    return OrdinaryPurchase(**dict(request_id='purchase-1', pocket=baseline(),
                                   gold=1000, rx_seq=10, profile=profile(),
                                   quantity=4, unit_price=7) | changes)


class OrdinaryPurchaseTests(unittest.TestCase):
    def test_public_shape_and_target_is_not_disclosed_before_observation(self):
        self.assertEqual(intent().public(), {
            'kind': 'shop_purchase', 'request_id': 'purchase-1', 'item': 60000,
            'quantity': 4, 'unit_price': 7, 'total_price': 28,
            'profile_id': 'synthetic-stack-v1', 'gold_before': 1000,
            'expected_gold_after': 972, 'inventory_observed': False,
            'gold_observed': False, 'gold_received': False,
            'slot': None, 'status': 'pending'})

    def test_first_stack_with_full_capacity_skips_small_stack_before_empty_slot(self):
        for inventory_first in (True, False):
            use = intent()
            calls = [lambda: use.observe_inventory(after(), 4, 11),
                     lambda: use.observe_gold(972, 12)]
            if not inventory_first:
                calls.reverse()
            self.assertIsNone(calls[0]())
            self.assertEqual(calls[1](), 'confirmed')
            self.assertEqual(use.public()['slot'], 4)

    def test_different_fitting_stack_and_split_quantity_both_conflict(self):
        alternate = baseline()
        alternate['9']['count'] += 4
        split = baseline()
        split['1']['count'] += 2
        split['4']['count'] += 2
        empty = baseline() | {'2': record(2, count=4)}
        for changed, slot in ((alternate, 9), (split, 1), (empty, 2)):
            with self.subTest(slot=slot):
                self.assertEqual(intent().observe_inventory(changed, slot, 11), 'conflict')

    def test_full_pocket_can_merge_but_never_split_across_insufficient_stacks(self):
        before = {str(i): record(i, 123) for i in range(80)}
        before['70'] = record(70, count=6)
        use = intent(pocket=before)
        changed = copy.deepcopy(before)
        changed['70']['count'] = 10
        use.observe_inventory(changed, 70, 11)
        self.assertEqual(use.observe_gold(972, 12), 'confirmed')
        before['70']['count'] = 8
        before['71'] = record(71, count=8)
        with self.assertRaises(ValueError):
            intent(pocket=before)

    def test_first_empty_when_no_stack_can_hold_all(self):
        before = {'0': record(0, 123), '2': record(2, count=8)}
        changed = copy.deepcopy(before) | {'1': record(1, count=4)}
        use = intent(pocket=before)
        use.observe_gold(972, 11)
        self.assertEqual(use.observe_inventory(changed, 1, 12), 'confirmed')
        wrong = copy.deepcopy(before) | {'3': record(3, count=4)}
        self.assertEqual(intent(pocket=before).observe_inventory(wrong, 3, 11), 'conflict')

    def test_nonstacking_806_selects_first_empty_without_merging(self):
        before = {'0': record(0, 806), '2': record(2, 806)}
        args = dict(profile=ordinary_purchase_profile(806), quantity=1, unit_price=100,
                    pocket=before)
        use = intent(**args)
        changed = copy.deepcopy(before) | {'1': record(1, 806)}
        use.observe_inventory(changed, 1, 11)
        self.assertEqual(use.observe_gold(900, 12), 'confirmed')
        wrong = copy.deepcopy(before)
        wrong['0']['count'] = 2
        self.assertEqual(intent(**args).observe_inventory(wrong, 0, 11), 'conflict')
        with self.assertRaises(ValueError):
            intent(**(args | {'quantity': 2}))

    def test_target_delta_metadata_required_for_inventory_proof(self):
        use = intent()
        use.observe_gold(972, 11)
        self.assertIsNone(use.observe_inventory(after(), 0, 12))
        self.assertIsNone(use.public()['slot'])
        self.assertEqual(use.observe_inventory(after(), 4, 13), 'confirmed')

    def test_non_target_other_item_duration_can_elapse(self):
        use = intent()
        before = baseline()
        before['0']['duration'] = 98
        self.assertIsNone(use.observe_inventory(before, 0, 11))
        changed = after()
        changed['0']['duration'] = 0
        self.assertIsNone(use.observe_inventory(changed, 4, 12))
        self.assertEqual(use.observe_gold(972, 13), 'confirmed')

    def test_every_stable_non_target_field_and_same_item_duration_are_protected(self):
        for slot in ('0', '1', '9'):
            fields = ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level')
            if slot != '0':
                fields += ('duration',)
            for field in fields:
                changed = after()
                changed[slot][field] += 1
                with self.subTest(slot=slot, field=field):
                    self.assertEqual(intent().observe_inventory(changed, 4, 11), 'conflict')

    def test_complete_postimage_rejects_missing_extra_moved_and_wrong_target_records(self):
        variants = []
        changed = after(); del changed['0']; variants.append(changed)
        variants.append(after() | {'3': record(3, 123)})
        changed = after(); changed['2'] = changed.pop('0'); changed['2']['slot'] = 2
        variants.append(changed)
        for field in ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            changed = after(); changed['4'][field] -= 1 if field == 'count' else -1
            variants.append(changed)
        for changed in variants:
            with self.subTest(changed=changed):
                self.assertEqual(intent().observe_inventory(changed, 4, 11), 'conflict')

    def test_every_same_id_record_must_be_ordinary_and_within_limit(self):
        for field in ('count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            for value in ((0, 11) if field == 'count' else (1,)):
                before = baseline(); before['9'][field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    intent(pocket=before)

    def test_unchanged_received_balance_never_confirms_and_reversal_conflicts(self):
        use = intent()
        self.assertIsNone(use.observe_gold(1000, 11))
        self.assertTrue(use.public()['gold_received'])
        self.assertFalse(use.public()['gold_observed'])
        self.assertIsNone(use.observe_inventory(after(), 4, 12))
        self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
        use = intent()
        use.observe_gold(972, 11)
        self.assertEqual(use.observe_gold(1000, 12), 'conflict')

    def test_partial_duplicates_and_inventory_reversal(self):
        for kind in ('gold', 'inventory'):
            use = intent()
            for seq in (11, 12, 13):
                result = (use.observe_gold(972, seq) if kind == 'gold'
                          else use.observe_inventory(after(), 4, seq))
                self.assertIsNone(result)
            if kind == 'inventory':
                self.assertEqual(use.observe_inventory(baseline(), 4, 14), 'conflict')
            else:
                self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')

    def test_unexpected_gold_conflicts(self):
        for gold in (0, 971, 973, 1001, 4294967295):
            self.assertEqual(intent().observe_gold(gold, 11), 'conflict')

    def test_old_events_ignore_even_malformed_payloads(self):
        use = intent()
        initial = use.public()
        for seq in (0, 9, 10):
            self.assertIsNone(use.observe_inventory(None, None, seq))
            self.assertIsNone(use.observe_gold(None, seq))
        self.assertEqual(use.public(), initial)

    def test_terminal_latch_precedes_validation_and_cannot_be_filled_by_recovery(self):
        for status in ('confirmed', 'conflict', 'unconfirmed'):
            use = intent()
            use.observe_inventory(after(), 4, 11)
            if status == 'confirmed':
                use.observe_gold(972, 12)
            else:
                use.finish(status)
            frozen = use.public()
            for call in (lambda: use.observe_inventory(None, None, None),
                         lambda: use.observe_gold(None, None),
                         lambda: use.observe_gold(972, 99),
                         lambda: use.observe_inventory(after(), 4, 100),
                         lambda: use.finish('pending')):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), frozen)

    def test_no_external_confirm_or_reject(self):
        for state in ('confirmed', 'rejected', 'pending', None, [], True):
            with self.assertRaises(ValueError):
                intent().finish(state)

    def test_copy_isolation_for_profile_pocket_observation_and_public(self):
        before, approved = baseline(), profile()
        use = intent(pocket=before, profile=approved)
        before['4']['count'] = 1
        approved['expected_new_fields']['option'] = 1
        approved['item'] = 123
        result = use.public(); result['item'] = 123; result['status'] = 'confirmed'
        changed = after(); original = copy.deepcopy(changed)
        use.observe_inventory(changed, 4, 11)
        self.assertEqual(changed, original)
        changed['4']['count'] = 1
        self.assertEqual(use.public()['item'], 60000)
        self.assertEqual(use.observe_gold(972, 12), 'confirmed')

    def test_wire_record_and_observation_validation_is_atomic(self):
        invalid = [None, [], {'1': {}}, {1: record(1)}, {'01': record(1)},
                   {'2': record(1)}, {'1': record(1) | {'extra': 0}}]
        bounds = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
                  'option_level': 255, 'duration': 4294967295,
                  'synergy': 255, 'synergy_level': 255}
        for field, bound in bounds.items():
            for value in (-1, bound + 1, True, 1.0, None, '1'):
                invalid.append({'1': record(1) | {field: value}})
        use = intent(); frozen = use.public()
        for pocket in invalid:
            with self.assertRaises(ValueError):
                intent(pocket=pocket)
            with self.assertRaises(ValueError):
                use.observe_inventory(pocket, 4, 11)
            self.assertEqual(use.public(), frozen)
        for bad in (-1, True, 1.0, '1', None):
            with self.assertRaises(ValueError):
                intent(rx_seq=bad)
            with self.assertRaises(ValueError):
                use.observe_inventory(after(), 4, bad)
            with self.assertRaises(ValueError):
                use.observe_gold(972, bad)
        for bad in (-1, 80, True, 4.0, '4', None):
            with self.assertRaises(ValueError):
                use.observe_inventory(after(), bad, 11)
        for bad in (-1, 4294967296, True, 972.0, '972', None):
            with self.assertRaises(ValueError):
                use.observe_gold(bad, 11)
        self.assertEqual(use.public(), frozen)

    def test_request_id_must_be_bounded_ascii(self):
        for value in ('', 'x' * 81, 'a b', 'x\n', '中文', True, 1, None, []):
            with self.assertRaises(ValueError):
                intent(request_id=value)
        for value in ('x', 'a_A-0', 'x' * 80):
            self.assertEqual(intent(request_id=value).public()['request_id'], value)


class PurchaseQuoteTests(unittest.TestCase):
    def test_exact_total_and_affordable_max_are_independent_of_quantity(self):
        self.assertEqual(purchase_quote(profile(), 4, 7, 50), {
            'item': 60000, 'profile_id': 'synthetic-stack-v1', 'quantity': 4,
            'unit_price': 7, 'total_price': 28, 'affordable_max': 7})
        use = intent(profile=profile(max_count=65535), quantity=65535,
                     unit_price=65537, gold=4294967295, pocket={})
        use.observe_inventory({'0': record(0, count=65535)}, 0, 11)
        self.assertEqual(use.observe_gold(0, 12), 'confirmed')

    def test_quantity_price_balance_types_zero_and_overflow_rejected(self):
        for field, values in (
                ('quantity', (0, -1, 11, 65536, True, 1.0, '1', None)),
                ('unit_price', (0, -1, 4294967296, True, 1.0, '1', None)),
                ('gold', (-1, 4294967296, True, 1000.0, '1000', None, 27))):
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    intent(**{field: value})
        with self.assertRaisesRegex(ValueError, 'overflow'):
            intent(quantity=2, unit_price=2147483648, gold=4294967295)
        with self.assertRaisesRegex(ValueError, 'Insufficient'):
            purchase_quote(profile(), 1, 1, 0)

    def test_profile_requires_explicit_zero_generation_and_valid_limits(self):
        invalid = [None, [], {}, profile(generation='unknown'), profile(generation=None),
                   profile(expected_new_fields={}), profile(profile_id=''),
                   profile(profile_id='bad/name'), profile(type=60), profile(type=True),
                   profile(raw_max_count=0), profile(raw_max_count=True)]
        for field, high in (('item', 65535), ('max_count', 65535)):
            for value in (0, -1, high + 1, True, 1.0, '1', None):
                invalid.append(profile(**{field: value}))
        for field in ('duration', 'duration_type', 'make_synergy_type', 'make_synergy_level'):
            invalid.extend([profile(**{field: 1}), profile(**{field: False})])
        for field in profile()['expected_new_fields']:
            for value in (1, False, 0.0, None):
                value_profile = profile(); value_profile['expected_new_fields'][field] = value
                invalid.append(value_profile)
        for value in invalid:
            with self.subTest(profile=value), self.assertRaises(ValueError):
                intent(profile=value)


if __name__ == '__main__':
    unittest.main()
