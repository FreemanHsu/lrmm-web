import _paths
import unittest
import check_learning_family_configuration as tool

class LearningFamilyConfigurationTests(unittest.TestCase):
    def test_existing_default_and_target_are_distinct_exact_families(self):
        old=[[1,0,3000,0],[2,0,5000,0],[3,0,4000,0],[7,0,4000,0]]
        self.assertEqual(set(tool.rows_by_skill(old)),{'1','2','3','7'})
        new=[[4,0,30000,0],[8,0,6000,0]]
        self.assertEqual(set(tool.rows_by_skill(new,family='target')),{'4','8'})
        with self.assertRaises(ValueError):tool.rows_by_skill(new)
        with self.assertRaises(ValueError):tool.rows_by_skill(old,family='target')
        self.assertIn('LIMIT 3;',tool.TARGET_QUERY)
        self.assertIn('LIMIT 5;',tool.QUERY)
    def test_missing_duplicate_extra_null_and_wrong_numeric_types_refused(self):
        base=[[4,0,30000,0],[8,0,6000,0]]
        bad=[[],base[:1],base+[base[0]], [base[0],base[0]],[[4,0,30000],[8,0,6000,0]]]
        for value in (False,0.0,'0',None):bad.append([[4,value,30000,0],base[1]])
        for rows in bad:
            with self.subTest(rows=rows),self.assertRaises(ValueError):tool.rows_by_skill(rows,family='target')
        with self.assertRaises(ValueError):tool.rows_by_skill(base,family='arbitrary')
    def test_observation_preserves_nonzero_prerequisite_without_authorizing_it(self):
        row=tool.rows_by_skill([[4,9,30000,2],[8,0,6000,0]],family='target')['4']
        self.assertEqual((row['rquireUpdateType'],row['learningSP']),(9,2))

if __name__=='__main__':unittest.main()
