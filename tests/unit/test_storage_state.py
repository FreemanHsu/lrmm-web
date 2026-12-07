"""Warehouse summary/detail/ownership model; no game or generated resources."""
import _paths
from copy import deepcopy
import unittest
import struct
from storage import storage_event
from storage_state import StorageState


class StorageStateTests(unittest.TestCase):
    def setUp(self):
        self.s = StorageState(5, 2, '5:3', 66)
        self.item = dict(slot=4, item=3704, count=3, option=2, option_level=1,
                         duration=0, synergy=4, synergy_level=5)
        self.catalog = dict(kind='list', action=9, unowned=False, pet_capacity=20,
            pets={}, item_capacity=20, items={'4': {k: self.item[k] for k in ('slot', 'item', 'count')}},
            stored_gold=42)
        self.observe(self.catalog)

    def observe(self, event, **kwargs):
        return self.s.observe(event, epoch=5, generation=2, **kwargs)

    def detail(self, **changes):
        return dict(kind='item_detail', action=5, mode=8, slot=4, item=self.item | changes)

    def test_summary_never_fills_missing_attributes_and_refresh_drops_old_detail(self):
        self.assertIsNone(self.s.detailed_item(4))
        self.observe(self.detail(), detail_revision=self.s.revision)
        self.assertEqual(self.s.detailed_item(4), self.item)
        self.observe(self.catalog)
        self.assertIsNone(self.s.detailed_item(4))
        self.assertNotIn('option', self.s.public()['catalog']['items']['4'])

    def test_late_detail_cannot_overwrite_new_delta_even_when_id_count_same(self):
        revision = self.s.revision
        newer = dict(kind='item_update', action=5, mode=1, slot=4, item=self.item | {'option': 9})
        self.observe(newer)
        self.assertFalse(self.observe(self.detail(), detail_revision=revision))
        self.assertEqual(self.s.detailed_item(4)['option'], 9)

    def test_detail_mismatch_invalidates_but_does_not_invent_summary(self):
        with self.assertRaises(ValueError):
            self.observe(self.detail(count=4), detail_revision=self.s.revision)
        self.assertFalse(self.s.complete)
        self.assertIsNone(self.s.detailed_item(4))
        self.assertEqual(self.s.public()['catalog']['items']['4']['count'], 3)

    def test_old_epoch_generation_and_closed_state_cannot_reopen(self):
        for epoch, generation in ((4, 2), (5, 1), (True, 2)):
            self.assertFalse(self.s.observe(self.catalog, epoch=epoch, generation=generation))
        self.observe(dict(kind='closed', action=12))
        self.assertFalse(self.observe(self.detail(), detail_revision=self.s.revision))
        self.assertFalse(self.observe(self.catalog))
        self.assertFalse(self.s.complete)

    def test_removal_and_unhandled_pet_changes_do_not_leave_complete_assets(self):
        self.observe(self.detail(), detail_revision=self.s.revision)
        self.observe(dict(kind='item_remove', action=5, mode=7, slot=4))
        self.assertNotIn('4', self.s.catalog['items'])
        self.assertIsNone(self.s.detailed_item(4))
        self.observe(dict(kind='pet_update', action=7, mode=1, slot=0, record_hex='00'*120))
        self.assertFalse(self.s.complete)

    def test_input_and_public_aliases_cannot_mutate_state(self):
        self.observe(self.detail(), detail_revision=self.s.revision)
        expected = self.s.public()
        self.item['count'] = 65535
        self.catalog['items'].clear()
        public = self.s.public();public['item_details']['4']['option'] = 88
        detail = self.s.detailed_item(4);detail['option'] = 88
        self.assertEqual(self.s.public(), expected)

    def test_quote_success_and_refusal_are_not_catalog_or_economic_acks(self):
        before = deepcopy(self.s.public())
        for kind in ('quote', 'purchase', 'item_refusal', 'pet_refusal', 'pet_detail'):
            self.assertFalse(self.observe(dict(kind=kind)))
        self.assertEqual(self.s.public(), before)

    def test_actual_codec_catalog_detail_update_and_clear_contract(self):
        catalog = b'\xf8\x09\x00\x14\x00\x14\x01' + struct.pack('<BHHI',4,3704,3,42)
        self.observe(storage_event(catalog))
        record = struct.pack('<HHBBIBB',3704,3,2,1,0,4,5)
        self.observe(storage_event(b'\xf8\x05\x08\x04'+record),detail_revision=self.s.revision)
        self.assertEqual(self.s.detailed_item(4),self.item)
        self.observe(storage_event(b'\xf8\x05\x00\x04'))
        self.assertEqual(self.s.public()['catalog']['items'],{})


if __name__ == '__main__':
    unittest.main()
