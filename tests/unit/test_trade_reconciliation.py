"""Synthetic dictionaries only. No account, server, filesystem or store."""
import _paths
from copy import deepcopy
import json
import struct
import unittest
from unittest.mock import patch

from trade_reconciliation import reconcile_trade


def row(item, count, slot, option=0):
    return dict(item=item, count=count, slot=slot, option=option, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def image(gold, *rows):
    return dict(gold=gold, inventory=dict(pocket={str(r['slot']): r for r in rows},
                                         equipment={'1': row(902, 1, 1, option=2)}))


def section(inventory):
    buf = bytearray()
    for name in ('pocket', 'equipment'):
        buf.append(len(inventory[name]))
        for r in inventory[name].values():
            buf.extend(struct.pack('<BHHBBIBB', r['slot'], r['item'], r['count'],
                                   r['option'], r['option_level'], r['duration'],
                                   r['synergy'], r['synergy_level']))
    return {'0x68': {'bytes': len(buf), 'payload_hex': buf.hex()}}


def world(owner, assets):
    return dict(player=dict(name=owner, gold=assets['gold'], entity_id=99),
                inventory=deepcopy(assets['inventory']), pets_snapshot_complete=True,
                initial_sections=section(assets['inventory']))


def record(owner, peer, mine, theirs, slot, before, after):
    return dict(version='trade-1', owner=owner, entry=8, epoch=10, request_id='private-' + owner,
                peer=dict(key='3:16', name=peer, entry_generation=71), status='confirmed',
                mine=deepcopy(mine), theirs=deepcopy(theirs), slot=slot, before=before, after=after)


class Reconciliation(unittest.TestCase):
    def setUp(self):
        goods = row(4370, 2, 0)
        del goods['slot']
        x, y = dict(items=[goods], gold=3), dict(items=[], gold=12)
        self.a = record('Forest', 'Ocean', x, y, 0,
                        image(700013, row(4370, 5, 0), row(4370, 5, 2)),
                        image(700022, row(4370, 3, 0), row(4370, 5, 2)))
        self.b = record('Ocean', 'Forest', y, x, None,
                        image(400037, row(4370, 7, 4)), image(400028, row(4370, 9, 4)))
        self.b['peer']['key'] = '3:21'
        self.b['epoch'] = 90
        self.refresh()

    def refresh(self):
        self.wa = world('Forest', self.a['after'])
        self.wb = world('Ocean', self.b['after'])

    def run_audit(self):
        return reconcile_trade(self.a, self.b, self.wa, self.wb, independent_reentry=True)

    def test_confirm_split_merge_two_way_gp_and_minimal_report(self):
        inputs = self.a, self.b, self.wa, self.wb
        before = deepcopy(inputs)
        with patch('builtins.open', side_effect=AssertionError('unexpected IO')):
            report = self.run_audit()
        self.assertEqual(inputs, before)
        self.assertEqual(report['status'], 'confirmed')
        self.assertEqual(report['net_gold_loss'], 0)
        self.assertEqual([s['gold_delta'] for s in report['sides']], [9, -9])
        for side in report['sides']:
            self.assertEqual(side['gold_difference_vs_offer'], 0)
            self.assertEqual(side['pocket_changes'], 1)
            self.assertEqual(side['equipment_changes'], 0)
            self.assertTrue(side['matches_entry_inventory'] and side['matches_after'])
        for private in ('Forest', 'Ocean', '3:16', '3:21', 'private', '700013', '400028',
                        '4370', '902', 'payload_hex', 'slot', 'epoch', 'request_id'):
            self.assertNotIn(private, json.dumps(report))
        report['sides'].clear()
        self.assertEqual(inputs, before)

    def test_two_way_items_and_reuse_of_emptied_slot(self):
        item = row(5904, 1, 4)
        del item['slot']
        self.b['slot'] = 4
        self.a['theirs']['items'] = self.b['mine']['items'] = [item]
        self.b['before'] = image(400037, row(5904, 1, 4))
        self.b['after'] = image(400028, row(4370, 2, 4))
        self.a['after']['inventory']['pocket']['6'] = dict(item, slot=6)
        self.refresh()
        self.assertEqual(self.run_audit()['status'], 'confirmed')
        self.a['after']['inventory']['pocket']['6']['count'] = 2
        self.refresh()
        self.assertEqual(self.run_audit()['status'], 'conflict')

    def test_unattested_partial_invalid_and_missing_are_unknown(self):
        for flag in (None, False, 1, 'yes'):
            self.assertEqual(reconcile_trade(self.a, self.b, self.wa, self.wb,
                                             independent_reentry=flag)['status'], 'unknown')
        self.assertEqual(reconcile_trade(self.a, self.b, self.wa, self.wb)['status'], 'unknown')
        for changes in (dict(pets_snapshot_complete=False), dict(inventory={}),
                        dict(initial_sections={}), dict(player=None)):
            self.refresh()
            self.wa.update(changes)
            self.assertEqual(self.run_audit()['status'], 'unknown')
        self.refresh()
        for invalid in (None, {}, dict(self.a, version='future'), dict(self.a, slot=False),
                        dict(self.a, after=None), dict(self.a, epoch=True)):
            report = reconcile_trade(invalid, self.b, self.wa, self.wb, independent_reentry=True)
            self.assertEqual(report, dict(status='unknown', reason='missing_or_invalid_evidence'))
        self.wa['inventory']['pocket']['0']['count'] = True
        self.assertEqual(self.run_audit()['status'], 'unknown')

    def test_irrelevant_ephemeral_ids_and_wrong_owners_or_crossed_quotes(self):
        self.assertEqual(self.run_audit()['status'], 'confirmed')
        for name in ('Other', 'Ocean'):
            self.wa['player']['name'] = name
            self.assertEqual(self.run_audit()['reason'], 'identity_mismatch')
        self.refresh()
        self.b['peer']['name'] = 'Else'
        self.assertEqual(self.run_audit()['reason'], 'identity_mismatch')
        self.b['peer']['name'] = 'Forest'
        self.a['theirs']['gold'] = 11
        self.assertEqual(self.run_audit()['reason'], 'offer_mismatch')
        self.a['theirs']['gold'] = 12
        self.b['theirs']['items'][0]['count'] = 1
        self.assertEqual(self.run_audit()['reason'], 'offer_mismatch')

    def test_fee_or_compensating_extra_gold_is_a_conflict(self):
        self.a['after']['gold'] -= 1
        self.refresh()
        report = self.run_audit()
        self.assertEqual(report['status'], 'conflict')
        self.assertEqual(report['net_gold_loss'], 1)
        self.assertEqual(report['sides'][0]['gold_difference_vs_offer'], -1)
        self.b['after']['gold'] += 1
        self.refresh()
        report = self.run_audit()
        self.assertEqual(report['net_gold_loss'], 0)
        self.assertEqual(report['status'], 'conflict')

    def test_wrong_stack_and_spurious_inventory_changes_conflict_even_if_totals_match(self):
        pocket = self.a['after']['inventory']['pocket']
        pocket['0']['count'], pocket['2']['count'] = 5, 3
        self.refresh()
        self.assertEqual(self.run_audit()['status'], 'conflict')
        pocket['0']['count'], pocket['2']['count'] = 3, 5
        pocket['7'] = row(3704, 1, 7)
        self.refresh()
        self.assertEqual(self.run_audit()['status'], 'conflict')
        del pocket['7']
        self.a['slot'] = 3
        self.assertEqual(self.run_audit()['reason'], 'source_or_capacity_mismatch')

    def test_every_attribute_and_equipment_checked(self):
        inv = self.b['after']['inventory']
        for name, key in (('equipment', '1'), ('pocket', '4')):
            for attr in ('option', 'option_level', 'duration', 'synergy', 'synergy_level', 'item'):
                inv[name][key][attr] += 1
                self.refresh()
                report = self.run_audit()
                self.assertEqual(report['status'], 'conflict')
                self.assertEqual(report['sides'][1]['equipment_changes'], int(name == 'equipment'))
                inv[name][key][attr] -= 1

    def test_drift_between_fresh_entry_world_and_recorded_after(self):
        self.wa['initial_sections'] = section(self.a['before']['inventory'])
        self.assertEqual(self.run_audit()['reason'], 'snapshot_mismatch')
        self.refresh()
        self.b['after']['inventory']['pocket']['4']['count'] += 1
        self.assertEqual(self.run_audit()['reason'], 'snapshot_mismatch')

    def test_unchanged_only_with_matching_negative_receipts(self):
        for r in (self.a, self.b):
            r.update(status='rejected', after=deepcopy(r['before']))
        self.refresh()
        self.assertEqual(self.run_audit()['status'], 'unchanged')
        self.b['status'] = 'confirmed'
        self.assertEqual(self.run_audit()['status'], 'conflict')
        self.a['status'] = 'confirmed'
        self.assertEqual(self.run_audit()['status'], 'conflict')

    def test_missing_receipt_is_never_recovered_from_world_alone(self):
        self.a.update(status='unconfirmed', after=None)
        self.assertEqual(self.run_audit()['status'], 'unknown')
        self.b.update(status='unconfirmed', after=None)
        self.assertEqual(self.run_audit()['status'], 'unknown')
        self.wa = world('Forest', self.a['before'])
        self.assertEqual(self.run_audit()['status'], 'conflict')
        self.wb = world('Ocean', self.b['before'])
        report = self.run_audit()
        self.assertEqual(report['status'], 'unknown')
        self.assertTrue(all(side['matches_before'] for side in report['sides']))
        self.assertTrue(all(side['matches_after'] is None for side in report['sides']))

    def test_gold_only_and_noop_without_item_evidence(self):
        self.a['slot'] = None
        self.a['mine']['items'] = self.b['theirs']['items'] = []
        for r in (self.a, self.b):
            r['after']['inventory'] = deepcopy(r['before']['inventory'])
        self.refresh()
        for w in (self.wa, self.wb):
            del w['initial_sections']
        report = self.run_audit()
        self.assertEqual(report['status'], 'confirmed')
        for side in report['sides']:
            self.assertEqual(side['pocket_changes'], 0)
            self.assertIsNone(side['matches_entry_inventory'])
        for r in (self.a, self.b):
            r['mine']['gold'] = r['theirs']['gold'] = 0
            r['after'] = deepcopy(r['before'])
        self.refresh()
        self.assertEqual(self.run_audit()['status'], 'unknown')

    def test_incorrect_anchor_or_invalid_quote_is_never_evidence(self):
        base = self.wa['initial_sections']['0x68']
        for section_data in (dict(base, bytes=0), dict(base, payload_hex='zz'),
                             dict(bytes=2, payload_hex='0100')):
            self.wa['initial_sections']['0x68'] = section_data
            self.assertEqual(self.run_audit()['status'], 'unknown')
        self.refresh()
        for value in (0, True, 1000):
            self.a['mine']['items'][0]['count'] = value
            self.b['theirs']['items'][0]['count'] = value
            self.assertEqual(self.run_audit()['status'], 'unknown')

    def test_cannot_exceed_source_stack_or_merge_limit(self):
        self.a['mine']['items'][0]['count'] = self.b['theirs']['items'][0]['count'] = 6
        self.assertEqual(self.run_audit()['reason'], 'source_or_capacity_mismatch')
        self.a['mine']['items'][0]['count'] = self.b['theirs']['items'][0]['count'] = 2
        self.b['before']['inventory']['pocket']['4']['count'] = 998
        self.b['after']['inventory']['pocket']['4']['count'] = 1000
        self.refresh()
        self.assertEqual(self.run_audit()['reason'], 'source_or_capacity_mismatch')
