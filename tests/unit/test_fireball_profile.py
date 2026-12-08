"""Enabled target profile is tied to the observed current fixed query."""
import _paths
import hashlib
import json
from pathlib import Path
import unittest
from fireball_profiles import CONFIGURATION_EVIDENCE,CONFIGURATION_SHA256,profile

class FireballProfileTests(unittest.TestCase):
    def test_current_observation_and_original_masks_are_pinned(self):
        raw=(Path(__file__).resolve().parents[2]/CONFIGURATION_EVIDENCE).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),CONFIGURATION_SHA256)
        report=json.loads(raw)
        self.assertTrue(report['complete']);self.assertTrue(report['console_logged_out'])
        row,=[row for row in report['rows'] if row[:2]==[8,5]]
        self.assertEqual(row,[8,5,65,8,0,65,0,3500,8,0,0,0,10,5,8,1,8,1,1,1])
        self.assertEqual(profile(),dict(skill=row[0],level=row[1],target='monster',mp_cost=row[2],max_distance=row[3],cooldown_ms=row[7]))
        p=profile();p['mp_cost']=0;self.assertEqual(profile()['mp_cost'],65)

if __name__=='__main__':unittest.main()
