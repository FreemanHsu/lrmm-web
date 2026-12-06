"""Synthetic offline evidence-window tests, not live purchase evidence."""
import _paths
import copy
import unittest

from shop_purchase import BuyOne806


def record(slot=7, item=806, **changes):
    return {'slot': slot, 'item': item, 'count': 1, 'option': 0,
            'option_level': 0, 'duration': 0, 'synergy': 0,
            'synergy_level': 0, **changes}


def baseline():
    return {'2': record(2, 3704, count=986),
            '35': record(35, 6162, duration=900)}


def intent(**changes):
    return BuyOne806(**{'request_id': 'buy-1', 'pocket': baseline(),
                        'gold': 1000, 'rx_seq': 10, **changes})


def purchased(slot=7, pocket=None, **changes):
    return {**copy.deepcopy(baseline() if pocket is None else pocket),
            str(slot): record(slot, **changes)}


class BuyOne806Tests(unittest.TestCase):
    def test_public_allowlist_and_no_send_success(self):
        self.assertEqual(intent().public(), {
            'kind': 'shop_buy_one', 'request_id': 'buy-1', 'item': 806,
            'quantity': 1, 'total_price': 100, 'gold_before': 1000,
            'expected_gold_after': 900, 'inventory_observed': False,
            'gold_observed': False, 'gold_received': False, 'slot': None,
            'status': 'pending'})

    def test_both_orders_and_every_original_empty_slot(self):
        for slot in set(range(80)) - {2, 35}:
            for inventory_first in (True, False):
                with self.subTest(slot=slot, inventory_first=inventory_first):
                    use = intent()
                    calls = [lambda seq: use.observe_inventory(purchased(slot), slot, seq),
                             lambda seq: use.observe_gold(900, seq)]
                    if not inventory_first:
                        calls.reverse()
                    self.assertIsNone(calls[0](11))
                    self.assertEqual(calls[1](12), 'confirmed')
                    self.assertEqual(use.public()['slot'], slot)

    def test_empty_pocket_and_one_remaining_slot(self):
        for before, slot in (({}, 0), ({str(i): record(i, 3704)
                                       for i in range(79)}, 79)):
            use = intent(pocket=before)
            use.observe_gold(900, 11)
            self.assertEqual(use.observe_inventory(purchased(slot, before), slot, 12),
                             'confirmed')

    def test_every_partial_window_finishes_unconfirmed(self):
        for events in ((), ('gold',), ('inventory',), ('same_gold',),
                       ('inventory', 'same_gold'), ('same_gold', 'inventory')):
            use = intent()
            for event in events:
                result = (use.observe_inventory(purchased(), 7, 11) if event == 'inventory'
                          else use.observe_gold(1000 if event == 'same_gold' else 900, 11))
                self.assertIsNone(result)
            self.assertEqual(use.public()['status'], 'pending')
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')

    def test_same_balance_is_received_but_never_rejection_or_confirmation(self):
        use = intent()
        for seq in (11, 12, 13):
            self.assertIsNone(use.observe_gold(1000, seq))
        self.assertTrue(use.public()['gold_received'])
        self.assertFalse(use.public()['gold_observed'])
        self.assertIsNone(use.observe_inventory(purchased(), 7, 14))
        self.assertIsNone(use.observe_gold(1000, 15))
        self.assertEqual(use.observe_gold(900, 16), 'confirmed')

    def test_partial_debit_followed_by_original_balance_conflicts(self):
        use = intent()
        self.assertIsNone(use.observe_gold(1000, 11))
        self.assertIsNone(use.observe_gold(900, 12))
        self.assertEqual(use.observe_gold(1000, 13), 'conflict')
        self.assertEqual(use.observe_inventory(purchased(), 7, 14), 'conflict')
        self.assertFalse(use.public()['inventory_observed'])

    def test_existing_806_same_value_is_not_a_new_item(self):
        before = purchased()
        use = intent(pocket=before)
        use.observe_gold(900, 11)
        for slot in (7, 2, 0):
            self.assertIsNone(use.observe_inventory(before, slot, 12))
        self.assertFalse(use.public()['inventory_observed'])
        self.assertEqual(use.observe_inventory(purchased(79, before), 79, 13), 'confirmed')

    def test_existing_806_cannot_stack_or_move_into_purchase(self):
        before = purchased()
        for after in (purchased(7, before, count=2),
                      purchased(79, {k: v for k, v in before.items() if k != '7'})):
            self.assertEqual(intent(pocket=before).observe_inventory(after, 7, 11),
                             'conflict')

    def test_stale_and_equal_barrier_events_do_not_supply_evidence(self):
        use = intent()
        for seq in (0, 9, 10):
            self.assertIsNone(use.observe_inventory(purchased(), 7, seq))
            self.assertIsNone(use.observe_inventory({}, 7, seq))
            for gold in (900, 1000, 500):
                self.assertIsNone(use.observe_gold(gold, seq))
        self.assertEqual(use.public(), intent().public())

    def test_stale_malformed_payloads_are_ignored_after_valid_sequence(self):
        use = intent()
        for seq in (0, 9, 10):
            self.assertIsNone(use.observe_inventory(None, None, seq))
            self.assertIsNone(use.observe_gold(None, seq))
        self.assertEqual(use.public(), intent().public())

    def test_duplicates_do_not_replace_missing_other_evidence(self):
        for evidence in ('inventory', 'gold'):
            use = intent()
            for seq in (11, 11, 12):
                result = (use.observe_inventory(purchased(), 7, seq) if evidence == 'inventory'
                          else use.observe_gold(900, seq))
                self.assertIsNone(result)
            self.assertEqual(use.public()['status'], 'pending')

    def test_85_must_name_the_new_slot(self):
        use = intent()
        use.observe_gold(900, 11)
        self.assertIsNone(use.observe_inventory(purchased(), 2, 12))
        self.assertFalse(use.public()['inventory_observed'])
        self.assertIsNone(use.public()['slot'])
        self.assertEqual(use.observe_inventory(purchased(), 7, 13), 'confirmed')

    def test_old_duration_changes_do_not_supply_or_block_evidence(self):
        use = intent()
        before = baseline()
        before['35']['duration'] = 1
        self.assertIsNone(use.observe_inventory(before, 35, 11))
        self.assertFalse(use.public()['inventory_observed'])
        self.assertIsNone(use.observe_inventory(purchased(pocket=before), 7, 12))
        self.assertEqual(use.observe_gold(900, 13), 'confirmed')

    def test_any_old_stable_asset_change_conflicts_even_with_new_item(self):
        for field in ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level'):
            for gold_first in (False, True):
                after = purchased()
                after['2'][field] += 1
                use = intent()
                if gold_first:
                    use.observe_gold(900, 11)
                self.assertEqual(use.observe_inventory(after, 7, 12), 'conflict')
        after = purchased()
        del after['35']
        self.assertEqual(intent().observe_inventory(after, 7, 11), 'conflict')

    def test_other_item_multiple_new_slots_or_nonordinary_806_conflict(self):
        invalid = [purchased(item=807), purchased(9, purchased()), purchased(count=2),
                   purchased(count=0)]
        invalid += [purchased(**{field: 1}) for field in
                    ('option', 'option_level', 'duration', 'synergy', 'synergy_level')]
        for after in invalid:
            with self.subTest(after=after):
                self.assertEqual(intent().observe_inventory(after, 7, 11), 'conflict')

    def test_partial_new_item_cannot_disappear_change_or_switch_slots(self):
        for after in (baseline(), purchased(8), purchased(count=2),
                      purchased(duration=1), purchased(8, purchased())):
            use = intent()
            use.observe_inventory(purchased(), 7, 11)
            self.assertEqual(use.observe_inventory(after, 7, 12), 'conflict')

    def test_unexpected_absolute_balance_conflicts(self):
        for gold in (0, 899, 901, 999, 1001, 4294967295):
            for inventory_first in (False, True):
                use = intent()
                if inventory_first:
                    use.observe_inventory(purchased(), 7, 11)
                self.assertEqual(use.observe_gold(gold, 12), 'conflict')
                self.assertTrue(use.public()['gold_received'])

    def test_gold_boundaries_are_unsigned_without_overflow(self):
        for gold in (100, 4294967295):
            use = intent(gold=gold)
            self.assertIsNone(use.observe_gold(gold - 100, 11))
            self.assertEqual(use.observe_inventory(purchased(), 7, 12), 'confirmed')

    def test_constructor_rejects_full_pocket_and_nonordinary_existing_806(self):
        with self.assertRaises(ValueError):
            intent(pocket={str(i): record(i, 3704) for i in range(80)})
        for field in ('count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            for value in (0, 2) if field == 'count' else (1,):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    intent(pocket=purchased(**{field: value}))

    def test_request_id_is_bounded_ascii_identifier(self):
        for request_id in ('', 'x' * 81, 'with space', 'line\n', 'x/y',
                           '字', 'é', '１２', None, True, 1, [], {}, ['buy-1']):
            with self.subTest(request_id=request_id), self.assertRaises(ValueError):
                intent(request_id=request_id)
        for request_id in ('x', 'A_z-09', 'x' * 80):
            self.assertEqual(intent(request_id=request_id).public()['request_id'], request_id)

    def test_invalid_pockets_rejected_atomically_in_constructor_and_observation(self):
        invalid = [None, [], {'7': None}, {'7': {}}, {7: record()},
                   {'07': record()}, {'+7': record()}, {' 7': record()},
                   {'7': record(), '07': record()}, {'8': record()},
                   {'7': {**record(), 'extra': 1}}]
        bounds = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
                  'option_level': 255, 'duration': 4294967295, 'synergy': 255,
                  'synergy_level': 255}
        for field, maximum in bounds.items():
            invalid.append({'7': {k: v for k, v in record().items() if k != field}})
            invalid.extend({'7': record(**{field: value})}
                           for value in (-1, maximum + 1, True, 1.0, '1', None))
        use = intent()
        initial = use.public()
        for pocket in invalid:
            with self.subTest(pocket=pocket):
                with self.assertRaises(ValueError):
                    intent(pocket=pocket)
                with self.assertRaises(ValueError):
                    use.observe_inventory(pocket, 7, 11)
                self.assertEqual(use.public(), initial)

    def test_all_record_wire_bounds_are_accepted(self):
        old = record(79, 65535, count=65535, option=255, option_level=255,
                     duration=4294967295, synergy=255, synergy_level=255)
        use = intent(pocket={'79': old, '0': record(0, 0, count=0)})
        self.assertIsNone(use.observe_inventory({'79': old, '0': record(0, 0, count=0)}, 0, 11))

    def test_invalid_gold_sequence_and_slot_types_rejected_atomically(self):
        for value in (-1, 4294967296, True, 100.0, '100', None):
            with self.assertRaises(ValueError):
                intent(gold=value)
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_gold(value, 11)
            self.assertEqual(use.public(), intent().public())
        for gold in (0, 99):
            with self.assertRaises(ValueError):
                intent(gold=gold)
        for seq in (-1, True, 10.0, '10', None):
            with self.assertRaises(ValueError):
                intent(rx_seq=seq)
            use = intent()
            for call in (lambda: use.observe_gold(900, seq),
                         lambda: use.observe_inventory(purchased(), 7, seq)):
                with self.assertRaises(ValueError):
                    call()
                self.assertEqual(use.public(), intent().public())
        for slot in (-1, 80, True, 7.0, '7', None):
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_inventory(purchased(), slot, 11)
            self.assertEqual(use.public(), intent().public())

    def test_finish_cannot_force_success_rejection_or_reopen(self):
        for status in ('confirmed', 'rejected', 'pending', None, [], True):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.public()['status'], 'pending')

    def test_all_terminal_states_latch_even_malformed_late_input(self):
        for status in ('confirmed', 'unconfirmed', 'conflict'):
            use = intent()
            if status == 'confirmed':
                use.observe_inventory(purchased(), 7, 11)
                use.observe_gold(900, 12)
            else:
                use.finish(status)
            before = use.public()
            for call in (lambda: use.observe_inventory(purchased(), 7, 13),
                         lambda: use.observe_inventory({}, 7, 14),
                         lambda: use.observe_inventory(None, None, None),
                         lambda: use.observe_gold(900, 15),
                         lambda: use.observe_gold(1000, 16),
                         lambda: use.observe_gold(None, None),
                         lambda: use.finish('confirmed'), lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), before)

    def test_partial_closed_before_new_epoch_cannot_be_filled_by_snapshots(self):
        for inventory_first in (True, False):
            use = intent()
            if inventory_first:
                use.observe_inventory(purchased(), 7, 11)
            else:
                use.observe_gold(900, 11)
            use.finish('unconfirmed')
            before = use.public()
            self.assertEqual(use.observe_inventory(purchased(), 7, 99), 'unconfirmed')
            self.assertEqual(use.observe_gold(900, 100), 'unconfirmed')
            self.assertEqual(use.public(), before)

    def test_inputs_and_public_outputs_are_deeply_isolated(self):
        request_id, pocket = 'buy-1', baseline()
        use = intent(request_id=request_id, pocket=pocket)
        original = copy.deepcopy(pocket)
        pocket['2']['count'] = 1
        after = purchased(pocket=original)
        saved = copy.deepcopy(after)
        use.observe_inventory(after, 7, 11)
        self.assertEqual(after, saved)
        after['7']['count'] = 2
        public = use.public()
        public['request_id'] = 'changed'
        public['status'] = 'confirmed'
        public['slot'] = 79
        self.assertEqual(use.public()['request_id'], 'buy-1')
        self.assertEqual(use.public()['slot'], 7)
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(use.observe_gold(900, 12), 'confirmed')


if __name__ == '__main__':
    unittest.main()
