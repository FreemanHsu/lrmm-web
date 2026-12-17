"""Fabricated unit samples only. No acceptance output or browser access."""
import unittest
from server.acceptance.v010.play.timing import credit, distribute
from collections import Counter


def row(t=1, *, cid='1', doc=42, phase='combat', at=None, ready=True, cell='1,1',
        target='x', hp=50, version=1, click=0, windows=None):
    data = [cid, '003', cell, '1', version, target, click, '0', 0, 3, '', hp]
    return dict(t=t, doc=doc, phase=phase, at=t*1000 if at is None else at,
                sample=data if ready else None, windows=windows or {'combat':1})


class TimingTests(unittest.TestCase):
    def test_subsecond_disconnect(self):
        a,b=row(),row(t=2,hp=30)
        self.assertEqual(credit(dict(a,loss=2),dict(b,loss=3)),0)
        self.assertEqual(credit(dict(a,loss=2),dict(b,loss=2)),1)
    def test_activity(self):
        for delta in (dict(cell='2,1'),dict(click=1),dict(hp=49),dict(version=2)):
            self.assertAlmostEqual(credit(row(),row(1.9,**delta)),.9)

    def test_no_idle_credit(self):
        for delta in ({},dict(target='y',hp=45),dict(target='',hp=None),dict(hp=51)):
            self.assertEqual(credit(row(),row(2,**delta)),0)

    def test_no_gaps(self):
        for delta in (dict(doc=2),dict(ready=False),dict(phase=None),dict(cid='other'),
                      dict(at=4010),dict(at=500),dict(t=3.01)):
            self.assertEqual(credit(row(),row(**dict({'t':2,'click':1},**delta))),0)

    def test_both_clocks_and_exclusion(self):
        a = row()
        b = row(2, click=1, at=1900, windows={'combat':.3,'supply':.1})
        self.assertEqual(credit(a,b),.4)
        result = Counter()
        distribute(result,b,credit(a,b))
        self.assertAlmostEqual(result['combat'],.3)
        self.assertAlmostEqual(result['supply'],.1)
        self.assertEqual(credit(a,row(2,click=1,at=1700)),.7)
        self.assertEqual(credit(a,row(1.5,click=1,at=1900)),.5)


if __name__ == '__main__':
    unittest.main()
