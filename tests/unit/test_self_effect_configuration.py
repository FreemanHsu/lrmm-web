import _paths
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from check_self_effect_configuration import compare, QUERY, KEYS, DATA, PROP, STRINGS
from skill_family_profiles import original_profile


def rows():
    result=[]
    for key in KEYS:
        c=original_profile(*key).configuration();d,p=c['skill_data'],c['skill_property']
        r=[d[k] for k in DATA]+[p[k] for k in PROP]
        for k in STRINGS:r += [len(p[k])]+list(p[k].encode())+[0]*(8-len(p[k]))
        result.append(r+[1,1])
    return result


class ConfigurationTests(unittest.TestCase):
    def test_all_rows_exact_and_single_read_query(self):
        self.assertTrue(all(r['matches'] for r in compare(rows())))
        self.assertEqual(QUERY.count(';'),1);self.assertTrue(QUERY.endswith('LIMIT 25;'))
        for token in ('UPDATE ','DELETE ','INSERT ','S_Account','S_User'):self.assertNotIn(token,QUERY)
    def test_missing_duplicate_and_nonnumeric_rejected(self):
        for value in (rows()[:-1],rows()[:-1]+[rows()[0]],[[True]+r[1:] for r in rows()]):
            with self.assertRaises(ValueError):compare(value)
    def test_drift_counts_mask_and_property_retained(self):
        for index in (2,3,4,5,6,7,9,10,11,12,15,31,32):
            r=rows();r[0][index]+=1
            self.assertFalse(compare(r)[0]['matches'])
    def test_bad_string_padding_rejected(self):
        r=rows();r[0][21]=10
        with self.assertRaises(ValueError):compare(r)

if __name__=='__main__':unittest.main()
