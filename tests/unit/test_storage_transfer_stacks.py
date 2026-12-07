"""Ordinary stack evidence only; no server qualification or persistence claim."""
import _paths
import copy
import unittest

from storage_transfer import StorageTransfer


def record(slot, item=8115, count=7, **changes):
    return {'slot': slot, 'item': item, 'count': count, 'option': 0,
            'option_level': 0, 'duration': 0, 'synergy': 0,
            'synergy_level': 0, **changes}


def arguments(direction='deposit', quantity=2, destination=None, **changes):
    source = {'3': record(3), '11': record(11, item=806, count=1)}
    if destination is None:
        destination = {'4': record(4, count=990), '9': record(9, item=900, count=1)}
    return {'request_id': 'stack-1', 'direction': direction, 'source_slot': 3,
            'quantity': quantity, 'pocket': source if direction == 'deposit' else destination,
            'stored': destination if direction == 'deposit' else source,
            'capacity': 20, 'barrier': 10, 'stack_limit': 999, **changes}


def scenario(direction='deposit', quantity=2, target=4, **changes):
    args = arguments(direction, quantity, **changes)
    use = StorageTransfer(**args)
    source_domain, destination_domain = (('pocket', 'store') if direction == 'deposit'
                                         else ('store', 'pocket'))
    before = {'pocket': args['pocket'], 'store': args['stored']}
    source = copy.deepcopy(before[source_domain])
    entry = source[str(args['source_slot'])].copy()
    source[str(args['source_slot'])]['count'] -= quantity
    if source[str(args['source_slot'])]['count'] == 0:
        del source[str(args['source_slot'])]
    destination = copy.deepcopy(before[destination_domain])
    old_count = destination.get(str(target), {}).get('count', 0)
    destination[str(target)] = {**entry, 'slot': target, 'count': old_count + quantity}
    return use, [(source_domain, source, args['source_slot'], int(str(args['source_slot']) in source)),
                 (destination_domain, destination, target, 1)], before


