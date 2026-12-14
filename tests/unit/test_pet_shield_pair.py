"""Synthetic 8AB timeline. No game files, accounts or network."""
import _paths
from copy import deepcopy
import unittest

from review_client_saves import Mismatch
from review_pet_shield_pair import verify_cast


def state(epoch, event_id, player, entities, pets):
    return dict(epoch=epoch, entry_generation=4, last_event_id=event_id, phase='online',
                pending=None, packet_counts={}, world=dict(player=player, entities=entities,
                pets=pets, map='057', pets_snapshot_complete=True, inventory={}, quests={},
                skills={}, skill_points=0))


class ShieldPair(unittest.TestCase):
    def setUp(self):
        hero = dict(entity_id=7, name='Owner', type=0, cell=[73,78])
        watcher = dict(entity_id=9, name='Watcher', type=2, cell=[117,99])
        actor = dict(name='Watcher', type=2, cell=[73,76], target=[73,78], entry_generation=6)
        caster = dict(resource=278, level=35, generation=2)
        pet = dict(caster, variant=0, stats=[0]*10+[634,66,634,66])
        first = state(1868,110,hero,{'3:9':actor},{'0:1':pet})
        other = state(131,207,watcher,{'3:7':dict(hero, entry_generation=18),
            '1:7':dict(caster,owner_entry_generation=18,entry_generation=20,cell=[73,78])},{})
        self.after = deepcopy(first)
        self.after.update(last_event_id=117,packet_counts={'zone:send:152':1,'zone:receive:153':1})
        self.end = deepcopy(other)
        self.states = {('02','A','before'):first, ('02','A','end'):self.after,
                       ('02','D','bound'):other, ('02','D','end'):self.end}
        pending = dict(status='pending', request_id='sample')
        self.failed = dict(pending, epoch=1868, status='failed', caster=dict(caster,slot=1),
            target=dict(kind=3,id=7,entry_generation=4), skill=18, level=3, raw_result=0,
            result_observed=True, effect_observed=False, mp_observed=False,
            expected=dict(mp=66,cost=16,effect=5))
        pending = dict(self.failed, status='pending', result_observed=False, raw_result=None)
        self.events = [dict(type='pet_positive_operation',epoch=1868,id=i,operation=op)
                       for i,op in zip((111,113,115),(pending,deepcopy(pending),self.failed))]
        self.events.append(dict(type='skill_result', epoch=1868, id=117, skill=18,
                                caster_kind=1, target_kind=3, target_id=7, raw_result=0))
        self.rows = [dict(kind='intent',operation='cast',mono=2,seat='A')]
        for seat,tag in [('A','before'),('D','bound')]:
            self.rows.extend([dict(kind='audit',tag=tag,seat=seat,mono=1),
                              dict(kind='cast_samples',tag='final',seat=seat,mono=3,rows=[]),
                              dict(kind='audit',tag='end',seat=seat,mono=5),
                              dict(kind='cast_samples',tag='late',seat=seat,mono=4,rows=[])])

    def replay(self):
        verify_cast(self.rows,self.states,self.events)

    def test_one_reply_and_no_effect(self):
        self.replay()
        for key,value in [('status','confirmed'),('mp_observed',True),('raw_result',14),
                          ('effect_observed',True),('request_id','different')]:
            old = self.failed[key]
            self.failed[key] = value
            with self.subTest(key=key), self.assertRaises(Mismatch):
                self.replay()
            self.failed[key] = old
        self.events.append(self.events[-1])
        with self.assertRaises(Mismatch):
            self.replay()

    def test_endpoint_is_distinct_from_entry_and_last_segment(self):
        self.after['world']['entities']['3:9']['target'] = [73,76]
        with self.assertRaises(Mismatch):
            self.replay()

    def test_broadcast_or_late_visual_invalidates_silence(self):
        self.end['packet_counts']['zone:receive:154'] = 1
        with self.assertRaises(Mismatch):
            self.replay()
        self.end['packet_counts'].clear()
        self.rows[-1]['rows'].append({})
        with self.assertRaises(Mismatch):
            self.replay()

    def test_debit_without_receipt(self):
        self.after['world']['pets']['0:1']['stats'][11] -= 16
        with self.assertRaises(Mismatch):
            self.replay()

    def test_slot_reuse_before_or_after_cast(self):
        self.events[0]['operation']['caster']['generation'] += 1
        with self.assertRaises(Mismatch):
            self.replay()
        self.events[0]['operation']['caster']['generation'] -= 1
        self.end['world']['entities']['1:7']['entry_generation'] += 1
        with self.assertRaises(Mismatch):
            self.replay()
