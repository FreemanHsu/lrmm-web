"""Synthetic T683 wire-observation scenarios; no real consumption or network."""
import _paths
import copy
import unittest
from consumables import StatItemUse, stat_use_request
from consumable_profiles import consumable_profiles
from test_consumable_profiles import item

PLAYER=dict(hp=10,max_hp=100,mp=0,max_mp=50)


class StatConsumableTests(unittest.TestCase):
    def make(self, number=3705, count=2):
        record=item(number,count)
        return StatItemUse('synthetic-stat',3,record,player=PLAYER),{'3':record}

    def reduce(self,pocket):
        old=pocket['3']
        if old['count']==1:pocket.pop('3')
        else:pocket['3']=dict(old,count=old['count']-1)

    def test_fixed_original_request_layout_and_invalid_slot(self):
        for slot in (0,3,79):self.assertEqual(stat_use_request(slot),bytes([0x84,slot,3]))
        for slot in (-1,80,True,3.0,'3'):
            with self.assertRaises(ValueError):stat_use_request(slot)

    def test_complete_family_both_event_orders_including_last_item(self):
        for profile in consumable_profiles():
            for first in ('stat','source'):
                for count in (1,3,999):
                    with self.subTest(item=profile['item'],first=first,count=count):
                        use,pocket=self.make(profile['item'],count)
                        index=profile['stat_index']
                        if first=='stat':self.assertIsNone(use.observe_stat(pocket,3,index,50))
                        self.reduce(pocket)
                        result=use.observe(pocket,3)
                        self.assertEqual(result,'confirmed' if first=='stat' else None)
                        self.assertEqual(use.observe_stat(pocket,3,index,50),'confirmed')
                        self.assertEqual(use.public()['observed'],dict(source=True,stat=True,value=50))

    def test_wrong_actor_and_stat_never_satisfy_mp(self):
        use,pocket=self.make();self.reduce(pocket);use.observe(pocket,3)
        for actor,index in ((0,11),(1,11),(2,11),(4,11),(3,10),(3,13),(3.0,11),(3,11.0),(True,11)):
            self.assertIsNone(use.observe_stat(pocket,actor,index,50))
            self.assertIsNone(use.stat_value)
        self.assertEqual(use.observe_stat(pocket,3,11,50),'confirmed')

    def test_unchanged_source_event_cannot_authorize_later_unobserved_decrement(self):
        use,pocket=self.make()
        self.assertIsNone(use.observe(pocket,3))
        self.reduce(pocket)
        self.assertIsNone(use.observe_stat(pocket,3,11,50))
        self.assertFalse(use.public()['observed']['source'])
        self.assertEqual(use.observe(pocket,3),'confirmed')

    def test_other_source_updates_are_not_source_evidence(self):
        use,pocket=self.make();self.reduce(pocket)
        use.observe_stat(pocket,3,11,50)
        for slot in (None,1,4,True,3.0,'3'):
            self.assertIsNone(use.observe(pocket,slot))
        self.assertEqual(use.observe(pocket,3),'confirmed')

    def test_full_snapshot_never_completes_old_request(self):
        for stat_first in (True,False):
            use,pocket=self.make();self.reduce(pocket)
            if stat_first:use.observe_stat(pocket,3,11,50)
            self.assertEqual(use.observe(pocket,full=True),'unconfirmed')
            self.assertEqual(use.observe(pocket,3),'unconfirmed')
            self.assertEqual(use.observe_stat(pocket,3,11,50),'unconfirmed')

    def test_source_identity_count_and_extra_fields_conflict(self):
        base=item(count=1)
        invalid=[{},None,dict(base,item=8144),dict(base,count=3),dict(base,count=0),
                 dict(base,count=True),dict(base,count=1.0),dict(base,extra=0)]
        invalid += [dict(base,**{key:1}) for key in ('duration','option','option_level','synergy','synergy_level')]
        for value in invalid:
            use,pocket=self.make()
            if value is None:pocket={}
            else:pocket['3']=value
            with self.subTest(value=value):self.assertEqual(use.observe(pocket,3),'conflict')
            self.assertEqual(use.observe_stat({'3':item(count=1)},3,11,50),'conflict')

    def test_last_item_requires_absent_slot_not_explicit_null(self):
        use,pocket=self.make(count=1)
        pocket['3']=None
        self.assertEqual(use.observe(pocket,3),'conflict')

    def test_observed_decrement_cannot_be_reversed_then_confirmed(self):
        use,pocket=self.make();self.reduce(pocket);use.observe(pocket,3)
        pocket['3']=item(count=2)
        self.assertEqual(use.observe_stat(pocket,3,11,50),'conflict')

    def test_authoritative_value_can_differ_from_static_preview(self):
        # This protocol cannot prove causal stat deltas under concurrent natural
        # regeneration/damage. Preserve the observed value; never write preview.
        for value in (0,1,50,65535):
            use,pocket=self.make();self.reduce(pocket);use.observe(pocket,3)
            before=copy.deepcopy(pocket)
            self.assertEqual(use.observe_stat(pocket,3,11,value),'confirmed')
            self.assertEqual(use.stat_value,value)
            self.assertEqual(pocket,before)

    def test_invalid_stat_value_never_changes_observation(self):
        use,pocket=self.make()
        for value in (-1,65536,True,False,3.0,'3',None):
            with self.assertRaises(ValueError):use.observe_stat(pocket,3,11,value)
            self.assertIsNone(use.stat_value)

    def test_duplicate_events_do_not_consume_more_or_mutate_inputs(self):
        use,pocket=self.make();self.reduce(pocket)
        use.observe(pocket,3);use.observe_stat(pocket,3,11,50)
        before=copy.deepcopy(pocket)
        for _ in range(3):
            self.assertEqual(use.observe(pocket,3),'confirmed')
            self.assertEqual(use.observe_stat(pocket,3,11,50),'confirmed')
        self.assertEqual(pocket,before)
        p=use.public();p['item']['count']=900;p['state_before']['expected_after']=0
        self.assertEqual(use.public()['item']['count'],2)
        self.assertEqual(use.public()['state_before']['expected_after'],50)

    def test_unknown_outcome_stays_terminal_after_late_both_events(self):
        use,pocket=self.make()
        self.assertEqual(use.finish('unconfirmed'),'unconfirmed')
        self.reduce(pocket)
        self.assertEqual(use.observe(pocket,3),'unconfirmed')
        self.assertEqual(use.observe_stat(pocket,3,11,50),'unconfirmed')
        with self.assertRaises(ValueError):use.finish('confirmed')


if __name__=='__main__':unittest.main()
