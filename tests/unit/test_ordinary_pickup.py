"""Offline model vectors and explicitly labelled historical wire replay."""
import _paths
from copy import deepcopy
import json
from pathlib import Path
import unittest

from gameplay import ground_entry, inventory_delta, inventory_entry
from ordinary_pickup import OrdinaryPickup, check_drop


def row(slot=4, item=354, count=1, **attrs):
    return dict(slot=slot, item=item, count=count,
                **dict(dict(option=0, option_level=0, duration=0,
                            synergy=0, synergy_level=0), **attrs))


def drop(**fields):
    return dict(dict(id=7, kind=0, item=354, count=1, cell=[12, 13], generation=9), **fields)


class OrdinaryPickupTests(unittest.TestCase):
    def make(self, pocket=None, **fields):
        return OrdinaryPickup('pickup-one', drop(**fields), pocket or {}, 22, sequence=10)

    def test_both_orders_and_server_selected_slot(self):
        for reverse in (False, True):
            p = self.make()
            after = {'53': row(53, option=17, option_level=4, duration=987,
                               synergy=2, synergy_level=8)}
            calls = [lambda t: p.observe_inventory(after, 53, sequence=t),
                     lambda t: p.observe_pickup(3, 22, 7, sequence=t)]
            if reverse:
                calls.reverse()
            self.assertIsNone(calls[0](11))
            self.assertEqual(calls[1](12), 'confirmed')
            self.assertEqual(p.public()['item_observed'], after['53'])

    def test_existing_stack_keeps_actual_attributes(self):
        before = {'4': row(count=7, option=9, duration=123)}
        after = {'4': row(count=10, option=9, duration=123)}
        p = self.make(before, count=3)
        self.assertIsNone(p.observe_inventory(after, 4, sequence=11))
        self.assertEqual(p.observe_pickup(3, 22, 7, sequence=12), 'confirmed')

    def test_plain_ordinary_ids_are_not_bead_allowlist(self):
        for item in (107, 6162, 3704, 65535):
            p = self.make(item=item)
            p.observe_inventory({'4': row(item=item)}, 4, sequence=11)
            self.assertEqual(p.observe_pickup(3, 22, 7, sequence=12), 'confirmed')

    def test_one_evidence_duplicate_and_stale_sequence_do_not_confirm(self):
        p = self.make()
        for sequence in (9, 10):
            self.assertIsNone(p.observe_inventory({'4': row()}, 4, sequence=sequence))
        self.assertIsNone(p.observe_pickup(3, 22, 7, sequence=11))
        self.assertIsNone(p.observe_pickup(3, 22, 7, sequence=12))
        self.assertIsNone(p.observe_inventory({'4': row()}, 4, sequence=12))
        self.assertEqual(p.status, 'pending')

    def test_unchanged_85_is_not_evidence(self):
        p = self.make({'4': row()})
        p.observe_inventory({'4': row()}, 4, sequence=11)
        p.observe_pickup(3, 22, 7, sequence=12)
        self.assertEqual(p.status, 'pending')

    def test_wrong_count_item_or_additional_slot_changes_conflict(self):
        for after in ({'4': row(count=2)}, {'4': row(item=355)},
                      {'4': row(), '5': row(5)}, {}):
            p = self.make({'9': row(9, item=107)})
            self.assertEqual(p.observe_inventory(after, 4, sequence=11), 'conflict')

    def test_wrong_existing_item_cannot_be_replaced(self):
        p = self.make({'4': row(item=107)})
        self.assertEqual(p.observe_inventory({'4': row(count=2)}, 4, sequence=11), 'conflict')

    def test_each_existing_attribute_is_protected(self):
        for name in ('option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            p = self.make({'4': row()})
            self.assertEqual(p.observe_inventory({'4': row(count=2, **{name: 1})}, 4,
                                                 sequence=11), 'conflict')

    def test_observed_slot_must_equal_changed_slot(self):
        p = self.make()
        self.assertEqual(p.observe_inventory({'4': row()}, 5, sequence=11), 'conflict')

    def test_partial_regression_conflicts(self):
        p = self.make()
        p.observe_inventory({'4': row()}, 4, sequence=11)
        self.assertEqual(p.observe_inventory({}, 4, sequence=12), 'conflict')

    def test_other_actor_and_unrelated_drop(self):
        for actor in ((3, 21), (4, 22)):
            p = self.make()
            self.assertIsNone(p.observe_pickup(*actor, 8, sequence=11))
            self.assertEqual(p.observe_pickup(*actor, 7, sequence=12), 'conflict')

    def test_rejection_requires_unique_attribution_and_no_partial(self):
        p = self.make()
        self.assertEqual(p.observe_rejection(attributed=True, sequence=11), 'rejected')
        self.assertEqual(self.make().observe_rejection(attributed=False, sequence=11), 'conflict')
        for kind in ('85', '87'):
            p = self.make()
            if kind == '85':
                p.observe_inventory({'4': row()}, 4, sequence=11)
            else:
                p.observe_pickup(3, 22, 7, sequence=11)
            self.assertEqual(p.observe_rejection(attributed=True, sequence=12), 'conflict')

    def test_terminal_late_contradiction_preserves_status_and_requires_recovery(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            p = self.make()
            if status == 'confirmed':
                p.observe_inventory({'4': row()}, 4, sequence=11)
                p.observe_pickup(3, 22, 7, sequence=12)
            elif status == 'rejected':
                p.observe_rejection(attributed=True, sequence=12)
            else:
                p.finish(status)
            # An own broadcast contradicts rejection. A different hero's
            # broadcast contradicts our confirmed pickup.
            p.observe_pickup(3, 22 if status == 'rejected' else 21, 7, sequence=13)
            self.assertEqual(p.status, status)
            self.assertTrue(p.public()['recovery_required'])

    def test_other_winner_after_rejection_does_not_retire_inventory_watch(self):
        p = self.make()
        p.observe_rejection(attributed=True, sequence=11)
        self.assertIsNone(p.observe_pickup(3, 21, 7, sequence=12))
        self.assertIsNone(p.observe_pickup(3, 21, 7, sequence=13))
        self.assertFalse(p.public()['recovery_required'])
        p.observe_inventory({'4': row()}, 4, sequence=14)
        self.assertEqual(p.status, 'rejected')
        self.assertTrue(p.public()['recovery_required'])

    def test_duplicate_confirmed_evidence_is_harmless(self):
        p = self.make()
        p.observe_inventory({'4': row()}, 4, sequence=11)
        p.observe_pickup(3, 22, 7, sequence=12)
        p.observe_inventory({'4': row()}, 4, sequence=13)
        p.observe_pickup(3, 22, 7, sequence=14)
        self.assertFalse(p.recovery_required)

    def test_removed_reused_and_full_snapshot_cannot_succeed(self):
        self.assertEqual(self.make().invalidate_drop(), 'unconfirmed')
        self.assertEqual(self.make().invalidate_drop(reused=True), 'conflict')
        p = self.make()
        p.finish('unconfirmed', 'full_snapshot_is_not_ack')
        p.observe_inventory({'4': row()}, 4, sequence=11)
        p.observe_pickup(3, 22, 7, sequence=12)
        self.assertEqual(p.status, 'unconfirmed')

    def test_malformed_inputs_atomic_and_strict(self):
        for fields in ({'id': True}, {'kind': False}, {'item': 0}, {'count': 0},
                       {'count': True}, {'generation': 0}, {'cell': [1, True]}):
            with self.assertRaises(ValueError):
                self.make(**fields)
        p = self.make()
        bad = row(); bad['option'] = True
        with self.assertRaises(ValueError):
            p.observe_inventory({'4': bad}, 4, sequence=11)
        self.assertEqual(p.last_sequence, 10)
        self.assertEqual(p.status, 'pending')

    def test_input_output_isolated(self):
        before, target = {'4': row()}, drop()
        p = OrdinaryPickup('one', target, before, 22, sequence=0)
        before['4']['count'] = 50; target['generation'] = 99
        result = p.public(); result['drop']['generation'] = 100
        self.assertEqual(p.before['4']['count'], 1)
        self.assertEqual(p.public()['drop']['generation'], 9)

    def test_historical_6162_wire_dual_proof_replay(self):
        records = json.loads((Path(__file__).parents[1] / 'fixtures/gameplay-fixture.json').read_text())
        wire = [bytes.fromhex(r['data']) for r in records]
        pocket = inventory_entry(wire[1])['pocket']
        target = dict(ground_entry(wire[6]), generation=1)
        p = OrdinaryPickup('historical6162', target, pocket, 22, sequence=6)
        slot, item = inventory_delta(wire[7]); pocket[str(slot)] = item
        p.observe_inventory(pocket, slot, sequence=7)
        actor = int.from_bytes(wire[8][1:3], 'little')
        self.assertEqual(p.observe_pickup(actor >> 13, actor & 8191,
            int.from_bytes(wire[8][3:], 'little'), sequence=8), 'confirmed')

    def test_historical_107_stack_85_only_not_invented_pickup_proof(self):
        records = json.loads((Path(__file__).parents[1] / 'fixtures/gameplay-fixture.json').read_text())
        slot, before = inventory_delta(bytes.fromhex(records[10]['data']))
        _, after = inventory_delta(bytes.fromhex(records[11]['data']))
        # Fixture has no matching 70/87 for 107. Intent is synthetic, 85s real.
        p = self.make({str(slot): before}, item=107)
        self.assertIsNone(p.observe_inventory({str(slot): after}, slot, sequence=11))
        self.assertEqual(p.status, 'pending')


if __name__ == '__main__':
    unittest.main()
