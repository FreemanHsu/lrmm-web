import _paths
import hashlib
import json
import unittest
import pet_synthesis_recipes as recipes
from pet_synthesis_recipes import synthesis_profile, CONFIG_REPORT_SHA256


class SynthesisRecipeTests(unittest.TestCase):
    def test_each_enabled_pair_matches_complete_actual_numeric_selection(self):
        raw = (_paths.ROOT / 'docs/evidence/t655-synthesis-partners-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), CONFIG_REPORT_SHA256)
        report = json.loads(raw)
        self.assertEqual(report['mode_counts'], [{'type': 2, 'count': 720}])
        self.assertEqual(len(report['recipes']), 9)
        species = {row['resource']: row for row in report['related_monsters']}
        self.assertTrue(all(row['forbid'] == 0 for row in species.values()))
        pairs = set()
        for row in report['recipes']:
            self.assertEqual((row['type'], row['main_mixnum'], row['sub_mixnum']), (2, 0, 0))
            pair = row['main'], row['sub'];self.assertNotIn(pair, pairs);pairs.add(pair)
            result = synthesis_profile({'resource': pair[0]}, {'resource': pair[1]}, {})
            self.assertEqual(result['result_resource'], row['result'])
            self.assertEqual(result['profile_id'], f"t655-type2-{pair[0]}-{pair[1]}-{row['result']}-v1")
            self.assertEqual(result['main_base_level'], species[pair[0]]['baselevel'])
            self.assertEqual(result['sub_base_level'], species[pair[1]]['baselevel'])
            self.assertIsNone(synthesis_profile({'resource': pair[1]}, {'resource': pair[0]}, {}))
        self.assertEqual(set(recipes._PAIRS), pairs)
        self.assertIsNone(synthesis_profile({'resource': 208}, {'resource': 208}, {}))
        self.assertIsNone(synthesis_profile({'resource': 208}, {'resource': 197}, {}))

    def test_static_candidates_and_reverse_order_gain_no_authority_from_c2(self):
        # A C2 can describe a probability and loss range. It cannot authenticate
        # a result species, forbid bits or levels for an unreviewed recipe.
        candidates = ((2, 85), (194, 213), (194, 216), (258, 249), (257, 216),
                      (197, 193), (236, 227), (213, 215), (121, 216), (197, 57), (121, 245), (25, 121))
        query = dict(effective_rate=100, skill_level=1, base_rate=100, min_loss=1, loss_span=1)
        for main, sub in (*candidates, (254, 215), (208, 254), (215, 216), (287, 299)):
            for left, right in ((main, sub), (sub, main)):
                with self.subTest(main=left, sub=right):
                    self.assertIsNone(synthesis_profile({'resource': left}, {'resource': right}, query))
                    forged = dict(query, result_resource=29, main_base_level=1, sub_base_level=1)
                    self.assertIsNone(synthesis_profile({'resource': left}, {'resource': right}, forged))

    def test_unknown_and_coerced_values_do_not_enable_a_recipe(self):
        for value in (True, False, '208', 208.0, None, [], -1, 65536):
            self.assertIsNone(synthesis_profile({'resource': value}, {'resource': 21}, {}))
        self.assertIsNone(synthesis_profile({'resource': 208}, None, {}))
        self.assertIsNone(synthesis_profile({'resource': 208}, {'resource': 21}, None))
        first = synthesis_profile({'resource': 208}, {'resource': 21}, {})
        first['result_resource'] = 0
        self.assertEqual(synthesis_profile({'resource': 208}, {'resource': 21}, {})['result_resource'], 269)


if __name__ == '__main__': unittest.main()
