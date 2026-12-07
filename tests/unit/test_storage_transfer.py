"""Synthetic storage evidence windows only; no live server or persistence claim."""
import _paths
import copy
import unittest

from storage_transfer import StorageTransfer


def record(slot, item=3704, count=7, **changes):
    return {'slot': slot, 'item': item, 'count': count, 'option': 0,
            'option_level': 0, 'duration': 0, 'synergy': 0,
            'synergy_level': 0, **changes}


def arguments(direction='deposit', quantity=2, **changes):
    source, other = record(3), record(9, item=806, count=1)
    origin, destination = {'3': source}, {'9': other}
    return {'request_id': 'store-1', 'direction': direction, 'source_slot': 3,
            'quantity': quantity, 'pocket': origin if direction == 'deposit' else destination,
            'stored': destination if direction == 'deposit' else origin,
            'capacity': 20, 'barrier': 10, **changes}


def scenario(direction='deposit', quantity=2, target=17, **changes):
    args = arguments(direction, quantity, **changes)
    use = StorageTransfer(**args)
    source_domain, destination_domain = (('pocket', 'store') if direction == 'deposit'
                                         else ('store', 'pocket'))
    before = {'pocket': args['pocket'], 'store': args['stored']}
    source = copy.deepcopy(before[source_domain])
    expected = source[str(args['source_slot'])].copy()
    expected.update(slot=target, count=quantity)
    source[str(args['source_slot'])]['count'] -= quantity
    if source[str(args['source_slot'])]['count'] == 0:
        del source[str(args['source_slot'])]
    destination = {**copy.deepcopy(before[destination_domain]), str(target): expected}
    events = [(source_domain, source, args['source_slot'], int(str(args['source_slot']) in source)),
              (destination_domain, destination, target, 1)]
    return use, events, before


