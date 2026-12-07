"""Offline T509-derived synthetic vectors, not live transfer/save evidence."""
import _paths
import copy
import struct
import unittest

from storage import storage_event, storage_gold_request
from storage_gold import GOLD_CAP as CAP, StorageGoldTransfer
from storage_state import StorageState


def arguments(**changes):
    return dict(request_id='gold-1', direction='deposit', amount=20,
                gold=100, stored_gold=200, barrier=10) | changes


def update(value):
    return storage_event(b'\xf8\x0b\x01' + struct.pack('<I', value))


def refusal(mode):
    return storage_event(bytes((0xf8, 5, mode)))


class GoldCodecTests(unittest.TestCase):
    def test_exact_unsigned_requests_and_known_source_vectors(self):
        self.assertEqual(storage_gold_request(0, 1, 1).hex(), 'f7000a0101000000')
        self.assertEqual(storage_gold_request(63, 2, 256).hex(), 'f73f0a0200010000')
        for npc in (0, 63):
            for action in (1, 2):
                for amount in (1, 2**31, CAP):
                    self.assertEqual(storage_gold_request(npc, action, amount),
                                     bytes((0xf7, npc, 10, action)) + amount.to_bytes(4, 'little'))
        for index, limits in enumerate(((-1, 64), (0, 3), (0, CAP+1, 2**32))):
            for value in (*limits, True, False, 1.0, '1', None):
                args = [0, 1, 1]
                args[index] = value
                with self.subTest(args=args), self.assertRaises(ValueError):
                    storage_gold_request(*args)

    def test_success_unsigned_u32_exact_length_and_only_mode_one(self):
        for value in (0, 1, 2**31, CAP, 2**32-1):
            expected = dict(action=11, kind='gold_update', mode=1, stored_gold=value)
            self.assertEqual(update(value), expected)
            body = b'\xf8\x0b\x01' + struct.pack('<I', value)
            self.assertEqual(storage_event(bytearray(body)), expected)
            for end in range(len(body)):
                with self.assertRaises(ValueError):
                    storage_event(body[:end])
            for tail in (b'\0', b'\xff'*10):
                with self.assertRaises(ValueError):
                    storage_event(body+tail)
        for mode in set(range(256)) - {1}:
            with self.assertRaises(ValueError):
                storage_event(bytes((0xf8, 11, mode)) + bytes(4))
        self.assertEqual(update(CAP)['stored_gold'], 4200000000)
        for mode in (2, 3, 4, 9):
            self.assertEqual(refusal(mode), dict(kind='item_refusal', action=5,
                                                mode=mode, raw_result=mode))


