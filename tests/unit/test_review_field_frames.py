"""Map switches and browser login boundaries for the passive frame observer."""
import unittest

import _paths
from review_field_frames import summarize


def batch(i, mode, t, delta, visible=True):
    sync=mode=='sync'
    field=dict(map=None if sync else '050', epoch=i if sync else 5, entry=4,
               visible=visible, mode=mode, bars=None if sync else '===', open=not sync)
    return dict(kind='sample', series=i, field=field, stamp=1000+t+16,
                intervals=[delta,16], **{'from':t, 'to':t+16})


class FieldFrames(unittest.TestCase):
    def test_switch_and_buffer_split(self):
        rows=[batch(1,'walk',0,None),batch(2,'sync',100,84),batch(3,'walk',400,284),
              batch(4,'walk',436,20)]
        trans,counts,spans=summarize(rows)
        self.assertEqual(trans,[('050',5,4,300)])
        self.assertEqual(counts[('050',5,4,'===')],6)
        self.assertEqual(spans[('050',5,4,'walk')],(4,[16,20,20]))
        rows.insert(1,dict(kind='timing',path='api/login',stamp=1230))
        self.assertEqual(summarize(rows)[0],[])

    def test_incomplete_or_invisible(self):
        rows=[batch(1,'walk',0,None),batch(2,'sync',100,84,False),batch(3,'walk',400,284)]
        self.assertEqual(summarize(rows)[0],[])
        for broken in ([],rows[1:],rows[::2],[rows[0],batch(2,'walk',35,20)]):
            with self.assertRaises(ValueError):
                summarize(broken)
