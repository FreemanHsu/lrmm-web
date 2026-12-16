"""Synthetic companion checks, without game records or network access."""
import _paths
from copy import deepcopy
import unittest

from review_client_saves import Mismatch
from review_pet_ally_pair import verify_view
from review_pet_shield_pair import verify_counts


class AllyView(unittest.TestCase):
    def setUp(self):
        self.pair = dict(hero=3, caster=2, target=1, remote_source=9, remote_target=10)
        hero = dict(name='Owner', type=0, entity_id=12, cell=[73,78])
        watcher = dict(name='Guest', type=1, entity_id=13, cell=[73,78])
        self.remote = {'3:12':dict(hero,entry_generation=3)}
        self.pets = {}
        for slot,resource,level,generation in ((1,278,35,9),(0,269,30,10)):
            self.remote[f'{slot}:12'] = dict(resource=resource,level=level,entry_generation=generation,
                 status=0,owner_entry_generation=3,cell=[73,78])
            self.pets[f'0:{slot}'] = dict(resource=resource,level=level,generation=slot+1,
                 variant=0,hp=10,stats_current=True)
        self.a = dict(world=dict(map='057',player=hero,entities={'3:13':deepcopy(watcher)},pets=self.pets))
        self.d = dict(world=dict(map='057',player=watcher,entities=self.remote))

    def test_actor_and_recipient_bound_to_both_views(self):
        verify_view(self.a,self.d,self.pair)
        for slot in (0,1):
            for data,key,value in (
                    (self.remote[f'{slot}:12'],'entry_generation',20),
                    (self.remote[f'{slot}:12'],'owner_entry_generation',30),
                    (self.remote[f'{slot}:12'],'cell',[72,78]),
                    (self.remote[f'{slot}:12'],'status',1),
                    (self.pets[f'0:{slot}'],'generation',8),
                    (self.pets[f'0:{slot}'],'resource',999),
                    (self.pets[f'0:{slot}'],'level',1),
                    (self.pets[f'0:{slot}'],'hp',0),
                    (self.pets[f'0:{slot}'],'stats_current',False)):
                with self.subTest(slot=slot,field=key):
                    old = data[key]
                    data[key] = value
                    with self.assertRaises(Mismatch):
                        verify_view(self.a,self.d,self.pair)
                    data[key] = old

    def test_cancel_and_observer_accept_no_new_packets(self):
        baseline = {'zone:send:152':1,'zone:receive:153':1}
        before = dict(packet_counts=baseline)
        verify_counts(before,deepcopy(before),cast=False)
        for code in ('send:152','receive:153','receive:154','receive:69','receive:189'):
            after = deepcopy(before)
            key = 'zone:'+code
            after['packet_counts'][key] = baseline.get(key,0)+1
            with self.subTest(code=code), self.assertRaises(Mismatch):
                verify_counts(before,after,cast=False)
