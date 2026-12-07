"""Fixed configuration parser/transport checks, synthetic and offline only."""
import _paths
import copy
import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import check_skill_allocation_configuration as driver


def rows():
    return ([[4120,i,2,0] for i in range(1,32)]
            +[[4121,i,l,5*l] for i in range(1,32) for l in (1,2)]+[[4122,31,62,0]])


class SkillConfigurationTests(unittest.TestCase):
    def test_complete_unordered_profiles_and_raw_rows(self):
        result=driver.parse_rows(list(reversed(rows())))
        self.assertEqual(len(result['supported_profiles']),31)
        self.assertEqual(result['supported_profiles']['6'],dict(skill=6,max_level=2,thresholds=[5,10]))
        self.assertEqual(result['unavailable_profiles'],{})
        self.assertEqual(len(result['thresholds']),62)

    def test_bad_profile_retained_not_silently_enabled(self):
        r=rows();r[0][2]=10;r[1][2]=3;r[35][3]=65536;r[37][3]=30
        v=driver.parse_rows(r)
        self.assertEqual(v['unavailable_profiles']['1'],'max_level_outside_supported_range')
        self.assertEqual(v['unavailable_profiles']['2'],'missing_threshold')
        self.assertEqual(v['unavailable_profiles']['3'],'threshold_outside_u16')
        self.assertEqual(v['unavailable_profiles']['4'],'thresholds_not_nondecreasing')
        self.assertEqual(v['thresholds'][4]['required_sp'],65536)

    def test_omitted_duplicate_null_counts_and_identity_fail(self):
        for change in (lambda r:r.pop(0),lambda r:r.pop(31),lambda r:r.append(r[0]),
                       lambda r:r[-1].__setitem__(1,30),lambda r:r[0].__setitem__(3,1),
                       lambda r:r[0].__setitem__(0,99),lambda r:r[0].__setitem__(1,0)):
            r=rows();change(r)
            with self.assertRaises(ValueError):driver.parse_rows(r)
        for bad in (None,True,-1,2**32,'2',2.0):
            r=rows();r[31][3]=bad
            with self.assertRaises(ValueError):driver.parse_rows(r)

    def test_fixed_select_only_and_digest_no_execution(self):
        q=driver.QUERY.lower()
        for token in ('update ','delete ','insert ','drop ','alter ','gamedata','password'):
            self.assertNotIn(token,q)
        self.assertIn('limit 311',q);self.assertIn('limit 32',q)
        with patch.object(driver,'run',side_effect=AssertionError('execute')),patch('sys.stdout',io.StringIO()) as out:
            self.assertEqual(driver.main(['--print-source-digest']),0)
            self.assertRegex(out.getvalue().strip(),r'^[0-9a-f]{64}$')
            self.assertEqual(driver.main(['--print-source-digest','--execute-fixed-query']),1)

    def test_existing_bounded_adapter_only_passes_fixed_query_in_stdin(self):
        credentials={k:'synthetic_'+k for k in ('system_user','system_password','db_user','db_password')}
        reply=dict(read_only=True,console_logged_out=True,npc_columns=[],tabular_rows=rows())
        calls=[]
        def run(argv,**kw):
            calls.append((argv,kw))
            self.assertIn(repr(driver.QUERY),kw['input'])
            self.assertTrue(all(v not in ' '.join(argv) for v in credentials.values()))
            return SimpleNamespace(returncode=0,stdout=json.dumps(reply))
        with patch.object(driver.subprocess,'run',side_effect=run):
            self.assertEqual(len(driver.run_console(credentials)['supported_profiles']),31)
        self.assertEqual(len(calls),1)
        self.assertEqual(calls[0][1]['timeout'],50)


if __name__=='__main__':unittest.main()
