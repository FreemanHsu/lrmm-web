import _paths
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import settings
class SettingsTests(unittest.TestCase):
 def test_account_from_local_config(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'config.json';p.write_text(json.dumps(dict(version=1.707,account='fixture',password='test-only',character='fixture')))
   with patch.object(settings,'CONFIG',p):self.assertEqual(settings.account(),(1.707,b'fixture',b'test-only','fixture'))
 def test_missing_and_invalid_config_do_not_disclose_values(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'missing'
   with patch.object(settings,'CONFIG',p):
    with self.assertRaisesRegex(ValueError,'Missing config'):settings.account()
    p.write_text(json.dumps(dict(version=1.707,account='x',password='private-value'*20,character='x')))
    with self.assertRaisesRegex(ValueError,'^Invalid account configuration$'):settings.account()
