"""Exact current-data gate; synthetic rows are not a current DB observation."""
import _paths
from copy import deepcopy
import sys
import unittest
sys.path.insert(0, str(_paths.ROOT / 'tools'))
from check_area_heal_configuration import EXPECTED, DAMAGE_EXPECTED, QUERY, DAMAGE_QUERY, classify, family_spec, PET_ACTIVE_QUERY, PET_ACTIVE_EXPECTED, PET19_QUERY, PET19_EXPECTED, PET20_QUERY, PET20_EXPECTED, PET_DEBUFF_QUERY, PET_DEBUFF_EXPECTED


class AreaHealConfigurationTests(unittest.TestCase):
    def test_pet19_exact_current_candidate_and_all_fields_required(self):
        self.assertTrue(classify(PET19_EXPECTED,'pet19'))
        self.assertFalse(classify(PET_ACTIVE_EXPECTED,'pet19'))
        self.assertFalse(classify(PET19_EXPECTED+PET19_EXPECTED,'pet19'))
        for j,v in enumerate(PET19_EXPECTED[0]):
            for wrong in (v+1,True,None):
                bad=deepcopy(PET19_EXPECTED);bad[0][j]=wrong
                self.assertFalse(classify(bad,'pet19'))
        for text in ('d.skill_index=19','d.level=7','m.type=543','E781ABE79083E69CAF'):
            self.assertIn(text,PET19_QUERY)

    def test_active_pet_level7_exact_cost_duration_cooldown_and_identity(self):
        self.assertTrue(classify(PET_ACTIVE_EXPECTED,'pet-active'))
        self.assertFalse(classify(PET_DEBUFF_EXPECTED,'pet-active'))
        self.assertFalse(classify(PET_ACTIVE_EXPECTED,'pet-debuff'))
        for i,row in enumerate(PET_ACTIVE_EXPECTED):
            for j,v in enumerate(row):
                bad=deepcopy(PET_ACTIVE_EXPECTED);bad[i][j]=v+1
                self.assertFalse(classify(bad,'pet-active'))
        for token in ('d.level=7','THEN 2035','THEN 2034'):
            self.assertIn(token,PET_ACTIVE_QUERY)
        self.assertEqual(PET_ACTIVE_EXPECTED[0][7],5500)
        self.assertEqual(PET_ACTIVE_EXPECTED[1][7],5000)

    def test_two_fixed_pet_debuff_rows_and_species_required(self):
        self.assertTrue(classify(PET_DEBUFF_EXPECTED,'pet-debuff'))
        for i,row in enumerate(PET_DEBUFF_EXPECTED):
            for j,value in enumerate(row):
                for wrong in (value+1, True, None):
                    bad=deepcopy(PET_DEBUFF_EXPECTED);bad[i][j]=wrong
                    self.assertFalse(classify(bad,'pet-debuff'))
        for bad in ([],PET_DEBUFF_EXPECTED[:1],PET_DEBUFF_EXPECTED[::-1],PET20_EXPECTED):
            self.assertFalse(classify(bad,'pet-debuff'))
        for token in ('d.skill_index IN (15,21)','d.level=3','THEN 327','THEN 341','ORDER BY d.skill_index','LIMIT 3'):
            self.assertIn(token,PET_DEBUFF_QUERY)
        self.assertEqual(PET_DEBUFF_QUERY.count(';'),1)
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
