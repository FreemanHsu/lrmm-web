"""Synthetic parsed packet/state tests only; no transport or server access."""
import _paths
import copy
import struct
import unittest

from gameplay import inventory_delta, inventory_entry
from inventory_ops import move_request
from inventory_transfer import InventoryTransfer, plain_single


def record(slot, item=3704, count=10, **changes):
    return {'slot': slot, 'item': item, 'count': count, 'option': 0,
            'option_level': 0, 'duration': 0, 'synergy': 0,
            'synergy_level': 0, **changes}


def baseline(target=None):
    pocket = {'5': record(5), '20': record(20, 6162, 1, duration=900)}
    if target is not None:
        pocket['79'] = record(79, count=target)
    return pocket


_DEFAULT = object()


def intent(pocket=_DEFAULT, **changes):
    return InventoryTransfer(**{'request_id': 'transfer-1', 'source': 5,
        'target': 79, 'count': 1,
        'pocket': baseline() if pocket is _DEFAULT else pocket, **changes})


def packed(item):
    return struct.pack('<HHBBIBB', *(item[field] for field in (
        'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))


def delta(pocket, slot, item):
    body = bytes((0x85, slot, int(item is not None)))
    if item is not None:
        body += packed(item)
    parsed_slot, parsed = inventory_delta(body)
    if parsed is None:
        pocket.pop(str(parsed_slot), None)
    else:
        pocket[str(parsed_slot)] = parsed
    return parsed_slot


def snapshot(pocket):
    body = bytes((0x68, len(pocket)))
    for item in pocket.values():
        body += bytes((item['slot'],)) + packed(item)
    return inventory_entry(body + b'\0')['pocket']


def expected(pocket, count):
    after = copy.deepcopy(pocket)
    after['5']['count'] -= count
    if not after['5']['count']:
        del after['5']
    after['79'] = record(79, count=pocket.get('79', {}).get('count', 0) + count)
    return after


class InventoryTransferTests(unittest.TestCase):
    def test_public_contract_and_readonly_identity(self):
        for target in (None, 30):
            before = baseline(target)
            use = intent(before)
            self.assertEqual(use.public(), {
                'kind': 'transfer', 'request_id': 'transfer-1', 'source_slot': 5,
                'target_slot': 79, 'count': 1, 'item': before['5'],
                'target_item': before.get('79'), 'mode': 'split' if target is None else 'merge'})
            self.assertEqual((use.request_id, use.source, use.target), ('transfer-1', 5, 79))
            for name in ('request_id', 'source', 'target'):
                with self.assertRaises(AttributeError):
                    setattr(use, name, 1)

    def test_split_q1_q_s_minus_one_and_merge_partial_all_capacity_both_orders(self):
        for target, count in ((None, 1), (None, 9), (30, 1), (30, 10),
                              (998, 1), (990, 9), (989, 10)):
            for order in ((5, 79), (79, 5)):
                with self.subTest(target=target, count=count, order=order):
                    before = baseline(target)
                    after = expected(before, count)
                    use, pocket = intent(before, count=count), copy.deepcopy(before)
                    self.assertEqual(move_request(use.source, use.target, count),
                                     bytes((0x83, 0, 5, 79, count, 0)))
                    for i, slot in enumerate(order):
                        observed = delta(pocket, slot, after.get(str(slot)))
                        saved = copy.deepcopy(pocket)
                        self.assertEqual(use.observe(pocket, observed),
                                         None if i == 0 else 'confirmed')
                        self.assertEqual(pocket, saved)
                    self.assertEqual(pocket, after)

    def test_wire_u16_and_slot_zero_boundaries(self):
        pocket = {'79': record(79, count=999)}
        use = intent(pocket, source=79, target=0, count=998)
        self.assertEqual(move_request(use.source, use.target, use.public()['count']),
                         bytes.fromhex('83004f00e603'))
        self.assertIsNone(use.observe({'79': record(79, count=1)}, 79))
        self.assertEqual(use.observe({'79': record(79, count=1),
                                      '0': record(0, count=998)}, 0), 'confirmed')

    def test_full_bag_merge_needs_no_empty_slot(self):
        pocket = {str(i): record(i, 107, 1) for i in range(80)}
        pocket.update({'5': record(5), '79': record(79, count=989)})
        use, after = intent(pocket, count=10), expected(pocket, 10)
        self.assertIsNone(use.observe(after, 79))
        self.assertEqual(use.observe(after, 5), 'confirmed')

    def test_duplicates_unrelated_and_default_calls_never_supply_other_85(self):
        for slot in (5, 79):
            use, after = intent(), expected(baseline(), 1)
            for observed in (None, slot, slot, 20, 0, None):
                self.assertIsNone(use.observe(after, observed))
            self.assertEqual(use.observe(after, 79 if slot == 5 else 5), 'confirmed')

    def test_both_unchanged_related_85s_reject_in_either_order(self):
        for target in (None, 30):
            for order in ((5, 79), (79, 5)):
                pocket = baseline(target)
                use = intent(pocket)
                self.assertIsNone(use.observe(pocket, order[0]))
                self.assertIsNone(use.observe(pocket, order[0]))
                self.assertEqual(use.observe(pocket, order[1]), 'rejected')

    def test_wrong_quantity_and_each_selected_property_conflict(self):
        for target in (None, 30):
            before = baseline(target)
            for slot in (5, 79):
                for field in ('item', 'count', 'option', 'option_level',
                              'duration', 'synergy', 'synergy_level'):
                    with self.subTest(target=target, slot=slot, field=field):
                        after = expected(before, 2)
                        after[str(slot)][field] += 1
                        self.assertEqual(intent(before, count=2).observe(after, slot), 'conflict')
            for after in ({}, {'5': before['5']}, expected(before, 3)):
                self.assertEqual(intent(before, count=2).observe(after, 5), 'conflict')

    def test_unrelated_asset_changes_conflict_even_before_related_evidence(self):
        for field in ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level'):
            pocket = baseline()
            pocket['20'][field] += 1
            self.assertEqual(intent().observe(pocket, 20), 'conflict')
        for pocket in ({'5': record(5)}, {**baseline(), '0': record(0)},
                       {'5': record(5), '21': record(21, 6162, 1)}):
            self.assertEqual(intent().observe(pocket, 20), 'conflict')

    def test_unrelated_duration_drift_allowed_but_is_not_evidence(self):
        for duration in (0, 899, 4294967295):
            use, pocket = intent(), baseline()
            pocket['20']['duration'] = duration
            self.assertIsNone(use.observe(pocket, 20))
            pocket.update(expected(pocket, 1))
            self.assertIsNone(use.observe(pocket, 5))
            self.assertEqual(use.observe(pocket, 79), 'confirmed')

    def test_changed_slot_cannot_regress_while_waiting_for_other_slot(self):
        for slot in (5, 79):
            pocket = baseline()
            after = expected(pocket, 1)
            use = intent()
            delta(pocket, slot, after[str(slot)])
            self.assertIsNone(use.observe(pocket, slot))
            self.assertEqual(use.observe(baseline(), slot), 'conflict')

    def test_partial_result_with_both_slots_observed_conflicts(self):
        for changed_slot in (5, 79):
            pocket = baseline()
            after = expected(pocket, 1)
            delta(pocket, changed_slot, after[str(changed_slot)])
            use = intent()
            self.assertIsNone(use.observe(pocket, changed_slot))
            self.assertEqual(use.observe(pocket, 79 if changed_slot == 5 else 5), 'conflict')

    def test_full_snapshot_never_substitutes_missing_related_85(self):
        for target, count in ((None, 1), (30, 1), (30, 10)):
            for first in (None, 5, 79):
                before = baseline(target)
                after = expected(before, count)
                use = intent(before, count=count)
                if first is not None:
                    partial = copy.deepcopy(before)
                    delta(partial, first, after.get(str(first)))
                    self.assertIsNone(use.observe(partial, first))
                self.assertEqual(use.observe(snapshot(after), full=True), 'unconfirmed')
                self.assertEqual(use.observe(after, 5), 'unconfirmed')
                self.assertEqual(use.observe(after, 79), 'unconfirmed')

    def test_full_unchanged_rejects_and_partial_or_unexpected_conflicts(self):
        for target in (None, 30):
            before = baseline(target)
            self.assertEqual(intent(before).observe(snapshot(before), full=True), 'rejected')
            for slot in (5, 79):
                partial = copy.deepcopy(before)
                after = expected(before, 1)
                delta(partial, slot, after[str(slot)])
                self.assertEqual(intent(before).observe(snapshot(partial), full=True), 'conflict')
                use = intent(before)
                self.assertIsNone(use.observe(partial, slot))
                self.assertEqual(use.observe(snapshot(before), full=True), 'conflict')
            self.assertEqual(intent(before).observe(snapshot(expected(before, 2)), full=True),
                             'conflict')

    def test_constructor_rejects_unsupported_source_target_and_quantities(self):
        invalid = [{}, {'79': record(79)}]
        for slot in (5, 79):
            for field, values in {'item': (107,), 'count': (0, 1000),
                                   'duration': (1,), 'option': (1,), 'option_level': (1,),
                                   'synergy': (1,), 'synergy_level': (1,)}.items():
                for value in values:
                    pocket = baseline(30)
                    pocket[str(slot)][field] = value
                    invalid.append(pocket)
        for pocket in invalid:
            with self.subTest(pocket=pocket), self.assertRaises(ValueError):
                intent(pocket)
        for target, count in ((None, 10), (None, 11), (30, 11), (999, 1), (998, 2)):
            with self.subTest(target=target, count=count), self.assertRaises(ValueError):
                intent(baseline(target), count=count)

    def test_strict_request_id_slot_and_count_inputs(self):
        for value in ('', 'x' * 81, '字', 'é', '１２', 'a b', 'x/y', 'line\n',
                      None, True, 1, [], {}):
            with self.subTest(request_id=value), self.assertRaises(ValueError):
                intent(request_id=value)
        for value in ('x', 'A_z-09', 'x' * 80):
            self.assertEqual(intent(request_id=value).request_id, value)
        for field in ('source', 'target', 'count'):
            for value in (-1, True, False, 1.0, '1', None, [], {}, 65536):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    intent(**{field: value})
        for changes in ({'source': 80}, {'target': 80}, {'target': 5}, {'count': 0}):
            with self.assertRaises(ValueError):
                intent(**changes)

    def test_strict_complete_pocket_schema_and_atomic_invalid_observations(self):
        invalid = [None, [], {'5': None}, {'5': {}}, {5: record(5)},
                   {'05': record(5)}, {'+5': record(5)}, {' 5': record(5)},
                   {'5': record(6)}, {'5': record(5), '05': record(5)},
                   {'5': {**record(5), 'extra': 1}}]
        bounds = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
                  'option_level': 255, 'duration': 4294967295, 'synergy': 255,
                  'synergy_level': 255}
        for field, bound in bounds.items():
            invalid.append({'5': {k: v for k, v in record(5).items() if k != field}})
            invalid.extend({'5': record(5, **{field: value})} if field != 'slot'
                           else {'5': record(value)}
                           for value in (-1, bound + 1, True, 1.0, '1', None))
        for pocket in invalid:
            with self.subTest(pocket=pocket):
                with self.assertRaises(ValueError):
                    intent(pocket)
                use = intent()
                with self.assertRaises(ValueError):
                    use.observe(pocket, 5)
                after = expected(baseline(), 1)
                self.assertIsNone(use.observe(after, 79))
                self.assertEqual(use.observe(after, 5), 'confirmed')

    def test_unrelated_record_accepts_all_wire_bounds(self):
        pocket = baseline()
        pocket['0'] = record(0, 0, 0)
        pocket['20'] = record(20, 65535, 65535, option=255, option_level=255,
                              duration=4294967295, synergy=255, synergy_level=255)
        self.assertIsNone(intent(pocket).observe(pocket, 20))

    def test_invalid_metadata_and_finish_do_not_accumulate_evidence(self):
        for kwargs in ({'slot': True}, {'slot': 5.0}, {'slot': '5'}, {'slot': -1},
                       {'slot': 80}, {'full': 1}, {'full': None}, {'slot': 5, 'full': True}):
            use, after = intent(), expected(baseline(), 1)
            with self.assertRaises(ValueError):
                use.observe(after, **kwargs)
            self.assertIsNone(use.observe(after, 79))
            self.assertEqual(use.observe(after, 5), 'confirmed')
        for status in ('confirmed', 'rejected', 'pending', None, [], True, 1):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')

    def test_all_terminal_states_ignore_late_malformed_data_and_cannot_upgrade(self):
        for status in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            use, after = intent(), expected(baseline(), 1)
            if status == 'confirmed':
                use.observe(after, 5)
                use.observe(after, 79)
            elif status == 'rejected':
                use.observe(baseline(), full=True)
            else:
                use.finish(status)
            public = use.public()
            for call in (lambda: use.observe(after, 5), lambda: use.observe(after, 79),
                         lambda: use.observe(after, full=True),
                         lambda: use.observe(None, slot=[], full=None),
                         lambda: use.finish('confirmed'), lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), public)

    def test_constructor_public_and_observation_alias_isolation(self):
        before = baseline(30)
        use = intent(before)
        original = copy.deepcopy(before)
        before['5']['count'] = 999
        before['79']['option'] = 1
        before['20']['count'] = 2
        public = use.public()
        public['item']['count'] = 1
        public['target_item']['count'] = 1
        self.assertEqual(use.public()['item'], original['5'])
        self.assertEqual(use.public()['target_item'], original['79'])
        partial = copy.deepcopy(original)
        partial['5']['count'] -= 1
        saved = copy.deepcopy(partial)
        self.assertIsNone(use.observe(partial, 5))
        self.assertEqual(partial, saved)
        partial['20']['count'] = 999
        after = expected(original, 1)
        saved = copy.deepcopy(after)
        self.assertEqual(use.observe(after, 79), 'confirmed')
        self.assertEqual(after, saved)


def swap_baseline():
    return {'3': record(3, 5904, 1), '4': record(4, 5905, 1),
            '20': record(20, 6162, 1, duration=900)}


def swap_intent(pocket=None, **changes):
    return InventoryTransfer(**{'request_id': 'swap-1', 'source': 3,
        'target': 4, 'count': 1,
        'pocket': swap_baseline() if pocket is None else pocket, **changes})


def swapped(before):
    return {**copy.deepcopy(before), '3': {**before['4'], 'slot': 3},
            '4': {**before['3'], 'slot': 4}}


class InventorySwapTests(unittest.TestCase):
    def test_plain_single_strict_complete_predicate_and_boundaries(self):
        for slot in (0, 79):
            for item in (1, 3704, 5904, 65535):
                self.assertTrue(plain_single(record(slot, item, 1)))
        invalid = [None, [], {}, {**record(3, 5904, 1), 'extra': 0}]
        for field in record(3):
            original = record(3, 5904, 1)
            invalid.append({k: v for k, v in original.items() if k != field})
            for value in (True, False, 1.0, '1', None, -1):
                invalid.append({**original, field: value})
        for field, value in (('slot', 80), ('item', 0), ('item', 65536),
                             ('count', 0), ('count', 2), ('option', 1),
                             ('option_level', 1), ('duration', 1),
                             ('synergy', 1), ('synergy_level', 1)):
            invalid.append({**record(3, 5904, 1), field: value})
        for value in invalid:
            with self.subTest(record=value):
                self.assertFalse(plain_single(value))

    def test_distinct_plain_singles_only_and_original_3704_merge(self):
        invalid = []
        for slot in ('3', '4'):
            for field, value in (('count', 0), ('count', 2), ('item', 0),
                                 ('option', 1), ('option_level', 1),
                                 ('duration', 1), ('synergy', 1), ('synergy_level', 1)):
                pocket = swap_baseline()
                pocket[slot][field] = value
                invalid.append(pocket)
            pocket = swap_baseline()
            del pocket[slot]
            invalid.append(pocket)
        same_item = swap_baseline()
        same_item['4']['item'] = 5904
        invalid.append(same_item)
        for pocket in invalid:
            with self.subTest(pocket=pocket), self.assertRaises(ValueError):
                swap_intent(pocket)
        for count in (0, 2, True, 1.0, '1', 65536):
            with self.subTest(count=count), self.assertRaises(ValueError):
                swap_intent(count=count)
        with self.assertRaises(ValueError):
            swap_intent(target=3)
        for pair in ((1, 65535), (3704, 5905), (5904, 3704)):
            before = swap_baseline()
            before['3']['item'], before['4']['item'] = pair
            self.assertEqual(swap_intent(before).public()['mode'], 'swap')
        before = swap_baseline()
        before['3']['item'] = before['4']['item'] = 3704
        self.assertEqual(swap_intent(before).public()['mode'], 'merge')

    def test_public_wire_and_two_actual_parsed_deltas_both_orders(self):
        for order in ((3, 4), (4, 3)):
            before = swap_baseline()
            use, pocket, after = swap_intent(before), copy.deepcopy(before), swapped(before)
            self.assertEqual(use.public(), {
                'kind': 'transfer', 'request_id': 'swap-1', 'source_slot': 3,
                'target_slot': 4, 'count': 1, 'item': before['3'],
                'target_item': before['4'], 'mode': 'swap'})
            self.assertEqual(move_request(use.source, use.target, use.public()['count']),
                             bytes.fromhex('830003040100'))
            for index, slot in enumerate(order):
                observed = delta(pocket, slot, after[str(slot)])
                saved = copy.deepcopy(pocket)
                self.assertEqual(use.observe(pocket, observed),
                                 None if index == 0 else 'confirmed')
                self.assertEqual(pocket, saved)
            self.assertEqual(pocket, after)
            self.assertEqual(sorted((v['item'], v['count']) for v in pocket.values()),
                             sorted((v['item'], v['count']) for v in before.values()))

    def test_duplicates_unrelated_updates_and_unchanged_rejection(self):
        for first, second in ((3, 4), (4, 3)):
            before, after = swap_baseline(), swapped(swap_baseline())
            use = swap_intent(before)
            for slot in (None, first, first, 20, None):
                self.assertIsNone(use.observe(after, slot))
            self.assertEqual(use.observe(after, second), 'confirmed')
            use = swap_intent(before)
            self.assertIsNone(use.observe(before, first))
            self.assertIsNone(use.observe(before, first))
            self.assertEqual(use.observe(before, second), 'rejected')

    def test_single_delta_partial_and_regression_never_confirm(self):
        for first, second in ((3, 4), (4, 3)):
            before = swap_baseline()
            partial = copy.deepcopy(before)
            delta(partial, first, swapped(before)[str(first)])
            use = swap_intent(before)
            self.assertIsNone(use.observe(partial, first))
            self.assertEqual(use.observe(partial, second), 'conflict')
            use = swap_intent(before)
            self.assertIsNone(use.observe(partial, first))
            self.assertEqual(use.observe(before, first), 'conflict')
            use = swap_intent(before)
            self.assertIsNone(use.observe(partial, first))
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
            self.assertEqual(use.observe(swapped(before), second), 'unconfirmed')

    def test_full_snapshot_is_not_swap_ack_and_terminal_never_upgrades(self):
        before, after = swap_baseline(), swapped(swap_baseline())
        for first in (None, 3, 4):
            use = swap_intent(before)
            if first is not None:
                partial = copy.deepcopy(before)
                delta(partial, first, after[str(first)])
                self.assertIsNone(use.observe(partial, first))
            self.assertEqual(use.observe(snapshot(after), full=True), 'unconfirmed')
            for slot in (3, 4):
                self.assertEqual(use.observe(after, slot), 'unconfirmed')
        self.assertEqual(swap_intent(before).observe(snapshot(before), full=True), 'rejected')
        for slot in (3, 4):
            partial = copy.deepcopy(before)
            delta(partial, slot, after[str(slot)])
            self.assertEqual(swap_intent(before).observe(snapshot(partial), full=True), 'conflict')
        for status in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            use = swap_intent(before)
            if status == 'confirmed':
                use.observe(after, 3)
                use.observe(after, 4)
            elif status == 'rejected':
                use.observe(before, full=True)
            else:
                use.finish(status)
            self.assertEqual(use.observe(None, slot=[], full=None), status)
            self.assertEqual(use.observe(after, full=True), status)
            self.assertEqual(use.finish('confirmed'), status)

    def test_selected_and_other_slot_drift_conflict(self):
        before = swap_baseline()
        for slot in ('3', '4', '20'):
            for field in ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level'):
                pocket = swapped(before)
                pocket[slot][field] += 10 if field == 'item' else 1
                with self.subTest(slot=slot, field=field):
                    self.assertEqual(swap_intent(before).observe(pocket, int(slot)), 'conflict')
        for slot in ('3', '4'):
            pocket = swapped(before)
            pocket[slot]['duration'] = 1
            self.assertEqual(swap_intent(before).observe(pocket, int(slot)), 'conflict')
        for slot in ('3', '4', '20'):
            pocket = swapped(before)
            del pocket[slot]
            self.assertEqual(swap_intent(before).observe(pocket, int(slot)), 'conflict')
        pocket = swapped(before)
        pocket['0'] = record(0, 107, 1)
        self.assertEqual(swap_intent(before).observe(pocket, 0), 'conflict')
        use, pocket = swap_intent(before), swapped(before)
        pocket['20']['duration'] = 899
        self.assertIsNone(use.observe(pocket, 20))
        self.assertIsNone(use.observe(pocket, 3))
        self.assertEqual(use.observe(pocket, 4), 'confirmed')

    def test_full_bag_swap_and_copy_isolation(self):
        before = {str(i): record(i, 107, 1) for i in range(80)}
        before.update(swap_baseline())
        original = copy.deepcopy(before)
        use, after = swap_intent(before), swapped(before)
        before['3']['item'] = 999
        public = use.public()
        public['item']['item'] = 999
        public['target_item']['count'] = 999
        self.assertEqual(use.public()['item'], original['3'])
        self.assertEqual(use.public()['target_item'], original['4'])
        self.assertIsNone(use.observe(after, 3))
        self.assertEqual(use.observe(after, 4), 'confirmed')
        self.assertEqual(len(after), 80)


if __name__ == '__main__':
    unittest.main()
