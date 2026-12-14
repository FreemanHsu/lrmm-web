"""Offline audit controls. IDs, resource numbers and entity kinds are distinct."""
from collections import Counter
import unittest

import _paths
import review_tree_contacts as review
import review_tree_hints as hints
import review_trial_contacts as trials
from npc_policy import TRIAL_READS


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

    def test_new_guides_need_same_visit_and_both_sources(self):
        guides = set(hints.GUIDES)
        visits = {key: zone for key, zone, _, _ in guides}
        self.assertEqual(hints.verify_matches({}, visits, guides, guides), 3)
        for missing in guides:
            partial = guides - {missing}
            for a, b in [(partial, guides), (guides, partial)]:
                with self.assertRaises(review.Mismatch):
                    hints.verify_matches({}, visits, a, b)
        with self.assertRaises(review.Mismatch):
            hints.verify_matches(visits, visits, guides, guides)
        for rid in (262, 146):
            extra = (('A', 9), '057', rid, (100, 100))
            known = {**visits, extra[0]: '057'}
            for a, b in [(guides | {extra}, guides), (guides, guides | {extra})]:
                with self.assertRaises(review.Mismatch):
                    hints.verify_matches({}, known, a, b)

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

    def test_trial_placement_matches_reviewed_script_and_gateway(self):
        self.assertEqual(trials.placements(),TRIAL_READS)

    def test_visit_is_per_seat_and_epoch_not_snapshot_or_packet(self):
        self.entities['5:1']=dict(kind=5,id=1,key='5:1',entry_generation=2,resource=290,cell=[71,90])
        self.entities['4:1']['resource']=290
        self.rows.insert(2,dict(self.rows[1],tag='again'))
        regions,observed,sightings={},Counter(),set()
        for seat in ('A','B'):
            review.collect('mock',[dict(r,seat=seat) for r in self.rows],regions,Counter(),observed,
                           load=lambda _:self.state,contacts=TRIAL_READS,sightings=sightings)
        self.assertEqual(observed,{('057',290,(71,90)):4})
        updates=Counter({('057',290,(71,90)):5})
        sightings.add((('A',12),'057',290,(71,90)))
        regions['B',13]='060'
        rows=trials.report(TRIAL_READS,regions,observed,updates,sightings)
        self.assertEqual(rows[0],dict(map='057',resource=290,cell=(71,90),visits=2,
                                     visible_visits=2,snapshot_rows=4,entity_rows=5))
        self.assertEqual((rows[2]['visits'],rows[2]['visible_visits']),(1,0))

    def test_reject_wrong_map_cell_and_unbound_observation(self):
        key=('A',4)
        good=('057',290,(71,90))
        for bad in [('059',290,(71,90)),('057',290,(71,91)),('057',291,(71,90))]:
            with self.subTest(bad=bad),self.assertRaises(review.Mismatch):
                trials.report(TRIAL_READS,{key:bad[0]},Counter(),Counter({bad:1}),{(key,*bad)})
        for regions,sightings in [({}, {(key,*good)}),({key:'059'}, {(key,*good)}),({key:'057'},set())]:
            with self.assertRaises(review.Mismatch):
                trials.report(TRIAL_READS,regions,Counter({good:1}),Counter(),sightings)
