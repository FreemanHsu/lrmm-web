"""Offline purchase evidence tests; no transport, accounts or persistence."""
import _paths
import copy
import struct
import unittest

from storage import storage_event
from storage_purchase import StoragePurchase


PRICES = (1000, 20000, 100000, 500000, 2500000)
CAPACITIES = (0, 20, 30, 40, 50)


def arguments(state=0, **changes):
    return {'request_id': 'purchase-1',
            'quote': {'current_state': state, 'price': PRICES[state]},
            'catalog': {'unowned': int(state == 0),
                        'pet_capacity': CAPACITIES[state],
                        'item_capacity': CAPACITIES[state]},
            'gold': PRICES[state] * 3, 'barrier': 10, **changes}


def reply(mode=1, capacity=0):
    body = bytes((0xf8, 3, mode))
    if mode == 1:
        body += bytes((capacity, capacity))
    return storage_event(body)


class StoragePurchaseTests(unittest.TestCase):
    def test_all_known_tiers_both_orders_require_two_independent_observations(self):
        for state in range(5):
            for reverse in (False, True):
                with self.subTest(state=state, reverse=reverse):
                    args = arguments(state)
                    # Exercise the real strict wire quote decoder as well.
                    decoded = storage_event(bytes((0xf8, 2, state)) +
                                            struct.pack('<I', PRICES[state]))
                    args['quote'] = {key: decoded[key] for key in ('current_state', 'price')}
                    model = StoragePurchase(**args)
                    observations = [(model.observe_reply, reply(capacity=CAPACITIES[state])),
                                    (model.observe_gold, args['gold'] - PRICES[state])]
                    if reverse:
                        observations.reverse()
                    self.assertIsNone(observations[0][0](observations[0][1], 11))
                    self.assertEqual(model.public()['status'], 'pending')
                    self.assertFalse(model.public()['capacity_refresh_required'])
                    self.assertEqual(observations[1][0](observations[1][1], 12), 'confirmed')
                    view = model.public()
                    self.assertTrue(view['capacity_refresh_required'])
                    self.assertTrue(view['reply_observed'])
                    self.assertTrue(view['gold_observed'])
                    self.assertEqual(view['catalog_before'], args['catalog'])
                    self.assertNotIn('catalog_after', view)

    def test_exact_balance_can_be_zero(self):
        model = StoragePurchase(**arguments(gold=1000))
        model.observe_reply(reply(), 11)
        self.assertEqual(model.observe_gold(0, 12), 'confirmed')

    def test_single_evidence_duplicates_and_unchanged_balance_do_not_confirm(self):
        for evidence in ('reply', 'gold'):
            model = StoragePurchase(**arguments())
            self.assertIsNone(model.observe_gold(3000, 11))
            self.assertTrue(model.public()['gold_received'])
            self.assertFalse(model.public()['gold_observed'])
            for seq in (12, 12, 13):
                if evidence == 'reply':
                    self.assertIsNone(model.observe_reply(reply(), seq))
                else:
                    self.assertIsNone(model.observe_gold(2000, seq))
            self.assertEqual(model.finish('unconfirmed'), 'unconfirmed')
            self.assertFalse(model.public()['capacity_refresh_required'])

    def test_explicit_refusal_before_any_change(self):
        for mode in (2, 3):
            for unchanged in (False, True):
                model = StoragePurchase(**arguments())
                if unchanged:
                    model.observe_gold(3000, 11)
                self.assertEqual(model.observe_reply(reply(mode), 12), 'rejected')
                self.assertEqual(model.public()['raw_result'], mode)
                self.assertFalse(model.public()['capacity_refresh_required'])

    def test_refusal_after_debit_or_success_is_conflict(self):
        for mode in (2, 3):
            for first in ('reply', 'gold'):
                model = StoragePurchase(**arguments())
                if first == 'reply':
                    model.observe_reply(reply(), 11)
                else:
                    model.observe_gold(2000, 11)
                self.assertEqual(model.observe_reply(reply(mode), 12), 'conflict')
                self.assertEqual(model.public()['raw_result'], mode)

    def test_wrong_or_new_capacities_never_confirm(self):
        for state in range(5):
            for field in ('pet_capacity', 'item_capacity'):
                model = StoragePurchase(**arguments(state))
                event = reply(capacity=CAPACITIES[state])
                event[field] = 20 if state == 0 else CAPACITIES[state] + 10
                self.assertEqual(model.observe_reply(event, 11), 'conflict')
                self.assertFalse(model.public()['reply_observed'])

    def test_wrong_balance_increase_partial_debit_double_debit_and_reversal(self):
        for value in (0, 1000, 1999, 2001, 2999, 3001, 4294967295):
            for success_first in (False, True):
                model = StoragePurchase(**arguments())
                if success_first:
                    model.observe_reply(reply(), 11)
                self.assertEqual(model.observe_gold(value, 12), 'conflict')
        for value in (1000, 3000):
            model = StoragePurchase(**arguments())
            model.observe_gold(2000, 11)
            self.assertEqual(model.observe_gold(value, 12), 'conflict')

    def test_unknown_modes_close_conservatively_and_preserve_raw_byte(self):
        for mode in (0, 4, 255):
            for partial in (None, 'reply', 'gold'):
                model = StoragePurchase(**arguments())
                if partial == 'reply':
                    model.observe_reply(reply(), 11)
                elif partial == 'gold':
                    model.observe_gold(2000, 11)
                event = {'action': 3, 'kind': 'purchase', 'mode': mode, 'raw_result': mode}
                expected = 'conflict' if partial else 'unconfirmed'
                self.assertEqual(model.observe_reply(event, 12), expected)
                self.assertEqual(model.public()['raw_result'], mode)

    def test_old_sequence_and_same_sequence_cannot_supply_second_proof(self):
        model = StoragePurchase(**arguments())
        before = model.public()
        for seq in (0, 9, 10):
            self.assertIsNone(model.observe_reply(None, seq))
            self.assertIsNone(model.observe_gold(None, seq))
        self.assertEqual(model.public(), before)
        model.observe_reply(reply(), 12)
        for seq in (10, 11, 12):
            self.assertIsNone(model.observe_gold(2000, seq))
        self.assertFalse(model.public()['gold_observed'])
        self.assertEqual(model.observe_gold(2000, 13), 'confirmed')

    def test_constructor_rejects_invalid_or_unknown_quote_capacity_associations(self):
        cases = []
        for field, values in {
            'request_id': (None, '', 'x' * 81, '汉字', 'two words', True),
            'gold': (True, -1, 999, 1.5, '3000', 2**32),
            'barrier': (True, -1, 1.5, '10'),
            'quote': (None, {}, {'price': 1000},
                      {'current_state': 5, 'price': 2500000},
                      {'current_state': 0, 'price': 1000, 'request_id': 'quote'}),
            'catalog': (None, {}, {'unowned': 1, 'pet_capacity': 0},
                        {'unowned': 1, 'pet_capacity': 0, 'item_capacity': 0, 'items': {}}),
        }.items():
            cases.extend(arguments(**{field: value}) for value in values)
        for field in ('current_state', 'price'):
            for value in (True, None, -1, 1.5, 2**32):
                args = arguments()
                args['quote'][field] = value
                cases.append(args)
        for state in range(5):
            args = arguments(state)
            args['quote']['price'] += 1
            cases.append(args)
            for field in ('unowned', 'pet_capacity', 'item_capacity'):
                for value in (True, None, -1, 1.5, 61,
                              1 - args['catalog']['unowned'] if field == 'unowned' else 60):
                    bad = arguments(state)
                    bad['catalog'][field] = value
                    cases.append(bad)
        for args in cases:
            with self.subTest(args=args), self.assertRaises(ValueError):
                StoragePurchase(**args)

    def test_invalid_observations_are_atomic_and_do_not_consume_sequence(self):
        malformed = [None, {}, {'kind': 'closed', 'action': 12}]
        for field, values in {
            'kind': ('quote', None), 'action': (True, 2, '3'),
            'mode': (True, -1, 256, '1', 2),
            'raw_result': (True, -1, 256, 2),
            'pet_capacity': (True, -1, 61, None),
            'item_capacity': (True, -1, 61, None),
        }.items():
            for value in values:
                event = reply()
                event[field] = value
                malformed.append(event)
        for field in reply():
            event = reply()
            del event[field]
            malformed.append(event)
        malformed.append({**reply(), 'extra': 1})
        for event in malformed:
            model = StoragePurchase(**arguments())
            before = model.public()
            with self.subTest(event=event), self.assertRaises(ValueError):
                model.observe_reply(event, 11)
            self.assertEqual(model.public(), before)
            self.assertIsNone(model.observe_reply(reply(), 11))
        for value in (True, -1, 2**32, 2.5, '2000', None):
            model = StoragePurchase(**arguments())
            before = model.public()
            with self.assertRaises(ValueError):
                model.observe_gold(value, 11)
            self.assertEqual(model.public(), before)
            self.assertIsNone(model.observe_gold(2000, 11))
        for seq in (True, -1, 1.5, None, '11'):
            model = StoragePurchase(**arguments())
            before = model.public()
            with self.assertRaises(ValueError):
                model.observe_reply(reply(), seq)
            with self.assertRaises(ValueError):
                model.observe_gold(2000, seq)
            self.assertEqual(model.public(), before)

    def test_all_terminal_states_latch_against_late_or_malformed_events(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            model = StoragePurchase(**arguments())
            if status == 'confirmed':
                model.observe_reply(reply(), 11)
                model.observe_gold(2000, 12)
            elif status == 'rejected':
                model.observe_reply(reply(2), 11)
            else:
                model.finish(status)
            before = model.public()
            self.assertEqual(model.observe_reply(None, None), status)
            self.assertEqual(model.observe_gold(None, None), status)
            self.assertEqual(model.finish('confirmed'), status)
            self.assertEqual(model.public(), before)

    def test_finish_cannot_forge_success_or_refusal(self):
        model = StoragePurchase(**arguments())
        for status in ('confirmed', 'rejected', 'pending', None, True):
            with self.assertRaises(ValueError):
                model.finish(status)
        self.assertEqual(model.public()['status'], 'pending')

    def test_constructor_observation_and_public_copies_are_isolated(self):
        args = arguments(1)
        original = copy.deepcopy(args)
        model = StoragePurchase(**args)
        args['quote']['price'] = 1
        args['catalog']['item_capacity'] = 60
        view = model.public()
        view['quote']['price'] = 2
        view['catalog_before']['pet_capacity'] = 60
        event = reply(capacity=20)
        self.assertIsNone(model.observe_reply(event, 11))
        event['pet_capacity'] = 60
        self.assertEqual(model.observe_gold(40000, 12), 'confirmed')
        self.assertEqual(model.public()['quote'], original['quote'])
        self.assertEqual(model.public()['catalog_before'], original['catalog'])


if __name__ == '__main__':
    unittest.main()
