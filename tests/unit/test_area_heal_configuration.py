"""Exact current-data gate; synthetic rows are not a current DB observation."""
import _paths
from copy import deepcopy
import sys
import unittest
sys.path.insert(0, str(_paths.ROOT / 'tools'))
from check_area_heal_configuration import EXPECTED, classify


class AreaHealConfigurationTests(unittest.TestCase):
    def test_both_levels_every_value_type_and_cardinality_are_required(self):
        self.assertTrue(classify(EXPECTED))
        for row in range(2):
            for field in range(20):
                for value in (EXPECTED[row][field] + 1, True, None):
                    bad = deepcopy(EXPECTED); bad[row][field] = value
                    self.assertFalse(classify(bad), (row, field, value))
        for bad in ([], EXPECTED[:1], EXPECTED[::-1], EXPECTED + [EXPECTED[0]],
                    [EXPECTED[0], EXPECTED[0]], tuple(EXPECTED)):
            self.assertFalse(classify(bad))


if __name__ == '__main__': unittest.main()
