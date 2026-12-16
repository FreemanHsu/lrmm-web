"""Synthetic counterexamples for the offline 8AI comparison."""
import _paths
from copy import deepcopy
import unittest

from review_client_saves import Mismatch
from review_pet_self_pair import verify_samples, verify_broadcast, verify_mp


class SelfPair(unittest.TestCase):
    def test_one_observation_and_no_delayed_restart(self):
        row = dict(observer=True,resource=278,level=35,frames=85,ticks=list(range(58)),
                   first=0,poses=list(range(17)),effects=[dict(resource='ef190',steps=list(range(29)))])
        samples = [dict(tag=tag,rows=[] if tag=='prior' else [deepcopy(row)])
                   for tag in ('prior','after','late')]
        verify_samples(samples,True)
        for field,value in (('observer',False),('poses',[0]),('level',30),
                            ('ticks',[0]*58),('effects',[dict(resource='ef190',steps=[0])])):
            bad = deepcopy(samples)
            for item in bad[1:]:
                item['rows'][0][field] = value
            with self.assertRaises(Mismatch):
                verify_samples(bad,True)
        for i in range(3):
            bad = deepcopy(samples)
            bad[i]['rows'].append(row)
            with self.assertRaises(Mismatch):
                verify_samples(bad,True)

    def test_self_broadcast_rejects_recycled_actor_or_owner(self):
        hero = dict(key='3:12',kind=3,entry_generation=2)
        pet = dict(key='1:12',kind=1,entry_generation=4,owner_entry_generation=2)
        world = dict(player=dict(entity_id=13),entities={e['key']:e for e in (hero,pet)})
        evt = dict(type='skill_broadcast',id=311,epoch=195,entry_generation=9,skill=18,level=3,
                   raw_result=1,source='1:12',source_kind=1,source_id=12,source_entry_generation=4,
                   target='1:12',target_kind=1,target_id=12,target_entry_generation=4)
        seen = [dict(type='entity',epoch=195,id=i,entity=e) for i,e in enumerate((hero,pet),299)]
        verify_broadcast([*seen,evt],world,12,4)
        for e in (hero,pet):
            old = dict(type='entity',epoch=195,id=250,entity=dict(e,entry_generation=1))
            with self.assertRaises(Mismatch):
                verify_broadcast([old,*seen,evt],world,12,4)
        for key,value in (('target_kind',0),('source_entry_generation',1),('source_id',13),
                          ('target','3:12'),('raw_result',0),('skill',7)):
            with self.assertRaises(Mismatch):
                verify_broadcast([*seen,dict(evt,**{key:value})],world,12,4)
        with self.assertRaises(Mismatch):
            verify_broadcast([*seen,evt,evt],world,12,4)

    def test_elapsed_time_and_full_final_mp_do_not_establish_a_debit(self):
        pet = dict(resource=278,level=35,slot=1,storage=0,generation=2,variant=0,
                   stats=[0]*10+[634,66,634,66],synergy=0,stats_current=True)
        timeline = []
        for i,mp in zip((406,412,413,415,416,417,418,419),(50,53,56,56,59,62,65,66)):
            row = deepcopy(pet)
            row['stats'][11] = mp
            timeline.append(dict(id=i,type='owner_pets',pets={'0:1':row}))
        verify_mp(timeline,pet)
        for i,key,value in ((0,'stats',pet['stats']),(1,'generation',3),(2,'slot',0),
                            (3,'stats_current',False),(5,'resource',208),(7,'level',36)):
            bad = deepcopy(timeline)
            bad[i]['pets']['0:1'][key] = value
            with self.assertRaises(Mismatch):
                verify_mp(bad,pet)
        with self.assertRaises(Mismatch):
            verify_mp(timeline[1:],pet)
