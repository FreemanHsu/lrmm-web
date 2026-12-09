"""T1077 synthetic private identity only; no server/config or current-effect claim."""
import _paths
from copy import deepcopy
import itertools
import unittest
import test_pet_positive_skill as old
from pet_positive_skill import PetPositiveSelfCast, pet_positive_self_request, self_profile


def intent(slot=0, **changes):
    actor=old.caster(slot=slot)
    return PetPositiveSelfCast(**(dict(request_id='self18',caster=actor,
        target=dict(kind=slot,id=37,entry_generation=5,generation=actor['generation']),
        before_mp=50,max_mp=100,barrier=10)|changes))


def alarm(result=1, slot=0, **changes):
    return old.alarm(result,caster_kind=slot,target_kind=slot,**changes)


class SelfSkillTests(unittest.TestCase):
    def test_profile_codec_and_exact_private_identity_contract(self):
        for slot in range(3):
            self.assertEqual(self_profile(old.caster(slot=slot)),
                dict(old.profile(old.caster(slot=slot)),profile_id='own-pet18-level3-self-pet-v1',target='self_pet'))
            wire=pet_positive_self_request(slot,37,old.SYNTHETIC_IDENTITY)
            self.assertEqual(wire,bytes((0x98,slot,18,slot,37,0))+old.SYNTHETIC_IDENTITY)
        for kwargs in ({'slot':True},{'slot':3},{'owner_id':1024},{'owner_id':True},
                       {'identity':b'1234'},{'identity':bytearray(b'12345')}):
            with self.assertRaises(ValueError):
                pet_positive_self_request(**(dict(slot=0,owner_id=37,identity=old.SYNTHETIC_IDENTITY)|kwargs))
        with self.assertRaises(TypeError):pet_positive_self_request(0,37,b'12345',kind=1)
        self.assertIsNone(self_profile(old.caster(level=36)))

    def test_target_is_same_caster_generation_only_and_copied(self):
        t=intent().public()['target']
        for change in ({'kind':1},{'kind':3},{'kind':True},{'generation':2},{'generation':True},
                       {'id':1024},{'entry_generation':True},{'extra':0}):
            with self.assertRaises(ValueError):intent(target=t|change)
        with self.assertRaises(ValueError):intent(target={k:v for k,v in t.items() if k!='generation'})
        use=intent(target=t); t['generation']=9
        public=use.public();public['target']['kind']=2
        self.assertEqual(use.public()['target']['generation'],3)
        self.assertEqual(use.public()['kind'],'pet_positive_self')

    def test_both_orders_all_slots_and_incomplete_evidence(self):
        for slot,order in itertools.product(range(3),(('mp','alarm'),('alarm','mp'))):
            use=intent(slot)
            for i,name in enumerate(order,11):
                result=use.observe_stats(slot,{11:34},i) if name=='mp' else use.observe_alarm(alarm(slot=slot),i)
                self.assertEqual(result,None if i==11 else 'result_observed')
            self.assertFalse(use.public()['effect_observed'])
            self.assertNotIn('duration',use.public())
        for channel in ('mp','alarm','neither'):
            use=intent()
            if channel=='mp':use.observe_stats(0,{11:34},11)
            if channel=='alarm':use.observe_alarm(alarm(),11)
            self.assertEqual(use.finish(),'unconfirmed')

    def test_effects_only_validate_advance_watermark_and_never_supply_evidence(self):
        use=intent();before=use.public()
        for i,obj in enumerate((old.effect(),old.effect(kind=0),old.effect(action=1),old.effect(effects=[dict(skill=7,effect=5)])),11):
            self.assertIsNone(use.observe_effect(obj,i));self.assertEqual(use.public(),before)
        self.assertIsNone(use.observe_alarm(alarm(),14)) # shared stale watermark
        self.assertIsNone(use.observe_stats(0,{11:34},15))
        self.assertEqual(use.observe_alarm(alarm(),16),'result_observed')
        use=intent()
        for obj in (None,old.effect(extra=1),old.effect(effects=[dict(skill=18,effect=True)])):
            with self.assertRaises(ValueError):use.observe_effect(obj,11)
            self.assertEqual(use.public(),intent().public())
        use.observe_stats(0,{11:34},11)
        self.assertEqual(use.observe_alarm(alarm(),12),'result_observed')

    def test_adjacent_regen_duplicate_debit_and_wrong_target(self):
        use=intent()
        for seq,value in enumerate((51,35,35,36),11):self.assertIsNone(use.observe_stats(0,{11:value},seq))
        self.assertEqual(use.observe_alarm(alarm(),15),'result_observed')
        for values in ((49,), (60,34), (34,18), (34,50,34)):
            use=intent()
            for seq,value in enumerate(values,11):use.observe_stats(0,{11:value},seq)
            self.assertEqual(use.public()['status'],'unconfirmed')
        for bad in (old.alarm(),old.alarm(caster_kind=1,target_kind=0),alarm(target_id=38),alarm(skill=19)):
            use=intent();use.observe_alarm(bad,11);use.observe_stats(0,{11:34},12)
            self.assertEqual(use.public()['status'],'pending')
        use=intent();use.observe_stats(1,{11:34},11);use.observe_alarm(alarm(),12)
        self.assertFalse(use.public()['mp_observed'])

    def test_results_resisted_contradictions_and_terminal_freeze(self):
        for raw,status in ((0,'failed'),(2,'rejected'),(4,'rejected'),(6,'rejected'),(9,'rejected'),(3,'unconfirmed'),(255,'unconfirmed')):
            use=intent();use.observe_effect(old.effect(),11)
            self.assertEqual(use.observe_alarm(alarm(raw),12),status)
            before=use.public();self.assertEqual(use.observe_stats(None,None,None),status)
            self.assertEqual(use.public(),before)
            use=intent();use.observe_stats(0,{11:34},11)
            self.assertEqual(use.observe_alarm(alarm(raw),12),'unconfirmed')
        for order in (('mp','alarm'),('alarm','mp')):
            use=intent()
            for seq,event in enumerate(order,11):
                result=use.observe_stats(0,{11:34},seq) if event=='mp' else use.observe_alarm(alarm(14),seq)
            self.assertEqual(result,'resisted');self.assertFalse(use.public()['effect_observed'])
        use=intent();use.observe_alarm(alarm(),11);use.observe_alarm(alarm(),12)
        self.assertEqual(use.observe_alarm(alarm(14),13),'unconfirmed')
        use=intent();use.observe_alarm(alarm(),11);use.observe_stats(0,{11:34},12)
        before=use.public()
        self.assertEqual(use.observe_effect(None,None),'result_observed')
        self.assertEqual(use.observe_stats(0,{11:18},13),'result_observed')
        self.assertEqual(use.public(),before)

    def test_stale_and_malformed_events_are_atomic(self):
        use=intent()
        for seq in (0,10):
            self.assertIsNone(use.observe_stats(None,None,seq));self.assertIsNone(use.observe_alarm(None,seq))
        for fn in (lambda:use.observe_stats(0,{11:True},11),lambda:use.observe_alarm(alarm(extra=0),11),
                   lambda:use.observe_alarm(alarm(),True)):
            with self.assertRaises(ValueError):fn()
            self.assertEqual(use.public(),intent().public())
        use.observe_stats(0,{11:34},11)
        self.assertEqual(use.observe_alarm(alarm(),12),'result_observed')


if __name__=='__main__':unittest.main()
