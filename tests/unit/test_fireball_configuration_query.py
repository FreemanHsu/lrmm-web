"""Finite exact fixed-row query; no network."""
import importlib.util
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_fireball_configuration as check
class FireballConfiguration(unittest.TestCase):
    def test_exact_and_drift(self):
        self.assertTrue(check.classify([check.EXPECTED.copy()]))
        for i in range(20):
            row=check.EXPECTED.copy();row[i]+=1
            self.assertFalse(check.classify([row]))
        self.assertFalse(check.classify([check.EXPECTED,check.EXPECTED]))
        self.assertFalse(check.classify([]))
        row=check.EXPECTED.copy();row[-1]=True
        self.assertFalse(check.classify([row]))
    def test_query_is_fixed_and_bounded(self):
        self.assertTrue(check.QUERY.startswith('SELECT '))
        self.assertTrue(check.QUERY.endswith('WHERE d.skill_index=8 AND d.level=5 LIMIT 2;'))
        for mask in ('t0000001','t0001111'):
            self.assertIn("CAST('"+mask+"' AS BINARY)",check.QUERY)
        self.assertIn('pc.skillIndex=8',check.QUERY)
        self.assertIn('COALESCE(p.maxLevel,-1)',check.QUERY)
if __name__=='__main__':unittest.main()
