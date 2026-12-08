"""Fixed configuration comparison only; never opens the private console."""
import _paths
import copy
import unittest
from check_delayed_consumables_data import CANDIDATES, CONFIGURATION_FIELDS, QUERY, compare

class DelayedConfigurationTests(unittest.TestCase):
    def rows(self):
        return [[p['purchase_full22'][f]for f in CONFIGURATION_FIELDS]for p in CANDIDATES]+[[p['item'],*p['effect']]for p in CANDIDATES]
    def test_whole_family_and_effect_name_counterexample(self):
        checks=compare(self.rows());self.assertEqual(len(checks),56);self.assertTrue(all(x['matches']for x in checks))
        self.assertEqual(next(p for p in CANDIDATES if p['item']==4373)['effect'],[1,10,600])
        self.assertEqual(QUERY.count('SELECT '),2);self.assertEqual(QUERY.count('LIMIT 57'),2)
    def test_each_numeric_field_missing_duplicate_and_extra_effect_fail(self):
        good=self.rows()
        for index,row in enumerate(good):
            for field in range(1,len(row)):
                bad=copy.deepcopy(good);bad[index][field]+=1
                self.assertFalse(all(x['matches']for x in compare(bad)))
        bad=copy.deepcopy(good);bad[0]=bad[1]
        self.assertFalse(all(x['matches']for x in compare(bad)))
        for bad in (good[:-1],good+[good[-1]],[[True,*good[0][1:]],*good[1:]],[[99999,*good[0][1:]],*good[1:]]):
            with self.assertRaises(ValueError):compare(bad)

if __name__=='__main__':unittest.main()
