"""Synthetic variations on the 10al evidence. No account files required."""
import _paths
from copy import deepcopy
import unittest

from review_client_saves import Mismatch
from review_guild_store_round_trip import delta, journal, store_calls
from test_guild_store_item import KEY,world


class Review(unittest.TestCase):
    def setUp(self):
        self.world = dict(world(),player=dict(gold=111,name='East',guild=dict(id=7,name='Pines')))
        self.record = dict(key=KEY,before=dict(inventory=world()['inventory'],gold=111),cell=0,
            legs=[dict(login=n,epoch=n,entry=4,pocket=True,listing=True,hold=False,verified=n+3)
                  for n in (1931,1937)])
        self.reads = [dict(epoch=1928+3*i,entry=4,slot=2,owner='East',guild=7,name='Pines',
                           status='released_request',counts=c)
                      for i,c in enumerate(([0,0],None,[0,1],None,[0,0]))]

    def test_complete_and_interrupted(self):
        journal(self.record,self.reads,self.world)
        for fields in (dict(pocket=False,verified=None),dict(listing=False,verified=None),
                       dict(verified=1931),dict(verified=1935),dict(epoch=1932),dict(entry=5)):
            rec = deepcopy(self.record)
            rec['legs'][0].update(fields)
            with self.assertRaises((ValueError,Mismatch)):
                journal(rec,self.reads,self.world)

    def test_no_drift_or_borrowed_release(self):
        for fields in (dict(owner='West'),dict(status='received'),dict(counts=[0,0]),dict(slot=1)):
            reads = deepcopy(self.reads)
            reads[2].update(fields)
            # An unclosed lease already violates the on-disk schema.
            with self.assertRaises(ValueError if 'status' in fields else Mismatch):
                journal(self.record,reads,self.world)
        self.world['player']['gold'] += 1
        with self.assertRaises(Mismatch):
            journal(self.record,self.reads,self.world)

    def test_only_original_85_during_the_request(self):
        e = dict(type='inventory_delta',epoch=1931,id=119,slot=21,bridge_ms=1500,
                 before=world()['inventory']['pocket']['21'],item=world(9)['inventory']['pocket']['21'])
        delta(e,1931,1,2,world(),world(9))
        for wrong in (dict(epoch=1937),dict(slot=0),dict(bridge_ms=2001),dict(id=118),
                      dict(item=e['before']),dict(before=e['item'])):
            with self.assertRaises(Mismatch):
                delta(dict(e,**wrong),1931,1,2,world(),world(9))

    def test_one_cancelled_preview_and_one_confirmation(self):
        rows = []
        def event(kind,**fields):
            rows.append(dict(kind=kind,mono=len(rows)+1,seat='A',**fields))
        for i,path in enumerate(['login','characters/select','guild/members']+['guild/store']*3+['logout']):
            event('request',path='api/'+path)
            event('response',path='api/'+path,status=200)
            if 3<=i<=5:
                event('review' if i<5 else 'received',epoch=1931,initial=10,expected=9)
            if i==5:
                event('audit',tag='result')
        store_calls(rows,'deposit',1931)
        for idx in (3,6,8,11,14):
            with self.assertRaises(Mismatch):
                store_calls(rows[:idx]+rows[idx+1:],'deposit',1931)
        with self.assertRaises(Mismatch):
            store_calls(rows+[rows[12]],'deposit',1931)
        with self.assertRaises(Mismatch):
            store_calls(rows,'withdraw',1937)
