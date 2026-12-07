import _paths
import itertools
import unittest
from self_evasion_intent import SelfEvasion


class SelfEvasionTests(unittest.TestCase):
    def make(self):
        return SelfEvasion('one-cast', 7, 20, mp=15, cost=7, effect=2, max_mp=20)

    def alarm(self, **extra):
        return dict(caster_kind=3, target_kind=3, target_id=7, skill=1, raw_result=1, **extra)

    def effect(self, action=0, skill=1, entity=7):
        return dict(kind=3, entity=entity, action=action, effects=[dict(skill=skill, effect=2)])

    def apply(self, op, part):
        if part == 'mp': return op.observe_stats({11:8}, 21)
        if part == 'alarm': return op.observe_alarm(self.alarm(), 22)
        return op.observe_effect(self.effect(), 23)

    def test_all_authority_orderings_and_no_hp_required(self):
        for order in itertools.permutations(('mp','alarm','effect')):
            op=self.make()
            for i,part in enumerate(order):
                self.assertEqual(self.apply(op,part), 'confirmed' if i==2 else None)
            self.assertEqual(op.public()['status'],'confirmed')

    def test_missing_authority_is_not_confirmed_or_filled_by_finish(self):
        for missing in ('mp','alarm','effect'):
            op=self.make()
            for part in ('mp','alarm','effect'):
                if part!=missing:self.apply(op,part)
            self.assertEqual(op.finish('unconfirmed'),'unconfirmed')
            self.apply(op,missing)
            self.assertEqual(op.public()['status'],'unconfirmed')

    def test_old_foreign_and_hp_events_do_not_confirm(self):
        op=self.make()
        op.observe_stats({10:22},21)
        op.observe_stats({11:8},20)
        op.observe_effect(self.effect(entity=8),21)
        alarm=self.alarm();alarm['skill']=6;op.observe_alarm(alarm,22)
        self.assertFalse(any(op.public()[k] for k in ('mp_observed','success_observed','effect_observed')))

    def test_mp_conflict_and_rollback(self):
        for first,second in ((9,None),(8,1),(15,9)):
            op=self.make();op.observe_stats({11:first},21)
            if second is not None:op.observe_stats({11:second},22)
            self.assertEqual(op.public()['status'],'conflict')

    def test_growth_and_exact_adjacent_debit_remain_three_evidence(self):
        for values in ((16,9), (16,17,10), (8,9), (15,15,8)):
            op=self.make()
            for seq,value in enumerate(values,21):
                self.assertIsNone(op.observe_stats({11:value},seq))
            self.assertTrue(op.mp_observed)
            self.assertEqual(op.mp_evidence['before']-op.mp_evidence['after'],7)
            self.assertEqual(op.public()['expected']['mp'],15)
            self.assertIsNone(op.observe_alarm(self.alarm(),30))
            self.assertEqual(op.observe_effect(self.effect(),31),'confirmed')

    def test_latched_debit_unchanged_by_growth_and_max_change_rejected(self):
        op=self.make();op.observe_stats({11:8},21)
        evidence=dict(op.mp_evidence)
        op.observe_stats({11:9},22)
        self.assertEqual(op.mp_evidence,evidence)
        for values in ({13:21},{11:8,13:21}):
            op=self.make()
            self.assertEqual(op.observe_stats(values,21),'conflict')
            self.assertFalse(op.mp_observed)

    def test_growth_alone_net_change_wrong_drop_and_overmax(self):
        op=self.make()
        for seq,value in enumerate((15,16,20,20),21):op.observe_stats({11:value},seq)
        self.assertFalse(op.mp_observed)
        op.observe_alarm(self.alarm(),30);op.observe_effect(self.effect(),31)
        self.assertEqual(op.finish('unconfirmed'),'unconfirmed')
        for values in ((16,8),(8,1),(21,)):
            op=self.make()
            for seq,value in enumerate(values,21):op.observe_stats({11:value},seq)
            self.assertEqual(op.status,'conflict')

    def test_effect_end_not_success_and_same_slot_wire_order(self):
        op=self.make();op.observe_effect(self.effect(action=1),21)
        self.assertFalse(op.effect_observed)
        event=self.effect();event['effects'].append(dict(skill=4,effect=2))
        self.assertEqual(op.observe_effect(event,22),'conflict')

    def test_rejection_is_conservative_and_terminal_latched(self):
        for prior in (None,'mp','alarm','effect'):
            op=self.make()
            if prior:self.apply(op,prior)
            alarm=self.alarm();alarm['raw_result']=4
            self.assertEqual(op.observe_alarm(alarm,25),'conflict' if prior else 'unconfirmed')
            self.assertNotEqual(op.observe_stats({11:8},26),'confirmed')
        op=self.make()
        for part in ('mp','alarm','effect'):self.apply(op,part)
        self.assertEqual(op.observe_effect(None,30),'confirmed')
        self.assertEqual(op.finish('unconfirmed'),'confirmed')

    def test_invalid_inputs_and_public_copy(self):
        for change in ({'mp':True},{'cost':0},{'cost':16},{'effect':0},{'effect':256},{'entity_id':1024}):
            kwargs=dict(request_id='x',entity_id=7,barrier=0,mp=15,cost=7,effect=2,max_mp=20);kwargs.update(change)
            with self.assertRaises(ValueError):SelfEvasion(**kwargs)
        op=self.make()
        for event in (None,{},dict(kind=3,entity=7,action=0,effects=[dict(skill=1,effect=True)])):
            with self.assertRaises(ValueError):op.observe_effect(event,21)
        out=op.public();out['expected']['cost']=0
        self.assertEqual(op.public()['expected']['cost'],7)


if __name__ == '__main__':
    unittest.main()
