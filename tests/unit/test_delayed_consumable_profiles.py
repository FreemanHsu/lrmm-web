"""T847 candidate checks against pinned evidence; no runtime/live approval."""
import _paths
import hashlib
import json
from pathlib import Path
import unittest

from consumable_profiles import consumable_profile, consumable_profiles
from delayed_consumable_profiles import (delayed_consumable_profile,
                                          delayed_consumable_profiles)


class DelayedConsumableProfileTests(unittest.TestCase):
    def test_all_56_profiles_match_pinned_source_exactly(self):
        raw = (Path(__file__).resolve().parents[2] / 'docs/evidence/'
               't846-delayed-source/delayed-consumables-source.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79')
        source = json.loads(raw)['accepted']
        profiles = delayed_consumable_profiles()
        self.assertEqual(len(source), 56)
        self.assertEqual([p['item'] for p in profiles], sorted(r['item'] for r in source))
        self.assertEqual(sum(p['stat'] == 'hp' for p in profiles), 35)
        self.assertEqual(sum(p['stat'] == 'mp' for p in profiles), 21)
        for row in source:
            with self.subTest(item=row['item']):
                kind, index, amount = row['effect']
                self.assertEqual(delayed_consumable_profile(row['item']), {
                    'profile_id': 'ordinary-character-stat-delayed-v1',
                    'item': row['item'], 'name': row['client_name'],
                    'target': 3, 'quantity': 1, 'stat_index': index,
                    'stat': 'hp' if index == 10 else 'mp',
                    'maximum_stat': 'max_hp' if index == 10 else 'max_mp',
                    'amount': amount, 'client_delay_ms': row['client_delay_ms'],
                    'configuration': row['configuration'],
                    'effect': {'effective_type': kind, 'effective_sub_type': index,
                               'effective_value': amount},
                    'evidence': {'source': 'T846 pinned original tables and client/server binaries',
                                 'current_server_row_verified': False,
                                 'live_use_verified': False},
                })

    def test_misleading_names_and_neighbor_amounts_are_not_inferred(self):
        for item, amount, delay in ((4373, 600, 546), (8659, 1080, 756),
                                    (8660, 1320, 861), (8661, 1560, 966)):
            profile = delayed_consumable_profile(item)
            self.assertEqual((profile['stat'], profile['amount'], profile['client_delay_ms']),
                             ('hp', amount, delay))
        self.assertNotEqual(delayed_consumable_profile(8659)['amount'],
                            delayed_consumable_profile(8618)['amount'])

    def test_unknown_type_pet_timed_and_old_family_are_excluded(self):
        for item in (None, True, 164.0, '164', {}, [], 0, -1, 65536,
                     77, 8939, 8940, 8326, 4371, 3704, 3705):
            with self.subTest(item=item):
                self.assertIsNone(delayed_consumable_profile(item))
        self.assertEqual(len([p for p in consumable_profiles() if p['profile_id']=='ordinary-character-stat-zero-delay-v1']), 10)
        for profile in delayed_consumable_profiles():
            active=consumable_profile(profile['item'])
            self.assertEqual(active['client_delay_ms'],profile['client_delay_ms'])
            self.assertFalse(profile['evidence']['current_server_row_verified'])
            self.assertTrue(active['evidence']['current_server_row_verified'])
        self.assertEqual(consumable_profile(3704)['client_delay_ms'], 0)

    def test_profile_catalog_and_nested_values_are_independent(self):
        original = delayed_consumable_profile(164)
        profile = delayed_consumable_profile(164)
        catalog = delayed_consumable_profiles()
        for value in (profile, catalog[0]):
            value['configuration']['type'] = 100
            value['effect']['effective_value'] = -1
            value['evidence']['live_use_verified'] = True
            value['client_delay_ms'] = 0
        catalog.clear()
        self.assertEqual(delayed_consumable_profile(164), original)
        self.assertEqual(len(delayed_consumable_profiles()), 56)


if __name__ == '__main__':
    unittest.main()
