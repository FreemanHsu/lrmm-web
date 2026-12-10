"""Offline provider provenance and isolation; no current-server assertion."""
import _paths
import hashlib
import json
from pathlib import Path
import unittest

from shop_purchase_profile import ordinary_purchase_profile, ordinary_purchase_profiles
from delayed_consumable_provider import ITEMS as DELAYED_ITEMS


ROOT = Path(__file__).resolve().parents[2]


class OrdinaryPurchaseProfileTests(unittest.TestCase):
    def test_reviewed_806_raw_zero_normalizes_to_one(self):
        value = ordinary_purchase_profile(806)
        self.assertEqual(value['profile_id'], 'ordinary-806-v1')
        self.assertEqual(value['item'], 806)
        self.assertEqual(value['raw_max_count'], 0)
        self.assertEqual(value['max_count'], 1)
        self.assertEqual(value['generation'], 'ordinary-zero-v1')
        self.assertEqual(value['expected_new_fields'], {
            'option': 0, 'option_level': 0, 'duration': 0,
            'synergy': 0, 'synergy_level': 0})
        for item in (0, 809, 5904, 8115, 60000, 65536):
            self.assertIsNone(ordinary_purchase_profile(item))

    def test_3704_profile_uses_actual_configuration_and_real_catalog_without_fixed_quote(self):
        value=ordinary_purchase_profile(3704)
        evidence=json.loads((ROOT/value['evidence'][0]).read_text())
        self.assertEqual(hashlib.sha256((ROOT/value['evidence'][0]).read_bytes()).hexdigest(),value['evidence_sha'])
        self.assertTrue(evidence['console_logged_out'] and evidence['inspection_complete'])
        self.assertEqual(value['configuration'],evidence['configuration']['item'])
        self.assertEqual((value['item'],value['raw_max_count'],value['max_count'],value['restrict_type']),(3704,999,999,262))
        self.assertEqual(value['profile_id'],'ordinary-3704-v1')
        observed=json.loads((ROOT/value['evidence'][2]).read_text())
        self.assertEqual(observed['status'],'verified_actual_recovered_movement_and_shop90_catalog')
        self.assertEqual(observed['item3704_row']['resource'],3704)
        self.assertNotIn('unit_price',value)
        self.assertNotIn('catalog_slot',value)

    def test_new_family_requires_archived_full_configuration_match(self):
        from ordinary_purchase_family import profiles
        for key, candidate in profiles().items():
            if key == '3704':
                continue
            approved = ordinary_purchase_profile(int(key))
            archive = (ROOT / approved['current_configuration_evidence']).read_bytes()
            self.assertEqual(hashlib.sha256(archive).hexdigest(), approved['current_configuration_sha256'])
            report = json.loads(archive)
            self.assertTrue(report['read_only'] and report['matches'] and report['console_logged_out'])
            self.assertEqual(report['comparisons']['configuration_by_item'][key], candidate['configuration'])
            self.assertEqual(approved['configuration'], candidate['configuration'])
            self.assertEqual(approved['expected_new_fields'], candidate['expected_new_fields'])
            self.assertNotIn('unit_price', approved)
            self.assertNotIn('catalog_slot', approved)

    def test_invalid_types_are_not_coerced(self):
        class Number(int):
            pass
        for value in (True, False, 806.0, '806', None, [], {}, Number(806)):
            self.assertIsNone(ordinary_purchase_profile(value))

    def test_nested_return_values_are_isolated(self):
        original = ordinary_purchase_profile(806)
        value = ordinary_purchase_profile(806)
        value['expected_new_fields']['option'] = 4
        value['configuration']['maxCnt'] = 99
        value['evidence'].clear()
        value['profile_id'] = 'bad'
        self.assertEqual(ordinary_purchase_profile(806), original)

    def test_enumeration_is_canonical_and_deeply_isolated(self):
        values = ordinary_purchase_profiles()
        self.assertEqual(values, {str(i): ordinary_purchase_profile(i) for i in (806,807,808,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391,201,875,311,319,877,878,879,880,881,*DELAYED_ITEMS)})
        values['806']['expected_new_fields']['duration'] = 9
        values.clear()
        self.assertEqual(ordinary_purchase_profiles(), {str(i): ordinary_purchase_profile(i) for i in (806,807,808,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391,201,875,311,319,877,878,879,880,881,*DELAYED_ITEMS)})

    def test_evidence_hash_current_fields_and_server_version_match_archive(self):
        value = ordinary_purchase_profile(806)
        source = ROOT / value['evidence'][0]
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), value['evidence_sha'])
        evidence = json.loads(source.read_text())
        config = dict(zip(evidence['fields'], evidence['rows'][0]))
        for field, actual in config.items():
            self.assertEqual(value['configuration'][field], actual)
        self.assertEqual(value['source_version'], evidence['fingerprints'][0]['sha256'])
        for path in value['evidence']:
            self.assertTrue((ROOT / path).is_file())


if __name__ == '__main__':
    unittest.main()
