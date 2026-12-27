from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from . import fixture as f


class SkillFixture(unittest.TestCase):
    def test_port_guards(self):
        current = (f.ROOT/'server/acceptance/s8b/main.go').read_bytes()
        prior = current.replace(b'55447', b'55437').replace(b'maps.Cell{180, 105}', b'maps.Cell{191, 128}')
        self.assertEqual(f._template(prior), prior.decode())
        self.assertEqual(f._template(current), current.decode())
        for bad in (current.replace(b'55447', b'55437', 1),
                    current.replace(b'55447', b'55448'),
                    current.replace(b'180, 105', b'180, 106'),
                    current.replace(b'180, 105', b'191, 128'),
                    current.replace(b'current_schema()', b'other_schema()')):
            with self.assertRaises(AssertionError):
                f._template(bad)
        site = SimpleNamespace(root=f.ROOT, profile=f.ROOT/'mock', system_id='222')
        for mode in ({'skills': True}, {'storage': True}, {}, {'performance': True}):
            with self.subTest(mode=mode):
                rendered = f.render(site, **({'performance': False} | mode))
                self.assertIn('"candidate")', rendered)
                self.assertEqual(rendered.count('55437'), 4)
                self.assertNotIn('55447', rendered)
                if not mode.get('performance'):
                    self.assertIn('maps.Cell{180, 105}', rendered)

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