class StorageTransferTests(unittest.TestCase):
    def test_public_contract_and_immutable_source(self):
        use, events, _ = scenario()
        expected = {'kind': 'storage_item', 'request_id': 'store-1', 'direction': 'deposit',
                    'source_slot': 3, 'quantity': 2, 'item': 3704,
                    'expected_source': record(3), 'status': 'pending',
                    'source_observed': False, 'destination_observed': False, 'target_slot': None}
        self.assertEqual(use.public(), expected)
        use.observe(*events[0], 11)
        self.assertEqual(use.public()['expected_source'], expected['expected_source'])
        self.assertIsNone(use.public()['target_slot'])

    def test_both_directions_orders_partial_and_whole_all_legal_empty_targets(self):
        for direction in ('deposit', 'withdraw'):
            for quantity in (2, 7):
                for target in set(range(20 if direction == 'deposit' else 80)) - {9}:
                    for reverse in (False, True):
                        with self.subTest(direction=direction, quantity=quantity,
                                          target=target, reverse=reverse):
                            use, events, _ = scenario(direction, quantity, target)
                            if reverse:
                                events.reverse()
                            self.assertIsNone(use.observe(*events[0], 11))
                            self.assertEqual(use.public()['status'], 'pending')
                            self.assertEqual(use.observe(*events[1], 12), 'confirmed')
                            result = use.public()
                            self.assertEqual(result['target_slot'], target)
                            self.assertTrue(result['source_observed'])
                            self.assertTrue(result['destination_observed'])
                            self.assertEqual(result['expected_source'], record(3))

    def test_nonzero_untimed_attributes_are_preserved_exactly(self):
        for direction in ('deposit', 'withdraw'):
            origin = {'3': record(3, option=255, option_level=8, synergy=9, synergy_level=255)}
            use, events, _ = scenario(direction, **{'pocket' if direction == 'deposit' else 'stored': origin})
            use.observe(*events[1], 11)
            self.assertEqual(use.observe(*events[0], 12), 'confirmed')

    def test_before_refresh_and_single_domain_duplicates_never_confirm(self):
        for direction in ('deposit', 'withdraw'):
            for observed_index in (0, 1):
                use, events, before = scenario(direction)
                for domain in ('pocket', 'store'):
                    slot = int(next(iter(before[domain])))
                    self.assertIsNone(use.observe(domain, before[domain], slot, 1, 11))
                self.assertFalse(use.public()['source_observed'])
                self.assertFalse(use.public()['destination_observed'])
                for sequence in (12, 12, 13):
                    self.assertIsNone(use.observe(*events[observed_index], sequence))
                self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
                self.assertEqual(use.observe(*events[1 - observed_index], 99), 'unconfirmed')

    def test_after_evidence_cannot_regress_switch_slot_or_change_again(self):
        for direction in ('deposit', 'withdraw'):
            for index in (0, 1):
                for change in ('before', 'count', 'slot'):
                    use, events, before = scenario(direction)
                    event = list(copy.deepcopy(events[index]))
                    use.observe(*event, 11)
                    if change == 'before':
                        event[1] = before[event[0]]
                        event[2] = int(next(iter(event[1])))
                    elif change == 'count':
                        event[1][str(event[2])]['count'] += 1
                    else:
                        entry = event[1].pop(str(event[2]))
                        entry['slot'] = 18
                        event[1]['18'] = entry
                        event[2] = 18
                    self.assertEqual(use.observe(*event, 12), 'conflict')

    def test_wrong_quantity_item_and_every_attribute_conflict(self):
        for direction in ('deposit', 'withdraw'):
            for index in (0, 1):
                for field in ('item', 'count', 'option', 'option_level', 'duration',
                              'synergy', 'synergy_level'):
                    use, events, _ = scenario(direction)
                    event = list(copy.deepcopy(events[index]))
                    event[1][str(event[2])][field] += 1
                    with self.subTest(direction=direction, domain=event[0], field=field):
                        self.assertEqual(use.observe(*event, 11), 'conflict')

    def test_unrelated_asset_mutation_addition_removal_conflict_in_both_domains(self):
        for direction in ('deposit', 'withdraw'):
            for index in (0, 1):
                for change in ('count', 'duration', 'remove', 'add'):
                    args = arguments(direction)
                    args['pocket']['11'] = record(11, item=900)
                    args['stored']['11'] = record(11, item=901)
                    use, events, _ = scenario(**args)
                    event = list(copy.deepcopy(events[index]))
                    if change in ('count', 'duration'):
                        event[1]['11'][change] += 1
                    elif change == 'remove':
                        del event[1]['11']
                    else:
                        event[1]['12'] = record(12, item=902)
                    self.assertEqual(use.observe(*event, 11), 'conflict')

    def test_changed_slot_must_match_delta_and_mode_must_match_presence(self):
        for direction in ('deposit', 'withdraw'):
            for quantity in (2, 7):
                for index in (0, 1):
                    for change in ('slot', 'mode'):
                        use, events, _ = scenario(direction, quantity)
                        event = list(events[index])
                        if change == 'slot':
                            event[2] = 19
                        else:
                            event[3] = 1 - event[3]
                        self.assertEqual(use.observe(*event, 11), 'conflict')

    def test_special_store_clear_is_conflict_even_when_expected_whole_source(self):
        for direction in ('deposit', 'withdraw'):
            use, events, before = scenario(direction, 7)
            event = list(events[1 if direction == 'deposit' else 0])
            event[3] = 7
            self.assertEqual(use.observe(*event, 11), 'conflict')
            use = StorageTransfer(**arguments(direction))
            self.assertEqual(use.observe('store', before['store'], 3, 7, 11), 'conflict')

    def test_same_id_anywhere_in_destination_refuses_to_open(self):
        for direction in ('deposit', 'withdraw'):
            for attrs in ({}, {'option': 1}, {'duration': 1}):
                args = arguments(direction)
                domain = 'stored' if direction == 'deposit' else 'pocket'
                args[domain]['59'] = record(59, **attrs)
                with self.assertRaises(ValueError):
                    StorageTransfer(**args)

    def test_timed_source_and_unavailable_quantity_refuse_to_open(self):
        for direction in ('deposit', 'withdraw'):
            args = arguments(direction)
            domain = 'pocket' if direction == 'deposit' else 'stored'
            args[domain]['3']['duration'] = 1
            with self.assertRaises(ValueError):
                StorageTransfer(**args)
            for quantity in (0, 8, 65536, True, 1.0, '1', None):
                with self.assertRaises(ValueError):
                    StorageTransfer(**arguments(direction, quantity))
            args[domain] = {}
            with self.assertRaises(ValueError):
                StorageTransfer(**args)

    def test_capacity_physical_slots_and_exactly_one_empty_target(self):
        # Existing storage records above capacity are legitimate physical data.
        stored = {'59': record(59, item=806)}
        use, events, _ = scenario(capacity=1, stored=stored, target=0)
        use.observe(*events[0], 11)
        self.assertEqual(use.observe(*events[1], 12), 'confirmed')
        use, events, _ = scenario(capacity=1, stored=stored, target=1)
        self.assertEqual(use.observe(*events[1], 11), 'conflict')
        for direction, limit, domain in (('deposit', 20, 'stored'), ('withdraw', 80, 'pocket')):
            full = {str(slot): record(slot, item=806) for slot in range(limit)}
            with self.assertRaises(ValueError):
                StorageTransfer(**arguments(direction, **{domain: full}))
            del full[str(limit - 1)]
            use, events, _ = scenario(direction, target=limit - 1, **{domain: full})
            use.observe(*events[0], 11)
            self.assertEqual(use.observe(*events[1], 12), 'confirmed')
        for capacity in (0, 61, True, 20.0, None):
            with self.assertRaises(ValueError):
                StorageTransfer(**arguments(capacity=capacity))
        with self.assertRaises(ValueError):
            StorageTransfer(**arguments('withdraw', capacity=3))
        for direction, slot in (('deposit', 80), ('withdraw', 60)):
            with self.assertRaises(ValueError):
                StorageTransfer(**arguments(direction, source_slot=slot))

    def test_source_physical_endpoints_and_full_wire_quantity(self):
        for direction, source_slot, target_slot in (('deposit', 79, 59), ('withdraw', 59, 79)):
            domain = 'pocket' if direction == 'deposit' else 'stored'
            origin = {str(source_slot): record(source_slot, count=65535)}
            use, events, _ = scenario(direction, 65535, target_slot, capacity=60,
                                      source_slot=source_slot, **{domain: origin})
            use.observe(*events[0], 11)
            self.assertEqual(use.observe(*events[1], 12), 'confirmed')
            self.assertEqual(use.public()['expected_source']['count'], 65535)

    def test_refusal_codes_preserved_and_partial_refusal_always_conflicts(self):
        for direction in ('deposit', 'withdraw'):
            for code in (2, 3, 4, 5, 10, 11, 0, 6, 255):
                for partial in (None, 0, 1):
                    use, events, _ = scenario(direction)
                    if partial is not None:
                        use.observe(*events[partial], 11)
                    expected = ('conflict' if partial is not None else
                                'rejected' if code in (2, 3, 4, 5, 10, 11) else 'unconfirmed')
                    self.assertEqual(use.observe_refusal(code, 12), expected)
                    self.assertEqual(use.public()['raw_result'], code)

    def test_stale_sequences_ignore_even_malformed_payloads_and_refusals(self):
        use, events, _ = scenario()
        initial = use.public()
        for sequence in (0, 9, 10):
            for event in events:
                self.assertIsNone(use.observe(*event, sequence))
            self.assertIsNone(use.observe(None, None, None, None, sequence))
            self.assertIsNone(use.observe_refusal(None, sequence))
        self.assertEqual(use.public(), initial)

    def test_invalid_records_raise_without_accumulating_evidence(self):
        bad = [None, [], {'3': {}}, {3: record(3)}, {'03': record(3)},
               {'4': record(3)}, {'3': {**record(3), 'extra': 1}},
               {'3': {k: v for k, v in record(3).items() if k != 'duration'}}]
        for field, maximum in (('slot', 79), ('item', 65535), ('count', 65535),
                               ('duration', 4294967295), ('option', 255),
                               ('option_level', 255), ('synergy', 255), ('synergy_level', 255)):
            for value in (-1, maximum + 1, True, 1.0, None):
                bad.append({'3': record(3, **{field: value})} if field != 'slot'
                           else {'3': record(value)})
        bad.extend([{'3': record(3, item=0)}, {'3': record(3, count=0)}])
        use, _, _ = scenario()
        initial = use.public()
        for records in bad:
            with self.subTest(records=records):
                with self.assertRaises(ValueError):
                    StorageTransfer(**arguments(pocket=records))
                with self.assertRaises(ValueError):
                    use.observe('pocket', records, 3, 1, 11)
                self.assertEqual(use.public(), initial)
        for domain, records in (('store', {'60': record(60)}), ('pocket', {'80': record(80)})):
            with self.assertRaises(ValueError):
                use.observe(domain, records, 0, 1, 11)

    def test_invalid_identity_metadata_refusal_and_finish_are_atomic(self):
        for field, values in (('request_id', ('', 'a b', '中', 'a' * 81, None)),
                              ('direction', ('store', None, True)),
                              ('source_slot', (-1, True, 3.0, '3')),
                              ('barrier', (-1, True, 10.0, None))):
            for value in values:
                with self.assertRaises(ValueError):
                    StorageTransfer(**arguments(**{field: value}))
        use, events, _ = scenario()
        initial = use.public()
        for event in (('other', {}, 0, 0), ('store', {}, 60, 0),
                      ('pocket', {}, 80, 0), ('store', {}, True, 0),
                      ('store', {}, 0, True), ('store', {}, 0, 8),
                      ('store', {}, 0, 9), ('pocket', {}, 0, 7)):
            with self.assertRaises(ValueError):
                use.observe(*event, 11)
        for value in (-1, True, 1.0, None):
            with self.assertRaises(ValueError):
                use.observe(*events[0], value)
            with self.assertRaises(ValueError):
                use.observe_refusal(2, value)
        for value in (-1, 256, True, 2.0, None):
            with self.assertRaises(ValueError):
                use.observe_refusal(value, 11)
        for status in ('confirmed', 'rejected', 'pending', None):
            with self.assertRaises(ValueError):
                use.finish(status)
        self.assertEqual(use.public(), initial)

    def test_every_terminal_state_latches_against_late_and_malformed_events(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            use, events, _ = scenario()
            if status == 'confirmed':
                use.observe(*events[0], 11)
                use.observe(*events[1], 12)
            elif status == 'rejected':
                use.observe_refusal(5, 11)
            else:
                use.finish(status)
            terminal = use.public()
            for call in (lambda: use.observe(*events[0], 13),
                         lambda: use.observe(None, None, None, None, None),
                         lambda: use.observe_refusal(None, None),
                         lambda: use.finish('confirmed')):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), terminal)

    def test_input_observation_and_public_aliases_cannot_change_evidence(self):
        args = arguments()
        original = copy.deepcopy(args)
        use = StorageTransfer(**args)
        args['pocket']['3']['count'] = 1
        args['stored']['9']['item'] = 3704
        _, events, _ = scenario(**original)
        for event in events:
            saved = copy.deepcopy(event)
            use.observe(*event, 11)
            self.assertEqual(event, saved)
            event[1].clear()
        public = use.public()
        public['expected_source']['count'] = 99
        public['status'] = 'conflict'
        public['target_slot'] = 0
        self.assertEqual(use.public()['expected_source'], record(3))
        self.assertEqual(use.public()['status'], 'confirmed')
        self.assertEqual(use.public()['target_slot'], 17)


if __name__ == '__main__':
    unittest.main()
