import unittest
from .impact import verify_streams


class StreamTests(unittest.TestCase):
    def test_exact_detach(self):
        slow=dict(phase='slow',service=dict(overflow=3),fail=3,
                  errors={'social/view/INVALID_PHASE':3},
                  counts=dict(slow_detached=3,resynced=4,disconnect=4))
        other=dict(phase='move',service=dict(overflow=0),counts={})
        data=dict(phases=[slow,other])
        stats=dict(overflow=3)
        verify_streams(data,stats)
        for obj,key,value in [(stats,'overflow',4),(slow,'fail',2),
                              (slow,'errors',{'game/INVALID_PHASE':3}),
                              (slow['counts'],'resynced',3),(other['service'],'overflow',1)]:
            before=obj[key]
            obj[key]=value
            with self.assertRaises(AssertionError):
                verify_streams(data,stats)
            obj[key]=before
