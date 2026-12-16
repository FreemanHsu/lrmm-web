"""Synthetic area-heal evidence, with overlapping actor IDs and distinct kinds."""
import _paths
from copy import deepcopy
import unittest

from review_client_saves import Mismatch
from review_healing_targets import verify_rows


class HealingTargets(unittest.TestCase):
    def setUp(self):
        self.world = dict(player=dict(entity_id=9),pets={'0:1':dict(resource=208,generation=3)})
        owner = dict(kind=3,id=9,generation=0,resource=0)
        pet = dict(kind=1,id=9,generation=3,resource=208)
        self.rows = [dict(kind=t['kind'],id=9,target=t,hp_observed=True,value=81,raw_result=1)
                     for t in (pet,owner)]
        self.op = dict(target=deepcopy(owner),expected=dict(mp=70,cost=70),
                       area_observed=True,results=self.rows)

    def test_same_id_different_kind_and_distinct_center(self):
        verify_rows(self.op,self.world)
        for rows in (self.rows[:1],self.rows[::-1],self.rows+[self.rows[1]],self.rows[:1]*2):
            with self.assertRaises(Mismatch):
                verify_rows(dict(self.op,results=rows),self.world)
        with self.assertRaises(Mismatch):
            verify_rows(dict(self.op,target=self.rows[0]['target']),self.world)

    def test_identity_and_observed_result(self):
        for field in ('kind','generation','resource','id'):
            op = deepcopy(self.op)
            op['results'][0]['target'][field] += 1
            with self.subTest(field=field), self.assertRaises(Mismatch):
                verify_rows(op,self.world)
        for patch in [dict(hp_observed=False),dict(value=5),dict(raw_result=14),dict(id=8),dict(kind=1)]:
            op = deepcopy(self.op)
            op['results'][1].update(patch)
            with self.subTest(patch=patch), self.assertRaises(Mismatch):
                verify_rows(op,self.world)

    def test_area_and_mp_evidence(self):
        for patch in [dict(area_observed=False),dict(expected=dict(mp=70,cost=0))]:
            with self.assertRaises(Mismatch):
                verify_rows(dict(self.op,**patch),self.world)
