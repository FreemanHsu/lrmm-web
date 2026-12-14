"""Synthetic first-sighting/re-entry checks for the 8AH audit. No local archives."""
import _paths
import unittest

from review_client_saves import Mismatch
from review_evasion_pair import observer


class RemoteEvasion(unittest.TestCase):
    def setUp(self):
        self.world = dict(player=dict(entity_id=7),entities={'3:8':dict(kind=3,entry_generation=6)})
        self.raw = dict(id=30,skill=1,level=2,raw_result=1,source_kind=3,source_id=8,target_kind=3,target_id=8)
        self.binding = dict(source='3:8',target='3:8',source_entry_generation=6,target_entry_generation=6)
        self.entry = dict(type='entity',id=24,entity=dict(key='3:8',entry_generation=6))
        self.old = dict(type='entity',id=4,entity=dict(key='3:8',entry_generation=1))
        self.left = dict(type='entity_removed',id=18,key='3:8')

    def test_first_sighting_requires_both_ends(self):
        event = dict(self.raw,**self.binding)
        observer(self.world,8,[self.entry],event,True)
        for key in self.binding:
            with self.subTest(key=key), self.assertRaises(Mismatch):
                observer(self.world,8,[self.entry],dict(event,**{key:None}),True)
        for field in ('skill','level','raw_result','source_id','target_kind','id'):
            with self.subTest(field=field), self.assertRaises(Mismatch):
                observer(self.world,8,[self.entry],dict(event,**{field:0}),True)

    def test_recycled_handle_must_have_departed_and_cannot_borrow_new_binding(self):
        history = [self.old,self.left,self.entry]
        observer(self.world,8,history,self.raw,False)
        for key,value in self.binding.items():
            with self.subTest(key=key), self.assertRaises(Mismatch):
                observer(self.world,8,history,dict(self.raw,**{key:value}),False)
        for partial in (history[1:],history[:2],[self.old,self.entry]):
            with self.assertRaises(Mismatch):
                observer(self.world,8,partial,self.raw,False)
