"""Bind the bounded provider to the actual, read-only T378 evidence."""
import _paths
import hashlib
import json
from pathlib import Path
import unittest

from shop_sale_price import EVIDENCE_SHA256, PROFILE, profile


class SalePriceTests(unittest.TestCase):
    def test_profiles_match_actual_configuration_and_original_gate(self):
        raw = (Path(__file__).resolve().parents[2] /
               'docs/evidence/t378-npc-sale-configuration-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EVIDENCE_SHA256)
        evidence = json.loads(raw)
        self.assertEqual(evidence['status'], 'configuration_observed')
        self.assertTrue(evidence['read_only'])
        self.assertTrue(evidence['console_logged_out'])
        data = evidence['configuration']
        self.assertEqual(data['npc'], dict(idx=90, type=2, birth_zone_idx=57,
            birth_zone_x=100, birth_zone_y=104, sell_type=2, sell_ratio=50))
        self.assertEqual([r['idx'] for r in data['items']], list(range(5904, 5911)))
        for row in data['items']:
            self.assertEqual(row['type'], 1)
            self.assertEqual((row['make_synergy_type'], row['make_synergy_level']), (0, 0))
            self.assertEqual(profile(row['idx']), dict(item=row['idx'],
                base_price=row['price'], max_count=row['maxCnt'],
                duration=row['duration'], duration_type=row['duration_type'],
                restrict_type=row['restrict_type'], price_profile=PROFILE))
            self.assertEqual(row['restrict_type'] & 1, 0)
            self.assertEqual(row['duration_type'], 0)

    def test_unknown_and_non_integer_items_cannot_obtain_a_price(self):
        for value in (None, True, False, '5904', 5904.0, -1, 5903, 5911, 8115, 8593, 8326):
            self.assertIsNone(profile(value))

    def test_returned_profile_cannot_mutate_trusted_prices(self):
        value = profile(5904)
        value['base_price'] = 1
        value['restrict_type'] = 1
        self.assertEqual(profile(5904)['base_price'], 550)
        self.assertEqual(profile(5904)['restrict_type'], 2)


if __name__ == '__main__':
    unittest.main()
