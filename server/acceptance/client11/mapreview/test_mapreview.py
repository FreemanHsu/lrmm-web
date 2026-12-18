"""Synthetic region geometry only. No package, browser or network."""
from base64 import b64encode
from unittest import TestCase

from .main import overlap, compare


def rect(lo, hi, label=3):
    return dict(xmin=lo,xmax=hi,ymin=1,ymax=2,label=label)


class Model(TestCase):
    def test_inclusive_edges(self):
        self.assertTrue(overlap(rect(9,11),rect(11,13)))
        self.assertFalse(overlap(rect(9,11),rect(12,13)))
        self.assertFalse(overlap(rect(9,11),rect(11,13)|dict(ymin=3,ymax=5)))

    def test_derive_and_clear(self):
        world = dict(width=256,height=256,flags_b64=b64encode(bytes(65536)),
                     metadata_b64=b64encode(bytes(131072)),region_metadata=dict(static_label=0))
        desc,record=compare(world,3,[rect(9,11),rect(11,13),rect(10,13,4)])
        self.assertEqual(desc,'3/2')
        self.assertEqual(record['max_delta'],[2,4,2,0])
        start,one,two,reverse,restored,attribute,cleared=record['snapshots']
        self.assertEqual(start,restored)
        self.assertEqual(one,reverse)
        self.assertEqual(len({start,one,two,attribute,cleared}),5)
