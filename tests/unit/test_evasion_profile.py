import _paths
import hashlib
import json
import unittest
from evasion_profile import profile, EVIDENCE_SHA256


class EvasionProfileTests(unittest.TestCase):
    def test_profile_matches_fixed_actual_configuration(self):
        raw=(_paths.ROOT/'docs/evidence/t442-evasion-configuration-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),EVIDENCE_SHA256)
        report=json.loads(raw);self.assertEqual(report['status'],'configuration_observed')
        data=report['configuration']['skill_data'];prop=report['configuration']['skill_property']
        self.assertEqual((prop['targetClass'],prop['pkTargetClass'],prop['targetRangeClass'],prop['positiveEffect'],prop['effectingStat']),
                         ('t1110000','t1110000',0,1,0))
        self.assertEqual(profile(),dict(skill=data['skill_index'],level=data['level'],target='self',
            mp_cost=data['consumedMp'],effect=prop['effectIndex'],cooldown_ms=data['coolTime'],duration_ms=data['continuityTime']))
        result=profile();result['mp_cost']=0;self.assertEqual(profile()['mp_cost'],7)


if __name__=='__main__':unittest.main()