class GoldStateTests(unittest.TestCase):
    def test_only_complete_current_catalog_accepts_absolute_balance(self):
        state = StorageState(1, 2, '5:3', 66)
        def observe(event, **changes):
            return state.observe(event, **(dict(epoch=1, generation=2) | changes))
        before = state.public()
        self.assertFalse(observe(update(10)))
        self.assertEqual(state.public(), before)
        catalog = dict(kind='list', unowned=0, pet_capacity=20, item_capacity=20,
                       pets={'0': {'resource': 123}},
                       items={'4': {'slot': 4, 'item': 3704, 'count': 2}}, stored_gold=30)
        observe(catalog)
        item = dict(slot=4, item=3704, count=2, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
        observe(dict(kind='item_detail', slot=4, item=item), detail_revision=state.revision)
        before = state.public()
        for changes in (dict(epoch=0), dict(generation=1), dict(epoch=True)):
            self.assertFalse(observe(update(CAP), **changes))
            self.assertEqual(state.public(), before)
        for value in (CAP, CAP, 0, 2**32-1):
            self.assertTrue(observe(update(value)))
            before['revision'] += 1
            before['catalog']['stored_gold'] = value
            self.assertEqual(state.public(), before)
        for reason in ('pet_update', 'closed', 'disconnected'):
            other = copy.deepcopy(state)
            other.invalidate(reason)
            invalid = other.public()
            self.assertFalse(other.observe(update(100), epoch=1, generation=2))
            self.assertEqual(other.public(), invalid)


class GoldTransferTests(unittest.TestCase):
    def test_two_directions_both_orders_boundaries_and_conserved_totals(self):
        cases = [(100, 200, 20), (CAP, 0, CAP), (0, CAP, CAP),
                 (CAP, CAP-1, 1), (CAP-1, CAP, 1), (1, 0, 1), (0, 1, 1)]
        for direction in ('deposit', 'withdraw'):
            for gold, stored, amount in cases:
                source, target = ((gold, stored) if direction == 'deposit' else (stored, gold))
                if amount > source or target+amount > CAP:
                    continue
                for reverse in (False, True):
                    with self.subTest(direction=direction, gold=gold, stored=stored, reverse=reverse):
                        model = StorageGoldTransfer(**arguments(direction=direction, gold=gold,
                                                               stored_gold=stored, amount=amount))
                        view = model.public()
                        self.assertTrue(view['transfer_possible'])
                        self.assertEqual(view['expected_gold_after'] + view['expected_stored_gold_after'],
                                         gold + stored)
                        observations = [(model.observe_gold, view['expected_gold_after']),
                                        (model.observe_reply, update(view['expected_stored_gold_after']))]
                        if reverse:
                            observations.reverse()
                        self.assertIsNone(observations[0][0](observations[0][1], 11))
                        self.assertEqual(observations[1][0](observations[1][1], 12), 'confirmed')
                        self.assertTrue(model.public()['gold_observed'])
                        self.assertTrue(model.public()['stored_gold_observed'])

    def test_impossible_requests_preserve_original_refusal_precedence(self):
        for direction in ('deposit', 'withdraw'):
            limit_code = 3 if direction == 'deposit' else 4
            for source, destination, amount, code in ((0, 0, 1, 9), (CAP, CAP, 1, limit_code),
                    (0, CAP, CAP, limit_code), (0, CAP-1, 1, 9), (1, CAP, 1, limit_code)):
                gold, stored = ((source, destination) if direction == 'deposit' else (destination, source))
                model = StorageGoldTransfer(**arguments(direction=direction, amount=amount,
                                                        gold=gold, stored_gold=stored))
                view = model.public()
                self.assertFalse(view['transfer_possible'])
                self.assertIsNone(view['expected_gold_after'])
                self.assertIsNone(view['expected_stored_gold_after'])
                self.assertEqual(model.observe_reply(refusal(code), 11), 'rejected')
                self.assertEqual(model.public()['raw_result'], code)
                if gold == stored == CAP:
                    self.assertEqual(view['gold_before'] + view['stored_gold_before'], 8400000000)

    def test_impossible_success_and_out_of_cap_observations_conflict(self):
        for direction in ('deposit', 'withdraw'):
            for domain in ('gold', 'stored'):
                model = StorageGoldTransfer(**arguments(direction=direction, gold=CAP, stored_gold=CAP))
                result = (model.observe_gold(CAP-20, 11) if domain == 'gold'
                          else model.observe_reply(update(CAP), 11))
                self.assertEqual(result, 'conflict')
        for method, value in (('observe_gold', CAP+1), ('observe_reply', update(CAP+1))):
            model = StorageGoldTransfer(**arguments())
            self.assertEqual(getattr(model, method)(value, 11), 'conflict')

    def test_same_domain_duplicates_old_sequences_and_no_change_never_confirm(self):
        for domain in ('gold', 'stored'):
            model = StorageGoldTransfer(**arguments())
            original = model.public()
            for seq in (0, 9, 10):
                self.assertIsNone(model.observe_reply(None, seq))
                self.assertIsNone(model.observe_gold(None, seq))
            self.assertEqual(model.public(), original)
            self.assertIsNone(model.observe_gold(100, 11))
            method, value = ((model.observe_gold, 80) if domain == 'gold'
                             else (model.observe_reply, update(220)))
            for seq in (13, 12, 13, 14):
                self.assertIsNone(method(value, seq))
            other, other_value = ((model.observe_reply, update(220)) if domain == 'gold'
                                  else (model.observe_gold, 80))
            self.assertIsNone(other(other_value, 14))
            self.assertEqual(model.public()['status'], 'pending')
            self.assertEqual(model.finish('unconfirmed'), 'unconfirmed')
            self.assertEqual(other(other_value, 15), 'unconfirmed')

    def test_wrong_balances_reversal_double_change_and_refusal_after_single_proof(self):
        for value in (0, 79, 81, 99, 101, CAP):
            model = StorageGoldTransfer(**arguments())
            self.assertEqual(model.observe_gold(value, 11), 'conflict')
        for value in (0, 200, 219, 221, CAP):
            model = StorageGoldTransfer(**arguments())
            self.assertEqual(model.observe_reply(update(value), 11), 'conflict')
        for domain in ('gold', 'stored'):
            for code in (2, 3, 4, 9, 5):
                model = StorageGoldTransfer(**arguments())
                if domain == 'gold':
                    model.observe_gold(80, 11)
                else:
                    model.observe_reply(update(220), 11)
                self.assertEqual(model.observe_reply(refusal(code), 12), 'conflict')
                self.assertEqual(model.public()['reason'], 'refusal_after_gold_change')
        for value in (100, 60):
            model = StorageGoldTransfer(**arguments())
            model.observe_gold(80, 11)
            self.assertEqual(model.observe_gold(value, 12), 'conflict')
        for value in (200, 240):
            model = StorageGoldTransfer(**arguments())
            model.observe_reply(update(220), 11)
            self.assertEqual(model.observe_reply(update(value), 12), 'conflict')

    def test_refusal_direction_conditions_and_unknown_modes(self):
        for args, wrong_codes in ((arguments(), (2, 3, 4, 9)),
                (arguments(gold=0, stored_gold=CAP), (4, 9)),
                (arguments(direction='withdraw', gold=CAP, stored_gold=0), (3, 9)),
                (arguments(gold=0, stored_gold=0), (3, 4))):
            for code in wrong_codes:
                model = StorageGoldTransfer(**args)
                self.assertEqual(model.observe_reply(refusal(code), 11), 'conflict')
                self.assertEqual(model.public()['raw_result'], code)
                self.assertIsNotNone(model.public()['reason'])
        for code in (0, 1, 5, 10, 11, 255):
            model = StorageGoldTransfer(**arguments())
            event = dict(kind='item_refusal', action=5, mode=code, raw_result=code)
            self.assertEqual(model.observe_reply(event, 11), 'unconfirmed')

    def test_constructor_strict_types_and_ranges(self):
        fields = {'request_id': (None, True, '', 'x'*81, 'two words', '汉字'),
                  'direction': (None, True, 1, 'Deposit', ''),
                  'amount': (True, False, 0, -1, CAP+1, 2**32, 1.0, '1'),
                  'gold': (True, False, -1, CAP+1, 1.0, '1', None),
                  'stored_gold': (True, False, -1, CAP+1, 1.0, '1', None),
                  'barrier': (True, False, -1, 1.0, '1', None)}
        for key, values in fields.items():
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    StorageGoldTransfer(**arguments(**{key: value}))

    def test_malformed_inputs_atomic_and_do_not_consume_sequence(self):
        malformed = [None, {}, dict(kind='closed', action=12)]
        for event in (update(220), refusal(9)):
            for key in event:
                missing = event.copy()
                missing.pop(key)
                malformed.append(missing)
                for value in (None, True, False, 1.5, []):
                    malformed.append(event | {key: value})
            malformed.append(event | {'extra': 1})
        malformed += [update(220) | {'mode': 2}, update(220) | {'stored_gold': 2**32},
                      refusal(9) | {'raw_result': 3}]
        for event in malformed:
            model = StorageGoldTransfer(**arguments())
            before = model.public()
            with self.subTest(event=event), self.assertRaises(ValueError):
                model.observe_reply(event, 11)
            self.assertEqual(model.public(), before)
            self.assertIsNone(model.observe_reply(update(220), 11))
        for value in (None, True, False, -1, 2**32, 1.5, '80'):
            model = StorageGoldTransfer(**arguments())
            before = model.public()
            with self.assertRaises(ValueError):
                model.observe_gold(value, 11)
            self.assertEqual(model.public(), before)
            self.assertIsNone(model.observe_gold(80, 11))
        for sequence in (None, True, False, -1, 1.5, '11'):
            model = StorageGoldTransfer(**arguments())
            before = model.public()
            for method, value in ((model.observe_reply, update(220)), (model.observe_gold, 80)):
                with self.assertRaises(ValueError):
                    method(value, sequence)
                self.assertEqual(model.public(), before)

    def test_terminals_latch_public_isolated_and_finish_cannot_forge(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            model = StorageGoldTransfer(**arguments(gold=0) if status == 'rejected' else arguments())
            if status == 'confirmed':
                model.observe_gold(80, 11)
                model.observe_reply(update(220), 12)
            elif status == 'rejected':
                model.observe_reply(refusal(9), 11)
            else:
                model.finish(status)
            before = model.public()
            self.assertEqual(model.observe_gold(None, None), status)
            self.assertEqual(model.observe_reply(None, None), status)
            self.assertEqual(model.finish('confirmed'), status)
            self.assertEqual(model.public(), before)
            before['gold_before'] = -1
            self.assertNotEqual(model.public(), before)
        model = StorageGoldTransfer(**arguments())
        for status in ('confirmed', 'rejected', 'pending', None, True):
            with self.assertRaises(ValueError):
                model.finish(status)


if __name__ == '__main__':
    unittest.main()
