"""T690 narrow offline evidence/profile tests; synthetic purchase observations."""
import _paths
import hashlib
import json
from pathlib import Path
import unittest

from ordinary_purchase_family import CONFIGURATION_FIELDS, profiles
from research_ordinary_consumables import excerpt, PINNED
from research_ordinary_purchase_family import (
    ZERO_FIELDS, generation_rejections, current_configuration_query,
    compare_current_configuration,
)
from shop_purchase import OrdinaryPurchase, purchase_quote
from shop_purchase_profile import ordinary_purchase_profiles


ROOT = Path(__file__).resolve().parents[2]


def numeric_rows():
    return [[profile['configuration'][field] for field in CONFIGURATION_FIELDS]
            for profile in profiles().values()]


class OrdinaryPurchaseFamilyTests(unittest.TestCase):
    def test_ten_candidates_match_complete_original_row_bytes(self):
        values = profiles()
        self.assertEqual(set(values), {str(item) for item in PINNED})
        first = next(iter(values.values()))
        raw = (ROOT / first['evidence'][0]).read_bytes()
        archive = json.loads(raw)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), first['evidence_sha'])
        self.assertEqual(archive['configuration_fields'], list(CONFIGURATION_FIELDS))
        self.assertEqual(len(CONFIGURATION_FIELDS), 22)
        self.assertEqual(len(archive['rows']), 10)
        for row in archive['rows']:
            profile = values[str(row['item'])]
            blob = bytes.fromhex(row['row_hex'])
            self.assertEqual(hashlib.sha256(blob).hexdigest(), row['row_sha256'])
            original = dict(zip(archive['original_item_fields'], excerpt(blob, 0, 50)[0]))
            configuration = {field: int(original[field]) for field in CONFIGURATION_FIELDS}
            self.assertEqual(configuration, row['configuration'])
            self.assertEqual(configuration, profile['configuration'])
            self.assertEqual(generation_rejections(configuration), [])
            self.assertEqual(profile['source_item_offset'], row['offset'])
            self.assertEqual(profile['source_version'], archive['source_sha256']['server'])
            self.assertEqual(profile['source_table_sha256'], archive['source_sha256']['s_item.MYD'])
            self.assertEqual(profile['evidence_sha'], first['evidence_sha'])
            for field, config_field in (('item', 'idx'), ('type', 'type'),
                    ('raw_max_count', 'maxCnt'), ('max_count', 'maxCnt'),
                    ('duration', 'duration'), ('duration_type', 'duration_type'),
                    ('restrict_type', 'restrict_type'),
                    ('make_synergy_type', 'make_synergy_type'),
                    ('make_synergy_level', 'make_synergy_level')):
                self.assertEqual(profile[field], configuration[config_field])
            self.assertFalse(profile['current_server_verified_here'])
            self.assertEqual(profile['review_status'], 'static_candidate_only')
            self.assertEqual(profile['generation'], 'ordinary-zero-v1')
            self.assertNotIn('catalog_slot', profile)
            self.assertNotIn('unit_price', profile)

    def test_original_generation_branches_are_archived_and_hash_pinned(self):
        archive = json.loads((ROOT / profiles()['3705']['evidence'][0]).read_text())
        expected = {
            '080c9afe-080c9b2c': '8fd48d353b3093ce7cd78d733a347f91696d60831776270c649393af614a7aba',
            '080c9b89-080c9be3': '618be9ad7040f8388afc82b7debff59e1e14b4955349257b9819e1ac40d52e58',
            '080c8552-080c85c9': 'e9f8641d9e131ed03e06fa6bb6945c104ccc541d435bdfe12551b2fb555f35a6',
            '080c8711-080c871e': 'c6aeca6b8cad0e430bfc2156a599f01c40e7c7b68b10c172ea3186e04d281350',
            '08064dd0-08064eb5': 'ed4efbe4c1b04150a2f9dfbabd402c0e03e92f57fca0dc4f5d505e965d9c7f23',
        }
        self.assertEqual(set(archive['server_machine']), set(expected))
        for key, sha in expected.items():
            span = archive['server_machine'][key]
            self.assertEqual(hashlib.sha256(bytes.fromhex(span['hex'])).hexdigest(), sha)
            self.assertEqual(span['sha256'], sha)

    def test_other_generation_rules_are_explicitly_excluded(self):
        config = profiles()['3705']['configuration']
        for field in ZERO_FIELDS:
            with self.subTest(field=field):
                self.assertIn(f'nonzero_review_field:{field}',
                              generation_rejections(config | {field: 1}))
        for change in ({'type': 60}, {'type': 3}, {'maxCnt': 0}, {'idx': 8115},
                       {'duration': None}, {'price': True}, {'price': -1},
                       {'restrict_type': 4294967296}):
            with self.subTest(change=change):
                self.assertTrue(generation_rejections(config | change))
        self.assertEqual(generation_rejections({}), ['requires_exact_22_fields'])
        # Price/restrict are provenance; nonzero restrict is no blanket buy ban.
        self.assertEqual(generation_rejections(config | {'price': 0}), [])

    def test_profiles_are_isolated_and_not_installed_as_production_eligibility(self):
        production_before = ordinary_purchase_profiles()
        baseline = profiles()
        changed = profiles()
        changed['3705']['configuration']['maxCnt'] = 1
        changed['3705']['expected_new_fields']['synergy'] = 9
        changed['3705']['evidence'].clear()
        changed['3704']['configuration']['price'] = 9
        changed.clear()
        self.assertEqual(profiles(), baseline)
        self.assertEqual(ordinary_purchase_profiles(), production_before)
        self.assertEqual(baseline['3704']['configuration'],
                         ordinary_purchase_profiles()['3704']['configuration'])

    def test_fixed_current_query_and_strict_comparison_keep_observed_differences(self):
        query = current_configuration_query()
        columns = ','.join(f'COALESCE({field},-1)' for field in CONFIGURATION_FIELDS)
        self.assertEqual(query, f'SELECT {columns} FROM S_Data.s_item WHERE idx IN '
                         '(3704,3705,8101,8127,8143,8144,8205,8344,8345,9391) ORDER BY idx LIMIT 11;')
        rows = numeric_rows()
        self.assertTrue(compare_current_configuration(list(reversed(rows)))['matches'])
        rows[1][CONFIGURATION_FIELDS.index('duration')] = -1
        result = compare_current_configuration(rows)
        self.assertFalse(result['matches'])
        self.assertEqual(result['differences'], [
            {'item': 3705, 'field': 'duration', 'expected': 0, 'observed': -1}])
        self.assertEqual(result['configuration_by_item']['3705']['duration'], -1)
        self.assertIn('invalid_numeric_field:duration',
                      result['generation_rejections_by_item']['3705'])
        for malformed in (rows[:-1], rows + [rows[0]], [rows[0]] * 10,
                          [row[:-1] for row in rows],
                          [[True] + row[1:] for row in rows],
                          [[8115] + row[1:] for row in rows]):
            with self.assertRaises(ValueError):
                compare_current_configuration(malformed)

    def test_existing_model_accepts_family_with_synthetic_positive_catalog_price(self):
        for profile in profiles().values():
            # A fictional fresh positive quote tests model compatibility; this
            # is not evidence that these items occur in any actual directory.
            operation = OrdinaryPurchase('family', {}, 10000, 10,
                                         profile=profile, quantity=2, unit_price=7)
            self.assertEqual(operation.public()['status'], 'pending')
            self.assertEqual(operation.public()['item'], profile['item'])
        profile = profiles()['3705']
        operation = OrdinaryPurchase('mp-normal', {}, 20000, 10,
                                     profile=profile, quantity=2, unit_price=5000)
        after = {'0': {'slot': 0, 'item': 3705, 'count': 2,
                       **profile['expected_new_fields']}}
        self.assertIsNone(operation.observe_inventory(after, 0, 11))
        self.assertEqual(operation.observe_gold(10000, 12), 'confirmed')
        self.assertEqual(operation.public()['slot'], 0)

    def test_representative_local_rejection_and_unconfirmed_are_not_server_rejection(self):
        profile = profiles()['3705']
        with self.assertRaisesRegex(ValueError, 'Insufficient purchase gold'):
            OrdinaryPurchase('mp-budget', {}, 4999, 10,
                             profile=profile, quantity=1, unit_price=5000)
        with self.assertRaisesRegex(ValueError, 'Invalid purchase unit price'):
            purchase_quote(profiles()['8144'], 1, 0, 20000)
        operation = OrdinaryPurchase('mp-no-ack', {}, 20000, 10,
                                     profile=profile, quantity=1, unit_price=5000)
        self.assertIsNone(operation.observe_gold(20000, 11))
        self.assertEqual(operation.public()['status'], 'pending')
        self.assertEqual(operation.finish('unconfirmed'), 'unconfirmed')


if __name__ == '__main__':
    unittest.main()
