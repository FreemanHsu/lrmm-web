import _paths
import io
import unittest
from unittest.mock import patch
import check_first_skill_configuration as d

class FirstSkillConfigurationTests(unittest.TestCase):
 def test_fixed_single_profile_preserves_observed_costs(self):
  self.assertEqual(d.parse_rows([[1,0,3000,0]])['learning_gold'],3000)
  self.assertEqual(d.parse_rows([[1,3,4200000000,65535]])['learning_sp'],65535)
  for bad in ([],[[1,0,1,0]]*2,[[2,0,1,0]],[[1,0,None,0]],[[1,0,True,0]],[[1,0,-1,0]],[[1,256,1,0]],[[1,0,1,65536]],[[1,0,4200000001,0]]):
   with self.assertRaises(ValueError):d.parse_rows(bad)
 def test_digest_and_fixed_query_cannot_execute(self):
  self.assertEqual(d.QUERY.count(';'),1)
  self.assertIn('WHERE skillIndex=1 LIMIT 2;',d.QUERY)
  with patch.object(d,'run',side_effect=AssertionError('no execution')),patch('sys.stdout',io.StringIO()) as out:
   self.assertEqual(d.main(['--print-source-digest']),0)
   self.assertRegex(out.getvalue().strip(),r'^[0-9a-f]{64}$')
   self.assertEqual(d.main(['--print-source-digest','--execute-fixed-query']),1)
