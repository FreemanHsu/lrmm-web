"""The clerk is simulated. Nothing in this file opens a connection."""
import _paths
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import struct
import tempfile
import unittest

from guild_store_item import StoreRoundTrip, identity, validate


def listing(slot=0, item=4370, count=1):
    return b'\xc8\x16\0\0\1'+struct.pack('<BHH',slot,item,count)


def change(count=9, slot=21, item=4370):
    return struct.pack('<BBBHH8x',0x85,slot,1,item,count)


def world(count=10):
    stack = dict(slot=21,item=4370,count=count,option=0,option_level=0,
                 duration=0,synergy=0,synergy_level=0)
    return dict(player=dict(gold=111),inventory=dict(pocket={'21':stack},equipment={}))


EMPTY = b'\xc8\x16\0\0\0'
ROWS = ((1,12,'East',True),(2,10,'West',False),(4,11,'South',True))
SCOPE = (20,1,SimpleNamespace(name='East',owner=(55,2)),'East',7,'Pines',12)
KEY = identity(SCOPE,ROWS)


class RoundTrip(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name).resolve()/'cycle.json'
        self.reload()

    def reload(self):
        self.cycle = StoreRoundTrip(self.path)

    def begin(self):
        return self.cycle.begin('deposit',KEY,18,20,1,world(),EMPTY)

    def deposit(self):
        ticket = self.begin()
        self.assertEqual(self.cycle.observe(ticket,KEY,20,1,change(),world(9)),'partial')
        self.assertEqual(self.cycle.observe(ticket,KEY,20,1,listing(),world(9)),'relogin')
        return ticket

    def test_separate_logins_both_orders_and_no_second_cycle(self):
        ticket = self.deposit()
        for login in (18,19,20,True,21.0):
            with self.assertRaises(ValueError):
                self.cycle.verify(KEY,login,world(9),listing())
        self.reload()
        with self.assertRaises(ValueError):
            self.cycle.begin('withdraw',KEY,21,21,1,world(9),listing())
        self.assertEqual(self.cycle.verify(KEY,21,world(9),listing()),'stored')
        self.reload()
        current = self.cycle.begin('withdraw',KEY,22,23,2,world(9),listing())
        with self.assertRaises(ValueError):
            self.cycle.observe(ticket,KEY,20,1,change(),world(9))
        self.assertEqual(self.cycle.observe(current,KEY,23,2,EMPTY,world(9)),'partial')
        self.assertEqual(self.cycle.observe(current,KEY,23,2,change(10),world()),'relogin')
        self.cycle.interrupt()
        self.assertEqual(self.cycle.verify(KEY,24,world(),EMPTY),'returned')
        self.reload()
        self.assertEqual(self.cycle.status,'returned')
        with self.assertRaises(ValueError):
            self.cycle.begin('deposit',KEY,25,25,1,world(),EMPTY)

    def test_last_cell_and_listing_first(self):
        t = self.begin()
        self.assertEqual(self.cycle.observe(t,KEY,20,1,listing(19),world()),'partial')
        self.assertEqual(self.cycle.observe(t,KEY,20,1,change(),world(9)),'relogin')
        self.assertEqual(self.cycle.verify(KEY,21,world(9),listing(19)),'stored')

    def test_only_leader_and_exact_isolated_roster(self):
        self.assertEqual(identity(SCOPE,ROWS[::-1]),KEY)
        for scope,rows in [(SCOPE[:-1]+(11,),ROWS),(SCOPE,ROWS[1:]),
                           (SCOPE,((1,12,'East',False),*ROWS[1:]))]:
            with self.assertRaises(ValueError):
                identity(scope,rows)
        for key in (dict(KEY,slot=True),dict(KEY,owner='West'),dict(KEY,guild=False),
                    dict(KEY,members=[*KEY['members'][:2],[3,12,'North']]),
                    dict(KEY,members=KEY['members'][:2])):
            with self.assertRaises(ValueError):
                self.cycle.begin('deposit',key,18,20,1,world(),EMPTY)
        self.assertFalse(self.path.exists())

    def test_no_special_or_ambiguous_stacks_or_full_pocket(self):
        for count in (0,1,999,1000,True,2.0):
            with self.assertRaises(ValueError):
                self.cycle.begin('deposit',KEY,18,20,1,world(count),EMPTY)
        for field in ('duration','option','option_level','synergy','synergy_level','item'):
            w = world()
            w['inventory']['pocket']['21'][field] = 1
            with self.assertRaises(ValueError):
                self.cycle.begin('deposit',KEY,18,20,1,w,EMPTY)
        w = world()
        p = w['inventory']['pocket']
        p['0'] = dict(p['21'],slot=0)
        with self.assertRaises(ValueError):
            self.cycle.begin('deposit',KEY,18,20,1,w,EMPTY)
        p.update({str(i):dict(p['21'],slot=i,item=311) for i in range(80) if i!=21})
        with self.assertRaises(ValueError):
            self.cycle.begin('deposit',KEY,18,20,1,w,EMPTY)
        for body in (listing(),EMPTY+b'\0',b'\xc8\x16\x06\x02East\0'):
            with self.assertRaises(ValueError):
                self.cycle.begin('deposit',KEY,18,20,1,world(),body)
        self.assertEqual(self.cycle.status,'unused')

    def test_unchanged_assets_and_same_cell_before_return(self):
        self.deposit()
        self.cycle.verify(KEY,21,world(9),listing())
        for key,w,body in [(KEY,world(),listing()),(KEY,world(9),listing(1)),
                           (dict(KEY,slot=1),world(9),listing()),(KEY,world(9),EMPTY),
                           (KEY,world(9),listing(count=2)),(KEY,world(9),listing(item=311))]:
            with self.assertRaises(ValueError):
                self.cycle.begin('withdraw',key,22,22,1,w,body)
        self.assertEqual(self.cycle.status,'stored')

    def test_interruption_no_receipt_and_late_frames(self):
        t = self.begin()
        self.cycle.interrupt()
        with self.assertRaises(ValueError):
            self.cycle.observe(t,KEY,20,1,change(),world(9))
        self.assertEqual(self.cycle.status,'unknown')
        self.reload()
        self.assertEqual(self.cycle.status,'unknown')
        with self.assertRaises(ValueError):
            self.begin()

    def test_partial_cannot_upgrade_after_restart(self):
        t = self.begin()
        self.cycle.observe(t,KEY,20,1,listing(),world())
        self.reload()
        self.assertEqual(self.cycle.status,'unknown')
        with self.assertRaises(ValueError):
            self.cycle.verify(KEY,24,world(9),listing())
        with self.assertRaises(ValueError):
            self.cycle.observe(t,KEY,20,1,change(),world(9))

    def test_duplicate_or_late_error_blocks_relogin(self):
        for frame in (listing(),change(),b'\xc8\x16\x06\x02East\0'):
            self.path = self.path.with_name(self.path.name+'x')
            self.reload()
            t = self.deposit()
            with self.assertRaises(ValueError):
                self.cycle.observe(t,KEY,20,1,frame,world(9))
            self.reload()
            self.assertEqual(self.cycle.status,'unknown')

    def test_mismatched_evidence_stays_held(self):
        gear = world(9)
        gear['inventory']['equipment']['1'] = dict(gear['inventory']['pocket']['21'],slot=1,item=5917)
        for index,args in enumerate([
                (KEY,21,1,change(),world(9)),(KEY,20,True,change(),world(9)),
                (dict(KEY,guild=8),20,1,change(),world(9)),
                (KEY,20,1,change(),gear),(KEY,20,1,change(),dict(world(9),player={'gold':110})),
                (KEY,20,1,listing(),world(9)),(KEY,20,1,change(),world()),
                *[(KEY,20,1,f,world(9)) for f in (change(10),change(8),change(slot=20),
                    change(item=319),change()[:-1],change()+b'\0',b'\x85\x15\0')],
                *[(KEY,20,1,f,world()) for f in (EMPTY,listing(count=2),listing(20),
                    listing(item=311),listing()+b'\0',b'\xc8\x16\0\1\0\1\0X\0\1\0\0\0\0\0')]]):
            self.path = self.path.with_name(f'{index}.json')
            self.reload()
            t = self.begin()
            with self.assertRaises(ValueError):
                self.cycle.observe(t,*args)
            self.reload()
            self.assertEqual(self.cycle.status,'unknown')

    def test_saved_mismatch_latches_even_if_later_restored(self):
        self.deposit()
        with self.assertRaises(ValueError):
            self.cycle.verify(KEY,21,world(9),listing(1))
        self.reload()
        with self.assertRaises(ValueError):
            self.cycle.verify(KEY,22,world(9),listing())

    def test_invalid_history_and_competing_process(self):
        old = StoreRoundTrip(self.path)
        self.begin()
        with self.assertRaises(ValueError):
            old.begin('deposit',KEY,18,20,1,world(),EMPTY)
        self.assertEqual(old.status,'unknown')
        for changes in (dict(verified=21),dict(pocket=1),dict(login=21),dict(entry=False)):
            r = deepcopy(self.cycle.store.value)
            r['legs'][0].update(changes)
            with self.assertRaises(ValueError):
                validate(r)
