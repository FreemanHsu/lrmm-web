"""Pure ordinary8593 receipt tests, synthetic records only."""
import _paths
from copy import deepcopy
import unittest

from return_scroll import ReturnScrollUse
from return_scroll_profiles import return_scroll_request


def item(count=99, slot=1):
    return dict(slot=slot, item=8593, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def use(count=99, slot=1):
    return ReturnScrollUse('scroll-1', 7, slot, item(count, slot), 'Owner', '114', [8, 9])


class ReturnScrollTests(unittest.TestCase):
    def test_count_one_and_stack_exact_source_then_same_map_entry(self):
        for count in (1, 99, 999):
            op = use(count)
            after = item(count-1) if count > 1 else None
            self.assertEqual(op.public()['expected_after'], {'source': after})
            self.assertEqual(op.observe_source(after), 'pending')
            self.assertEqual(op.public()['consumption_evidence'], 'source85')
            self.assertEqual(op.transition(), 'transitioning')
            self.assertEqual(op.ready(8, '114', [10, 11], after), 'confirmed')
            result = op.public()
            self.assertEqual(result['epoch'], 7)
            self.assertEqual(result['consumption_evidence'], 'source85_and_entry_inventory')
            self.assertEqual(result['to'], dict(epoch=8, map='114', cell=[10, 11]))

    def test_b0_before85_and_normal_entry_without85_keep_evidence_distinct(self):
        for source in (False, True):
            op = use()
            op.transition()
            if source:
                op.observe_source(item(98))
            self.assertEqual(op.ready(8, '057', [1, 2], item(98)), 'confirmed')
            result = op.public()
            self.assertEqual(result['observed'], dict(source85=source, transition=True, entry_inventory=True))
            self.assertEqual(result['consumption_evidence'],
                             'source85_and_entry_inventory' if source else 'normal_entry_inventory')

    def test_single_evidence_and_forced_finish_never_claim_teleport(self):
        op = use()
        op.observe_source(item(98))
        self.assertEqual(op.status, 'pending')
        self.assertIsNone(op.public()['to'])
        op.finish('unconfirmed')
        before = op.public()
        op.transition(); op.ready(8, '057', [1, 2], item(98))
        self.assertEqual(op.public(), before)
        op = use(); op.transition()
        self.assertEqual(op.status, 'transitioning')
        self.assertEqual(use().ready(8, '057', [1, 2], item(98)), 'unconfirmed')

    def test_unchanged_wrong_item_extra_decrement_and_zero_record_conflict(self):
        for record in (item(), item(97), item(98) | {'item': 8594}, item(0), None,
                       item(98) | {'option': 1}):
            for ready in (False, True):
                op = use()
                if ready:
                    op.transition(); op.ready(8, '057', [1, 2], record)
                else:
                    op.observe_source(record)
                self.assertEqual(op.status, 'conflict')
                before = op.public()
                op.observe_source(item(98)); op.transition(); op.ready(8, '057', [1, 2], item(98))
                self.assertEqual(op.public(), before)

    def test_full_record_strict_types_and_bad_ready_are_atomic(self):
        invalid = [False, [], {}, item(98) | {'slot': 2}, item(98) | {'extra': 0}]
        invalid += [item(98) | {k: True} for k in item()]
        invalid += [item(98) | {k: 1.0} for k in item()]
        op = use(); op.transition()
        before = op.public()
        for record in invalid:
            with self.subTest(record=record), self.assertRaises(ValueError):
                op.observe_source(record)
            self.assertEqual(op.public(), before)
            with self.assertRaises(ValueError): op.ready(8, '057', [1, 2], record)
            self.assertEqual(op.public(), before)
        for args in ((True, '057', [1, 2]), (8, 57, [1, 2]), (8, '057', [True, 2]),
                     (8, '057', (1, 2)), (-1, '057', [1, 2])):
            with self.assertRaises(ValueError): op.ready(*args, item(98))
            self.assertEqual(op.public(), before)

    def test_constructor_request_slot_count_and_forced_status_limits(self):
        base = dict(request_id='id', epoch=7, source_slot=1, item=item(),
                    character='Owner', from_map='057', from_cell=[1, 2])
        changes = [dict(source_slot=x) for x in (True, -1, 80, 1.0)]
        changes += [dict(item=item(x)) for x in (True, 0, 1000, 1.0)]
        changes += [dict(request_id=x) for x in ('', 'a b', 'a'*81, True)]
        changes += [dict(epoch=True), dict(character=''), dict(from_cell=[0, 256])]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError): ReturnScrollUse(**(base | change))
        for slot in (0, 79):
            self.assertEqual(use(1, slot).source, slot)
            self.assertEqual(return_scroll_request(slot), bytes([0x84, slot, 3]))
        for status in ('confirmed', 'pending', True, None):
            with self.assertRaises(ValueError): use().finish(status)

    def test_inputs_public_and_terminal_receipts_are_independent(self):
        row, pos = item(), [8, 9]
        op = ReturnScrollUse('id', 7, 1, row, 'Owner', '114', pos)
        expected = deepcopy(op.public())
        row['count'] = 5; pos[0] = 2
        result = op.public(); result['item']['count'] = 2
        result['observed']['source85'] = True; result['from']['cell'][0] = 1
        self.assertEqual(op.public(), expected)
        op.transition(); op.ready(8, '057', [1, 2], item(98))
        before = op.public()
        op.finish('conflict'); op.observe_source(item()); op.transition()
        self.assertEqual(op.public(), before)


if __name__ == '__main__':
    unittest.main()
