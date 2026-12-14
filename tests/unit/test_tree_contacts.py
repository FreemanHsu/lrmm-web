"""Offline audit controls. IDs, resource numbers and entity kinds are distinct."""
from collections import Counter
import unittest

import _paths
import review_tree_contacts as review


class TreeContacts(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(seat='A',kind='start'),
                   dict(seat='A',kind='audit',phase='online',epoch=12,entry=1,map='057',tag='near'),
                   dict(seat='A',kind='released')]
        self.entities={f'5:{i}':dict(kind=5,id=i,key=f'5:{i}',entry_generation=2,
                                     resource=r,cell=list(c))
                       for i,(r,c) in enumerate(review.CONTROLS.items(),262)}
        self.entities['4:1']=dict(kind=4,resource=262)
        self.motion=dict(slot=0,position_valid=True,cell=[100,106],target=[100,106])
        self.state=dict(phase='online',epoch=12,entry_generation=1,pending=None,latest=[self.motion],
                        world=dict(map='057',quests={'2':2},entities=self.entities))

    def audit(self,regions=None):
        stats,observed=Counter(),Counter()
        review.collect('mock',self.rows,regions if regions is not None else {},stats,observed,
                       load=lambda path:self.state)
        return stats,observed

    def test_resource_kind_and_instance_are_independent(self):
        stats,observed=self.audit()
        self.assertEqual((stats['monster262'],stats['npc_rows'],stats['A','same']),(1,7,1))
        self.assertFalse(observed)
        self.entities['5:1']=dict(kind=5,id=1,key='5:1',entry_generation=2,resource=262,cell=[100,100])
        self.assertEqual(self.audit()[1],{('057',262,(100,100)):1})
        self.entities['5:1']['resource']=146
        self.assertEqual(self.audit()[1],{('057',146,(100,100)):1})

    def test_nearby_does_not_require_stationary_or_full_controls(self):
        self.motion['target']=[100,105]
        stats,_=self.audit()
        self.assertEqual((stats['A','near'],stats['A','controls'],stats['A','same']),(1,1,0))
        self.motion['target']=[100,106]
        self.entities['5:262']['cell'][0]+=1
        self.assertEqual(self.audit()[0]['A','controls'],0)
        for target in ([100,117],[False,100],None):
            self.motion['target']=target
            self.assertEqual(self.audit()[0]['A','near'],0)
        self.motion['target']=[100,106]
        self.state['pending']={}
        self.assertEqual(self.audit()[0]['A','near'],0)

    def test_malformed_or_unbound_evidence_stops_review(self):
        with self.assertRaises(review.Mismatch):
            self.audit({('A',12):'017'})
        for field,value in [('id',1),('entry_generation',0),('resource',True),('cell',[256,0])]:
            with self.subTest(field=field),self.assertRaises(review.Mismatch):
                review.npc_row(dict(self.entities['5:262'],**{field:value}))
        self.state['world']['quests']={}
        with self.assertRaises(review.Mismatch):
            self.audit()
        self.rows[1]['entry']=2
        self.state['world']['quests']={'2':2}
        with self.assertRaises(review.Mismatch):
            self.audit()
