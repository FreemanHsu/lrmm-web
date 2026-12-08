"""T833 fixed-family and branch guards; synthetic only, no server claims."""
import _paths
import unittest

from inventory_transfer import InventoryTransfer
from inventory_transfer_profiles import TRANSFER_ITEMS, ordinary_stack, transfer_capability
from test_inventory_transfer import record


APPROVED = (311, 319, 875, 3704, 3705, 8101, 8127, 8143, 8144,
            8205, 8344, 8345, 9391)


def transfer(source, target=None, count=1):
    pocket = {'0': source}
    if target is not None:
        pocket['79'] = target
    return InventoryTransfer('family', 0, 79, count, pocket)


class TransferFamilyTests(unittest.TestCase):
    def test_exact_capability_is_fresh_and_fixed_independent_of_shop_profiles(self):
        self.assertEqual(TRANSFER_ITEMS, APPROVED)
        capability = transfer_capability()
        self.assertEqual(capability, {'profile_id': 'ordinary-stack-transfer-v1',
                                     'items': list(APPROVED), 'max_count': 999})
        capability['items'].append(201)
        capability['max_count'] = 65535
        self.assertEqual(transfer_capability()['items'], list(APPROVED))
        self.assertEqual(transfer_capability()['max_count'], 999)

    def test_all_thirteen_support_plain_split_and_same_item_merge(self):
        for item in APPROVED:
            with self.subTest(item=item):
                for slot in (0, 79):
                    for count in (1, 999):
                        self.assertTrue(ordinary_stack(record(slot, item, count), slot))
                source, target = record(0, item, 2), record(79, item, 1)
                self.assertEqual(transfer(source).public()['mode'], 'split')
                self.assertEqual(transfer(source, target).public()['mode'], 'merge')

    def test_predicate_strict_types_complete_fields_and_slot_identity(self):
        original = record(0, 319, 2)
        for slot in (-1, 80, True, False, 0.0, '0', None, 79):
            with self.subTest(slot=slot):
                self.assertFalse(ordinary_stack(original, slot))
        invalid = [None, [], {}, {**original, 'extra': 0}]
        for field in original:
            invalid.append({k: v for k, v in original.items() if k != field})
            invalid.extend({**original, field: value}
                           for value in (True, False, float(original[field]), str(original[field]), None))
        for value in invalid:
            with self.subTest(record=value):
                self.assertFalse(ordinary_stack(value, 0))
                with self.assertRaises(ValueError):
                    transfer(value)

    def test_unknown_max_one_and_nonordinary_fields_rejected_on_either_side(self):
        changes = [{'item': item} for item in (0, 201, 806, 5910, 8115, 65535)]
        changes += [{'count': count} for count in (0, 1000)]
        changes += [{field: 1} for field in ('option', 'option_level', 'duration',
                                          'synergy', 'synergy_level')]
        for change in changes:
            for slot in (0, 79):
                with self.subTest(change=change, slot=slot):
                    source, target = record(0, 319, 2), record(79, 319, 2)
                    selected = source if slot == 0 else target
                    selected.update(change)
                    self.assertFalse(ordinary_stack(selected, slot))
                    with self.assertRaises(ValueError):
                        transfer(source, target)
        for item in (201, 806, 5910, 8115):
            self.assertFalse(ordinary_stack(record(0, item, 1), 0))
            with self.assertRaises(ValueError):
                transfer(record(0, item, 1), record(79, item, 1))

    def test_distinct_family_ids_never_merge_but_plain_singles_still_swap(self):
        for source_item, target_item in ((311, 3705), (3705, 311), (319, 875)):
            for source_count, target_count in ((2, 2), (2, 1), (1, 2)):
                with self.subTest(source=source_item, target=target_item,
                                  counts=(source_count, target_count)), self.assertRaises(ValueError):
                    transfer(record(0, source_item, source_count), record(79, target_item, target_count))
            self.assertEqual(transfer(record(0, source_item, 1),
                                      record(79, target_item, 1)).public()['mode'], 'swap')

    def test_material_quantity_boundaries_and_exact_afterimages(self):
        source = record(0, 319, 999)
        use = transfer(source, count=998)
        after = {'0': record(0, 319, 1), '79': record(79, 319, 998)}
        self.assertIsNone(use.observe(after, 79))
        self.assertEqual(use.observe(after, 0), 'confirmed')
        use = transfer(record(0, 319, 998), record(79, 319, 1), count=998)
        after = {'79': record(79, 319, 999)}
        self.assertIsNone(use.observe(after, 0))
        self.assertEqual(use.observe(after, 79), 'confirmed')
        for target, count in ((None, 999), (None, 1000), (record(79, 319, 999), 1),
                              (record(79, 319, 998), 2), (record(79, 319, 1), 1000)):
            with self.subTest(target=target, count=count), self.assertRaises(ValueError):
                transfer(source, target, count)
        for count in (0, -1, True, 1.0, '1'):
            with self.subTest(count=count), self.assertRaises(ValueError):
                transfer(source, count=count)


if __name__ == '__main__':
    unittest.main()
