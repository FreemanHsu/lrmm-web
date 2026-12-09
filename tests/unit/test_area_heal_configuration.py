"""Exact current-data gate; synthetic rows are not a current DB observation."""
import _paths
from copy import deepcopy
import sys
import unittest
sys.path.insert(0, str(_paths.ROOT / 'tools'))
from check_area_heal_configuration import EXPECTED, DAMAGE_EXPECTED, QUERY, DAMAGE_QUERY, classify, family_spec, PET20_QUERY, PET20_EXPECTED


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

    def test_damage_family_all_fields_types_and_no_cross_family_acceptance(self):
        self.assertTrue(classify(DAMAGE_EXPECTED,'damage'))
        self.assertFalse(classify(EXPECTED,'damage'))
        self.assertFalse(classify(DAMAGE_EXPECTED))
        for row in range(2):
            for field in range(20):
                for value in (DAMAGE_EXPECTED[row][field]+1,True,None):
                    bad=deepcopy(DAMAGE_EXPECTED);bad[row][field]=value
                    self.assertFalse(classify(bad,'damage'))
        for bad in ([],DAMAGE_EXPECTED[:1],DAMAGE_EXPECTED[::-1],DAMAGE_EXPECTED+[DAMAGE_EXPECTED[0]],tuple(DAMAGE_EXPECTED)):
            self.assertFalse(classify(bad,'damage'))
        for bad in (None,True,'13','heal OR damage'):
            with self.assertRaises(ValueError):family_spec(bad)
        self.assertNotIn('=12',DAMAGE_QUERY)
        self.assertIn('=12',QUERY)
        for token in ('t0000001','t0000111','LIMIT 3','COUNT(*)'):
            self.assertIn(token,DAMAGE_QUERY)

    def test_fixed_pet20_all_fields_and_qualification_fail_closed(self):
        self.assertTrue(classify(PET20_EXPECTED,'pet20'))
        for field in range(29):
            for value in (PET20_EXPECTED[0][field]+1,True,None):
                bad=deepcopy(PET20_EXPECTED);bad[0][field]=value
                self.assertFalse(classify(bad,'pet20'))
        for bad in ([],PET20_EXPECTED*2,tuple(PET20_EXPECTED),EXPECTED,DAMAGE_EXPECTED):
            self.assertFalse(classify(bad,'pet20'))
        for token in ('d.skill_index=20','d.level=2','m.type=269','m.type=208',"'t0001111'",'rquireUpdateType','LIMIT 3'):
            self.assertIn(token,PET20_QUERY)
        self.assertEqual(PET20_QUERY.count(';'),1)


if __name__ == '__main__': unittest.main()
