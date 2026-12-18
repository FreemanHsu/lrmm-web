from unittest import TestCase
from .checks import selection, keys, single, trace


class Checks(TestCase):
    def test_identity(self):
        selection(dict(list='b',selected=['b'],multiple=False),'b')
        with self.assertRaises(AssertionError):
            selection(dict(list='b',selected=['a','b'],multiple=False),'b')

    def test_slots(self):
        rows=[[k,'quick-'+k,str(i+1)+' x'] for i,k in enumerate(['fireball',*'abcdefgh'])]
        keys(rows)
        rows[1][1]='quick-fireball'
        with self.assertRaises(AssertionError):
            keys(rows)

    def test_dispatch(self):
        before=dict(a=1,b=2,c=3)
        commands=[['pet_move','b']]
        single(before,dict(before,b=4),'b',4,commands)
        for after,sent in [(dict(before,b=4,c=5),commands),(dict(before,b=4),commands*2)]:
            with self.assertRaises(AssertionError):
                single(before,after,'b',4,sent)

    def test_restore(self):
        events=[['keydown','Digit'+str(i),False,False,''] for i in range(1,9)]
        trace(events,False)
        with self.assertRaises(AssertionError):
            trace(events,True)
        with self.assertRaises(AssertionError):
            trace(events[:-1],False)
