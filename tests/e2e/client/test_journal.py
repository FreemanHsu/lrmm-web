import unittest
from .journal import rearranged,contents,group_name


class TestJournal(unittest.TestCase):
    def test_move(self):
        bag=[dict(id='A',kind=4,qty=7,slot=2,bound=True),dict(id='B',kind=4,qty=1,slot=4)]
        self.assertEqual(contents(bag),{(4,True):7,(4,False):1})
        moved=rearranged(bag,'A',79)
        self.assertEqual(moved['A'],dict(bag[0],slot=79))
        self.assertEqual(moved['B'],bag[1])
        self.assertEqual(rearranged(bag,'B',2),dict(A=dict(bag[0],slot=4),B=dict(bag[1],slot=2)))
        for dest in (2,-1,80):
            with self.assertRaises(AssertionError):
                rearranged(bag,'A',dest)

    def test_name(self):
        self.assertEqual(group_name('journal1'),'journal1')
        for bad in ('natural','journal0','journal01','journal1/'):
            with self.assertRaises(ValueError):
                group_name(bad)
