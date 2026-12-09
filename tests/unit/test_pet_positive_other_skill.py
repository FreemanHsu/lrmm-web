"""T1087 fixed other-pet codec and receipt, synthetic inputs only."""
import _paths
from itertools import permutations
import unittest
import test_pet_positive_skill as h
from pet_positive_skill import PetPositiveOtherCast, other_profile, pet_positive_other_request


def target(slot=1, **changes):
    return dict(kind=slot, id=37, entry_generation=5, generation=3, resource=208, level=20) | changes


def intent(slot=0, target_slot=1, **changes):
    return PetPositiveOtherCast(**(dict(request_id='other18', caster=h.caster(slot=slot),
        target=target(target_slot), before_mp=50, max_mp=100, barrier=10) | changes))


def alarm(raw=1, slot=0, target_slot=1, **changes):
    return h.alarm(raw, **(dict(caster_kind=slot, target_kind=target_slot) | changes))


class OtherSkillTests(unittest.TestCase):
    def test_fixed_codec_all_distinct_slots_and_strict_types(self):
        for source, dest in permutations(range(3), 2):
            self.assertEqual(pet_positive_other_request(source, dest, 37, h.SYNTHETIC_IDENTITY),
                bytes((0x98, source, 18, dest, 37, 0)) + h.SYNTHETIC_IDENTITY)
            self.assertEqual(other_profile(h.caster(slot=source)),
                h.profile(h.caster(slot=source)) | dict(profile_id='own-pet18-level3-other-pet-v1', target='other_pet'))
        for change in ({'caster_slot':True},{'target_slot':True},{'target_slot':0},
                       {'target_slot':3},{'owner_id':True},{'owner_id':1024},
                       {'identity':bytearray(b'ABCDE')},{'identity':b'ABCD'}):
            with self.assertRaises(ValueError):
                pet_positive_other_request(**(dict(caster_slot=0,target_slot=1,owner_id=37,identity=b'ABCDE')|change))

    def test_six_field_identity_true_types_and_equal_generations(self):
        use=intent(); self.assertEqual(use.public()['caster']['generation'],use.public()['target']['generation'])
        self.assertEqual(use.public()['kind'],'pet_positive_other')
        for key in target():
            for value in (True, float(target()[key]), None):
                with self.assertRaises(ValueError):intent(target=target(**{key:value}))
            with self.assertRaises(ValueError):intent(target={k:v for k,v in target().items() if k!=key})
        for change in ({'kind':0},{'kind':3},{'id':1024},{'generation':0},{'level':0},{'extra':1}):
            with self.assertRaises(ValueError):intent(target=target()|change)
        public=use.public(); public['target']['resource']=278
        self.assertEqual(use.public()['target']['resource'],208)

    def test_both_orders_every_pair_resisted_and_frozen_terminal(self):
        for source,dest in permutations(range(3),2):
            for raw,status in ((1,'result_observed'),(14,'resisted')):
                for order in (('mp','alarm'),('alarm','mp')):
                    use=intent(source,dest)
                    for seq,event in enumerate(order,11):
                        result=(use.observe_stats(source,{11:34},seq) if event=='mp'
                                else use.observe_alarm(alarm(raw,source,dest),seq))
                        self.assertEqual(result,None if seq==11 else status)
                    before=use.public(); self.assertFalse(before['effect_observed'])
                    use.observe_alarm(alarm(0,source,dest),13);use.observe_stats(source,{11:18},14)
                    self.assertEqual(use.public(),before)

    def test_non_caster_mp_foreign_reply_and_45_never_supply_evidence(self):
        use=intent()
        use.observe_stats(1,{11:34},11);use.observe_stats(3,{11:34},12)
        for seq,event in enumerate((alarm(target_slot=0),alarm(slot=1),alarm(target_id=38),alarm(skill=19)),13):
            use.observe_alarm(event,seq)
        use.observe_effect(h.effect(),17)
        self.assertFalse(use.public()['mp_observed']);self.assertFalse(use.public()['result_observed'])
        use.observe_alarm(alarm(),17) # shared watermark
        self.assertFalse(use.public()['result_observed'])
        use.observe_alarm(alarm(),18)
        self.assertEqual(use.finish(),'unconfirmed')

    def test_results_missing_evidence_and_adjacent_debit_conflicts(self):
        for raw,status in ((0,'failed'),(2,'rejected'),(4,'rejected'),(6,'rejected'),(9,'rejected'),(3,'unconfirmed'),(5,'unconfirmed'),(255,'unconfirmed')):
            use=intent();self.assertEqual(use.observe_alarm(alarm(raw),11),status)
            use=intent();use.observe_stats(0,{11:34},11)
            self.assertEqual(use.observe_alarm(alarm(raw),12),'unconfirmed')
        for values in ((49,),(60,34),(34,18)):
            use=intent()
            for seq,value in enumerate(values,11):use.observe_stats(0,{11:value},seq)
            self.assertEqual(use.public()['status'],'unconfirmed')
        use=intent();use.observe_stats(0,{11:55},11);use.observe_stats(0,{11:39},12)
        self.assertEqual(use.observe_alarm(alarm(),13),'result_observed')
        for channel in ('mp','alarm','none'):
            use=intent()
            if channel=='mp':use.observe_stats(0,{11:34},11)
            if channel=='alarm':use.observe_alarm(alarm(),11)
            self.assertEqual(use.finish(),'unconfirmed')
        use=intent();use.observe_alarm(alarm(),11)
        self.assertEqual(use.observe_alarm(alarm(14),12),'unconfirmed')


if __name__=='__main__':unittest.main()
