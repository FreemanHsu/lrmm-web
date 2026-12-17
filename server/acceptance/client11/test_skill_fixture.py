from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from . import fixture as f


class SkillFixture(unittest.TestCase):
    def test_scoped_edition(self):
        site=SimpleNamespace(root=f.ROOT, profile=f.ROOT/'mock', system_id='222')
        standard=f.render(site,False)
        skills=f.render(site,False,skills=True)
        self.assertIn('421, 6253, 6245',standard)
        self.assertNotIn('421, 6253, 6245',skills)
        self.assertEqual(skills.count('1911, 6286, 6300'),1)
        self.assertEqual(skills.count('Map: "094"'),3)
        self.assertNotIn('i<78',skills)
        self.assertEqual(len(skills.splitlines()),len(standard.splitlines()))
        self.assertIn("system_identifier::text FROM pg_control_system())='222'",skills)
        for perf,storage in [(True,False),(False,True)]:
            with self.assertRaises(AssertionError):
                f.render(site,perf,storage=storage,skills=True)

    def test_implicit_use_denied(self):
        site=Mock()
        for name,skills in [('high9',False),('high1',True),('high7',True)]:
            with self.assertRaises(AssertionError):
                f.high_accounts(site,name,skills=skills)
        site.players.assert_not_called()
