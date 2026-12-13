"""The pocket only advertises the gateway's reviewed directions."""
import json
import re
import subprocess
import unittest

import _paths
import pet_synthesis_recipes as recipes


EXPECTED = [[a, b, result] for table in (recipes._PAIRS, recipes._ROUTE_PAIRS, recipes._PHASE8_PAIRS)
            for (a, b), result in table.items()]


class PetRecipeHints(unittest.TestCase):
    def test_display_rows_match_gateway_including_direction_and_multiplicity(self):
        source = (_paths.ROOT / 'web/pet-ui.js').read_text(encoding='utf-8')
        index = re.search(r'\bconst\s+recipePairs\s*=\s*', source)
        self.assertIsNotNone(index)
        actual, _ = json.JSONDecoder().raw_decode(source, index.end())
        self.assertEqual(sorted(actual), sorted(EXPECTED))

    def test_pocket_ui(self):
        script = _paths.ROOT / 'tests/js/test_pet_recipe_hints.js'
        subprocess.run(['node', '--no-sparkplug', str(script), json.dumps(EXPECTED)],
                       check=True, timeout=15)