class StorageTransferStackTests(unittest.TestCase):
    def test_partial_and_whole_merge_or_new_slot_both_directions_orders(self):
        for direction in ('deposit', 'withdraw'):
            for quantity in (2, 7):
                for merge in (False, True):
                    for reverse in (False, True):
                        with self.subTest(direction=direction, quantity=quantity,
                                          merge=merge, reverse=reverse):
                            destination = {'9': record(9, item=900, count=1)}
                            if merge:
                                destination['4'] = record(4, count=990)
                            use, events, before = scenario(direction, quantity,
                                                          4 if merge else 0,
                                                          destination=destination)
                            expected_source = use.public()['expected_source']
                            self.assertIsNone(use.public()['target_slot'])
                            if reverse:
                                events.reverse()
                            self.assertIsNone(use.observe(*events[0], 11))
                            self.assertEqual(use.observe(*events[1], 12), 'confirmed')
                            self.assertEqual(use.public()['expected_source'], expected_source)
                            self.assertEqual(use.public()['target_slot'], 4 if merge else 0)
                            old_total = sum(r['count'] for domain in before.values()
                                            for r in domain.values() if r['item'] == 8115)
                            new_total = sum(r['count'] for _, domain, _, _ in events
                                            for r in domain.values() if r['item'] == 8115)
                            self.assertEqual(old_total, new_total)

    def test_first_fitting_stack_wins_over_empty_or_later_fitting_stack(self):
        # Insertion order is deliberately different from slot order.
        destination = {'8': record(8, count=10), '5': record(5, count=997),
                       '1': record(1, count=998)}
        for direction in ('deposit', 'withdraw'):
            for target, status in ((5, 'confirmed'), (8, 'conflict'),
                                   (0, 'conflict'), (1, 'conflict')):
                use, events, _ = scenario(direction, target=target, destination=destination)
                use.observe(*events[0], 11)
                self.assertEqual(use.observe(*events[1], 12), status)

    def test_insufficient_stacks_are_unchanged_and_first_empty_gets_whole_quantity(self):
        destination = {'0': record(0, item=900), '1': record(1, count=998),
                       '3': record(3, count=999)}
        for direction in ('deposit', 'withdraw'):
            for target, status in ((2, 'confirmed'), (4, 'conflict')):
                use, events, _ = scenario(direction, target=target, destination=destination)
                use.observe(*events[0], 11)
                self.assertEqual(use.observe(*events[1], 12), status)
            use, events, _ = scenario(direction, target=2, destination=destination)
            events[1][1]['1']['count'] = 999
            events[1][1]['2']['count'] = 1
            self.assertEqual(use.observe(*events[1], 11), 'conflict')

    def test_full_storage_can_merge_but_full_pocket_always_refuses(self):
        for direction, size in (('deposit', 20), ('withdraw', 80)):
            destination = {str(slot): record(slot, item=900) for slot in range(size)}
            destination['4'] = record(4, count=997)
            if direction == 'withdraw':
                with self.assertRaises(ValueError):
                    StorageTransfer(**arguments(direction, destination=destination))
            else:
                use, events, _ = scenario(direction, destination=destination)
                use.observe(*events[0], 11)
                self.assertEqual(use.observe(*events[1], 12), 'confirmed')
            destination['4']['count'] = 998
            with self.assertRaises(ValueError):
                StorageTransfer(**arguments(direction, destination=destination))

    def test_capacity_excludes_outside_stack_but_preserves_its_fields(self):
        destination = {'59': record(59, count=20)}
        for target, status in ((0, 'confirmed'), (1, 'conflict'), (59, 'conflict')):
            use, events, _ = scenario(target=target, capacity=1, destination=destination)
            use.observe(*events[0], 11)
            self.assertEqual(use.observe(*events[1], 12), status)

    def test_all_nonordinary_source_and_same_id_destination_records_are_refused(self):
        for direction in ('deposit', 'withdraw'):
            for field in ('option', 'option_level', 'duration', 'synergy', 'synergy_level', 'count'):
                for domain in ('pocket', 'stored'):
                    args = arguments(direction)
                    source_domain = 'pocket' if direction == 'deposit' else 'stored'
                    slot = '3' if domain == source_domain else '4'
                    args[domain][slot][field] = 1000 if field == 'count' else 1
                    with self.subTest(direction=direction, domain=domain, field=field):
                        with self.assertRaises(ValueError):
                            StorageTransfer(**args)
            # Even a later/out-of-capacity same-ID record cannot silently be
            # treated as an ordinary candidate or assumed safe to ignore.
            for slot in (8, 59):
                args = arguments(direction)
                domain = 'stored' if direction == 'deposit' else 'pocket'
                args[domain][str(slot)] = record(slot, option=1)
                with self.assertRaises(ValueError):
                    StorageTransfer(**args)

    def test_unrelated_nonordinary_assets_are_allowed_but_must_stay_exact(self):
        destination = {'4': record(4, count=990),
                       '9': record(9, item=900, option=7, duration=123, synergy=8)}
        use, events, _ = scenario(destination=destination)
        use.observe(*events[1], 11)
        self.assertEqual(use.observe(*events[0], 12), 'confirmed')

    def test_stack_limit_strict_keyword_only_and_wire_bounds(self):
        for value in (0, -1, 65536, True, False, 999.0, '999'):
            with self.assertRaises(ValueError):
                StorageTransfer(**arguments(stack_limit=value))
        args = arguments()
        with self.assertRaises(TypeError):
            StorageTransfer(*(args[key] for key in ('request_id', 'direction', 'source_slot',
                             'quantity', 'pocket', 'stored', 'capacity', 'barrier', 'stack_limit')))
        for limit in (1, 65535):
            use, events, _ = scenario(quantity=limit, target=0, stack_limit=limit,
                                      pocket={'3': record(3, count=limit)}, destination={})
            use.observe(*events[0], 11)
            self.assertEqual(use.observe(*events[1], 12), 'confirmed')
        with self.assertRaises(ValueError):
            StorageTransfer(**arguments(quantity=8))

    def test_default_and_explicit_none_retain_legacy_behavior_and_public_shape(self):
        args = arguments()
        del args['stack_limit']
        for changes in ({}, {'stack_limit': None}):
            with self.assertRaises(ValueError):
                StorageTransfer(**{**args, **changes})
        use, _, _ = scenario()
        legacy = StorageTransfer(**{**args, 'stored': {}})
        self.assertEqual(use.public(), legacy.public())

    def test_before_refresh_duplicate_single_domain_and_regression(self):
        for direction in ('deposit', 'withdraw'):
            for index in (0, 1):
                use, events, before = scenario(direction)
                for domain, records in before.items():
                    slot = int(next(iter(records)))
                    self.assertIsNone(use.observe(domain, records, slot, 1, 11))
                for sequence in (12, 12, 13):
                    self.assertIsNone(use.observe(*events[index], sequence))
                self.assertEqual(use.public()['status'], 'pending')
                domain, _, slot, _ = events[index]
                self.assertEqual(use.observe(domain, before[domain], slot, 1, 14), 'conflict')

    def test_wrong_quantity_attributes_or_other_asset_change_cannot_confirm(self):
        for direction in ('deposit', 'withdraw'):
            for index in (0, 1):
                for field in ('item', 'count', 'option', 'option_level', 'duration',
                              'synergy', 'synergy_level'):
                    use, events, _ = scenario(direction)
                    event = events[index]
                    event[1][str(event[2])][field] += 1
                    self.assertEqual(use.observe(*event, 11), 'conflict')
                for change in ('count', 'duration', 'remove', 'add'):
                    use, events, _ = scenario(direction)
                    event = events[index]
                    other = '11' if index == 0 else '9'
                    if change == 'remove':
                        del event[1][other]
                    elif change == 'add':
                        event[1]['12'] = record(12, item=901)
                    else:
                        event[1][other][change] += 1
                    self.assertEqual(use.observe(*event, 11), 'conflict')

    def test_merge_metadata_special_clear_and_detail_cannot_supply_evidence(self):
        for direction in ('deposit', 'withdraw'):
            for index in (0, 1):
                for change in ('slot', 'mode'):
                    use, events, _ = scenario(direction)
                    event = list(events[index])
                    event[2 if change == 'slot' else 3] = 19 if change == 'slot' else 0
                    self.assertEqual(use.observe(*event, 11), 'conflict')
            use, events, _ = scenario(direction)
            event = list(events[1 if direction == 'deposit' else 0])
            initial = use.public()
            event[3] = 8  # F8 detail is not an applied normal increment.
            with self.assertRaises(ValueError):
                use.observe(*event, 11)
            self.assertEqual(use.public(), initial)
            with self.assertRaises(ValueError):
                use.observe('snapshot', event[1], event[2], 1, 11)
            self.assertEqual(use.public(), initial)
            event[3] = 7
            self.assertEqual(use.observe(*event, 12), 'conflict')

    def test_second_destination_change_or_switch_after_partial_conflicts(self):
        for change in ('quantity', 'switch'):
            use, events, before = scenario()
            self.assertIsNone(use.observe(*events[1], 11))
            event = list(copy.deepcopy(events[1]))
            if change == 'quantity':
                event[1]['4']['count'] += 1
            else:
                event[1] = copy.deepcopy(before['store'])
                event[1]['0'] = record(0, count=2)
                event[2] = 0
            self.assertEqual(use.observe(*event, 12), 'conflict')

    def test_refusal_preserves_raw_code_and_partial_always_conflicts(self):
        for code in (2, 3, 4, 5, 10, 11, 0, 6, 255):
            for index in (None, 0, 1):
                use, events, _ = scenario()
                if index is not None:
                    use.observe(*events[index], 11)
                expected = ('conflict' if index is not None else
                            'rejected' if code in (2, 3, 4, 5, 10, 11) else 'unconfirmed')
                self.assertEqual(use.observe_refusal(code, 12), expected)
                self.assertEqual(use.public()['raw_result'], code)

    def test_barrier_stale_malformed_events_and_refusals_are_ignored(self):
        use, events, _ = scenario()
        initial = use.public()
        for sequence in (0, 9, 10):
            for event in events:
                self.assertIsNone(use.observe(*event, sequence))
            self.assertIsNone(use.observe(None, None, None, None, sequence))
            self.assertIsNone(use.observe_refusal(None, sequence))
        self.assertEqual(use.public(), initial)

    def test_terminal_latch_recovery_snapshots_and_late_events_cannot_ack(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            for partial in (None, 0, 1):
                if partial is not None and status == 'rejected':
                    continue
                use, events, _ = scenario()
                if partial is not None:
                    use.observe(*events[partial], 11)
                if status == 'confirmed':
                    for event in events:
                        use.observe(*event, 12)
                elif status == 'rejected':
                    use.observe_refusal(5, 12)
                else:
                    use.finish(status)
                terminal = use.public()
                for event in events:
                    self.assertEqual(use.observe(*event, 99), status)
                # Recovery is owned by the session, which closes first. Full
                # maps or details must never be routed as fresh increment ACKs.
                self.assertEqual(use.observe('snapshot', events[0][1], None, None, 100), status)
                self.assertEqual(use.observe(None, None, None, None, None), status)
                self.assertEqual(use.observe_refusal(None, None), status)
                self.assertEqual(use.finish('confirmed'), status)
                self.assertEqual(use.public(), terminal)

    def test_input_and_public_and_event_aliases_are_isolated(self):
        use, events, before = scenario()
        original = use.public()
        before['pocket']['3']['count'] = 500
        before['store']['4']['count'] = 500
        published = use.public()
        published['expected_source']['count'] = 500
        self.assertEqual(use.public(), original)
        observed = copy.deepcopy(events[1])
        use.observe(*observed, 11)
        observed[1]['4']['count'] = 500
        self.assertIsNone(use.observe(*events[1], 12))
        self.assertEqual(use.observe(*events[0], 13), 'confirmed')


if __name__ == '__main__':
    unittest.main()
