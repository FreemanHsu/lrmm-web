"""T1469 synthetic vectors only; no real identity, network or live success."""
import _paths
from copy import deepcopy
import itertools
import struct
import unittest

from owner_pet_positive_intent import (
    PROFILE, SHIELD_PROFILE, OwnerPetPositive, owner_pet_positive_request,
    owner_pet_positive_profile,
)
from skill_cast import skill_alarm

SAFE = 2 ** 53 - 1
IDENTITY = bytes.fromhex('1234567802')  # Explicitly synthetic, not a captured98.


def target(**changes):
    return dict(kind=0, id=37, entry_generation=5, generation=7,
                resource=543, level=200) | changes


def intent(**changes):
    return OwnerPetPositive(**(dict(request_id='owner2-1', target=target(),
        barrier=10, mp=100, max_mp=200) | changes))


def alarm(result=1, **changes):
    return dict(caster_kind=3, target_kind=0, target_id=37, skill=2,
                raw_result=result) | changes


class OwnerPetPositiveTests(unittest.TestCase):
    def test_profile_exact_and_public_schema(self):
        self.assertEqual(PROFILE, dict(profile_id='owner2-level7-own-pet-v1',
            skill=2, level=7, target='own_active_pet', mp_cost=60,
            max_distance=8, cooldown_ms=4500, duration_ms=4500, effect=2))
        self.assertEqual(intent().public(), dict(kind='owner_pet_positive',
            request_id='owner2-1', skill=2, level=7, target=target(),
            expected=dict(mp=100, cost=60), status='pending', mp_observed=False,
            result_observed=False, effect_observed=False))

    def test_fixed_codec_and_strict_private_tail(self):
        self.assertEqual(owner_pet_positive_request(37, 0, IDENTITY).hex(),
                         '9803020025001234567802')
        for entity, slot in itertools.product((0, 255, 256, 1023), range(3)):
            self.assertEqual(owner_pet_positive_request(entity, slot, IDENTITY),
                bytes((0x98, 3, 2, slot)) + entity.to_bytes(2, 'little') + IDENTITY)
        bad = dict(entity_id=(-1, 1024, True, 37.0, None),
                   target_slot=(-1, 3, False, 0.0, None),
                   identity=(None, b'', b'1234', b'123456', '12345',
                             bytearray(IDENTITY), memoryview(IDENTITY)))
        for key, values in bad.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    with self.assertRaises(ValueError) as caught:
                        owner_pet_positive_request(**(dict(entity_id=37,
                            target_slot=0, identity=IDENTITY) | {key: value}))
                    self.assertNotIn(IDENTITY.hex(), str(caught.exception))
        for key in ('caster', 'profile'):
            with self.assertRaises(TypeError):
                owner_pet_positive_request(37, 0, IDENTITY, **{key: 2})

    def test_constructor_exact_boundaries(self):
        intent(request_id='x' * 80, target=target(kind=2, id=1023,
               entry_generation=SAFE, generation=SAFE, resource=65535, level=255),
               barrier=SAFE, mp=65535, max_mp=65535)
        intent(target=target(id=0, resource=1, level=1), mp=60, max_mp=60, barrier=0)
        invalid = dict(request_id=('', 'x'*81, True, 1, 'a b', '中', 'a\n'),
                       barrier=(-1, SAFE+1, True, 10.0),
                       mp=(59, 201, True, 100.0), max_mp=(59, 99, 65536, True, 200.0))
        for key, values in invalid.items():
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    intent(**{key:value})
        bounds = dict(kind=(-1,3), id=(-1,1024), entry_generation=(0,SAFE+1),
                      generation=(0,SAFE+1), resource=(0,65536), level=(0,256))
        for key, values in bounds.items():
            for value in (*values, True, float(target()[key]), None):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    intent(target=target(**{key:value}))
            with self.assertRaises(ValueError):
                intent(target={k:v for k,v in target().items() if k!=key})
        for value in (None, [], {}, target(extra=1)):
            with self.assertRaises(ValueError): intent(target=value)

    def test_target_and_public_are_detached(self):
        t=target(); use=intent(target=t); t['generation']=20
        p=use.public(); p['target']['id']=1023; p['expected']['cost']=0
        self.assertEqual(use.public()['target'], target())
        self.assertEqual(use.public()['expected'], dict(mp=100,cost=60))

    def test_two_orders_all_slots_with_real_alarm_decoder(self):
        for slot, order in itertools.product(range(3), ('ma', 'am')):
            use=intent(target=target(kind=slot))
            decoded=skill_alarm(struct.pack('<BHBHH',0x99,(3<<13)|(slot<<10)|37,1,2,65535))
            for seq, event in enumerate(order,11):
                result=(use.observe_stats({11:40},seq) if event=='m'
                        else use.observe_alarm(decoded,seq))
                self.assertEqual(result, 'result_observed' if seq==12 else None)
            p=use.public()
            self.assertTrue(p['result_observed']); self.assertTrue(p['mp_observed'])
            self.assertEqual(p['raw_result'],1); self.assertFalse(p['effect_observed'])
            self.assertNotIn('confirmed',p.values()); self.assertNotIn('value',p)

    def test_natural_growth_uses_adjacent_not_net_debit(self):
        use=intent();use.observe_stats({11:110,13:200},11)
        use.observe_stats({11:110},12);use.observe_stats({11:50},13)
        use.observe_stats({11:55},14)
        self.assertTrue(use.public()['mp_observed'])
        self.assertEqual(use.observe_alarm(alarm(),15),'result_observed')
        wrong=intent();wrong.observe_stats({11:110},11)
        self.assertEqual(wrong.observe_stats({11:40},12),'conflict')
        self.assertFalse(wrong.public()['mp_observed'])

    def test_wrong_second_drop_or_maximum_conflicts(self):
        for values in ({11:99},{11:39},{13:201},{13:199},{11:201},{11:40,13:199}):
            use=intent()
            self.assertEqual(use.observe_stats(values,11),'conflict')
            self.assertFalse(use.public()['mp_observed'])
        for value in (39,0):
            use=intent();use.observe_stats({11:40},11)
            self.assertEqual(use.observe_stats({11:value},12),'conflict')
        use=intent(mp=180);use.observe_stats({11:120},11)
        self.assertEqual(use.observe_stats({11:60},12),'conflict')
        low=intent(mp=60,max_mp=60);low.observe_stats({11:0},11)
        self.assertEqual(low.observe_alarm(alarm(),12),'result_observed')

    def test_non_mp_and_other_frames_never_complete(self):
        use=intent();use.observe_alarm(alarm(),11)
        self.assertIsNone(use.observe_stats({10:40,12:200,13:200},12))
        self.assertIsNone(use.observe_other(13))  # Actual45/petBD/recovery is no ACK.
        self.assertFalse(use.public()['mp_observed'])
        self.assertFalse(use.public()['effect_observed'])
        self.assertEqual(use.finish('unconfirmed'),'unconfirmed')

    def test_every_non_success_result_is_conservative(self):
        for result in range(256):
            if result==1:continue
            for prefix in ('none','mp','success'):
                use=intent()
                if prefix=='mp':use.observe_stats({11:40},11)
                if prefix=='success':use.observe_alarm(alarm(),11)
                expected='unconfirmed' if prefix=='none' else 'conflict'
                self.assertEqual(use.observe_alarm(alarm(result),12),expected)
                p=use.public();self.assertTrue(p['result_observed'])
                self.assertEqual(p['raw_result'],result);self.assertFalse(p['effect_observed'])

    def test_wrong_alarm_consumes_watermark_without_evidence(self):
        for change in (dict(caster_kind=0),dict(target_kind=1),
                       dict(target_id=38),dict(skill=18)):
            use=intent();self.assertIsNone(use.observe_alarm(alarm(255,**change),12))
            self.assertNotIn('raw_result',use.public())
            self.assertFalse(use.public()['result_observed'])
            self.assertIsNone(use.observe_alarm(alarm(),12))
            use.observe_stats({11:40},13)
            self.assertEqual(use.observe_alarm(alarm(),14),'result_observed')

    def test_shared_rx_watermark_barrier_duplicate_reordered(self):
        use=intent();before=deepcopy(vars(use))
        use.observe_stats({11:40},10);use.observe_alarm(alarm(),9)
        self.assertEqual(vars(use),before)
        use.observe_other(12);before=deepcopy(vars(use))
        use.observe_alarm(alarm(),11);use.observe_stats({11:40},12)
        self.assertEqual(vars(use),before)
        use.observe_alarm(alarm(),13)
        use.observe_stats({11:40},13)
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.observe_stats({11:40},14),'result_observed')

    def test_bad_fresh_input_atomic_and_same_sequence_reusable(self):
        badstats=(None,[],{True:1},{11:True},{11:40.0},{14:0},{-1:0},
                  {11:65536},{11:-1},{11:40,12:'bad'})
        badalarms=[None,[],{},alarm(extra=0)]
        for key in alarm():
            badalarms.extend((alarm(**{key:True}),alarm(**{key:1.0}),
                              {k:v for k,v in alarm().items() if k!=key}))
        badalarms.extend((alarm(caster_kind=4),alarm(target_kind=5),
                          alarm(target_id=1024),alarm(skill=32),alarm(256)))
        for method, values in (('observe_stats',badstats),('observe_alarm',badalarms)):
            for value in values:
                use=intent();before=deepcopy(vars(use))
                with self.subTest(method=method,value=value),self.assertRaises(ValueError):
                    getattr(use,method)(value,11)
                self.assertEqual(vars(use),before)
                use.observe_stats({11:40},11)
                self.assertEqual(use.observe_alarm(alarm(),12),'result_observed')

    def test_bad_sequence_atomic_and_stale_bad_payload_ignored(self):
        for method,args in (('observe_other',()),('observe_stats',({11:40},)),
                            ('observe_alarm',(alarm(),))):
            for seq in (-1,True,11.0,SAFE+1,None):
                use=intent();before=deepcopy(vars(use))
                with self.assertRaises(ValueError):getattr(use,method)(*args,seq)
                self.assertEqual(vars(use),before)
        use=intent();before=deepcopy(vars(use))
        use.observe_stats(None,10);use.observe_alarm(None,10)
        self.assertEqual(vars(use),before)

    def test_identical_success_reply_not_extra_consumption(self):
        use=intent();use.observe_alarm(alarm(),11);use.observe_alarm(alarm(),12)
        self.assertEqual(use.observe_stats({11:40},13),'result_observed')

    def test_finish_and_all_terminal_receipts_freeze(self):
        for terminal in ('result_observed','unconfirmed','conflict'):
            use=intent()
            if terminal=='result_observed':
                use.observe_stats({11:40},11);use.observe_alarm(alarm(),12)
            else:use.finish(terminal)
            before=deepcopy(vars(use))
            for call in (lambda:use.observe_stats(None,True),
                         lambda:use.observe_alarm(alarm(0),99),
                         lambda:use.observe_other(None),lambda:use.finish('pending')):
                self.assertEqual(call(),terminal);self.assertEqual(vars(use),before)
        use=intent();before=deepcopy(vars(use))
        for status in ('pending','confirmed','result_observed','rejected',None,True):
            with self.assertRaises(ValueError):use.finish(status)
            self.assertEqual(vars(use),before)



class OwnerPetShieldTests(unittest.TestCase):
    def make(self, **kw):
        return intent(skill=7, level=5, **kw)

    def test_closed_profile_and_detached_result(self):
        self.assertEqual(owner_pet_positive_profile(), PROFILE)
        self.assertEqual(SHIELD_PROFILE, dict(profile_id='owner7-level5-own-pet-v1',
            skill=7, level=5, target='own_active_pet', mp_cost=50,
            max_distance=8, cooldown_ms=7000, duration_ms=6500, effect=5))
        self.assertEqual(owner_pet_positive_profile(7,5), SHIELD_PROFILE)
        for pair in ((7,7),(2,5),(7,1),(3,5),(0,0),(True,7),(7,False),
                     (2.0,7),(7,5.0),('7',5),(None,5)):
            with self.subTest(pair=pair):
                self.assertIsNone(owner_pet_positive_profile(*pair))
                with self.assertRaises(ValueError):intent(skill=pair[0],level=pair[1])
                with self.assertRaises(ValueError):owner_pet_positive_request(37,0,IDENTITY,skill=pair[0],level=pair[1])
        p=owner_pet_positive_profile(7,5);p['mp_cost']=1
        self.assertEqual(owner_pet_positive_profile(7,5)['mp_cost'],50)
        use=self.make();out=use.public();out['expected']['cost']=1
        self.assertEqual(use.public()['expected'],dict(mp=100,cost=50))
        # Each intent freezes a detached profile, not a later module/provider value.
        old=SHIELD_PROFILE['mp_cost']
        try:
            SHIELD_PROFILE['mp_cost']=1
            use.observe_stats({11:50},11)
            self.assertEqual(use.observe_alarm(alarm(skill=7),12),'result_observed')
            self.assertEqual(use.public()['expected']['cost'],50)
        finally:SHIELD_PROFILE['mp_cost']=old

    def test_shield_codec_exact_and_keyword_only(self):
        for entity,slot in itertools.product((0,37,1023),range(3)):
            encoded=owner_pet_positive_request(entity,slot,IDENTITY,skill=7,level=5)
            self.assertEqual(encoded,bytes((0x98,3,7,slot))+entity.to_bytes(2,'little')+IDENTITY)
        self.assertEqual(owner_pet_positive_request(37,0,IDENTITY),
                         owner_pet_positive_request(37,0,IDENTITY,skill=2,level=7))
        with self.assertRaises(TypeError):owner_pet_positive_request(37,0,IDENTITY,7,5)
        with self.assertRaises(TypeError):OwnerPetPositive('x',target(),0,100,200,7,5)
        for kw in (dict(mp=49),dict(max_mp=49),dict(mp=True),dict(mp=50.0)):
            with self.assertRaises(ValueError):self.make(**kw)
        use=self.make(mp=50,max_mp=50);use.observe_stats({11:0},11)
        self.assertEqual(use.observe_alarm(alarm(skill=7),12),'result_observed')

    def test_shield_two_orders_actual_decoder_and_no_third_proof(self):
        for slot,order in itertools.product(range(3),('ma','am')):
            use=self.make(target=target(kind=slot))
            decoded=skill_alarm(struct.pack('<BHBHH',0x99,(3<<13)|(slot<<10)|37,1,7,65535))
            for seq,event in enumerate(order,11):
                result=use.observe_stats({11:50},seq)if event=='m'else use.observe_alarm(decoded,seq)
                self.assertEqual(result,'result_observed'if seq==12 else None)
            p=use.public();self.assertEqual((p['skill'],p['level'],p['expected']['cost']),(7,5,50))
            self.assertTrue(p['mp_observed']);self.assertTrue(p['result_observed'])
            self.assertFalse(p['effect_observed']);self.assertNotIn('duration_ms',p)
        use=self.make();use.observe_alarm(alarm(skill=7),11);use.observe_other(12)
        self.assertEqual(use.finish('unconfirmed'),'unconfirmed')
        self.assertFalse(use.public()['mp_observed'])

    def test_cross_skill_alarm_and_debit_never_mix(self):
        for skill,level,other,cost,wrongcost in ((2,7,7,60,50),(7,5,2,50,60)):
            use=intent(skill=skill,level=level)
            self.assertIsNone(use.observe_alarm(alarm(skill=other),11))
            self.assertNotIn('raw_result',use.public())
            self.assertFalse(use.public()['result_observed'])
            use.observe_stats({11:100-cost},12)
            self.assertIsNone(use.observe_alarm(alarm(skill=skill),11))
            self.assertEqual(use.observe_alarm(alarm(skill=skill),13),'result_observed')
            use=intent(skill=skill,level=level)
            self.assertEqual(use.observe_stats({11:100-wrongcost},11),'conflict')
            self.assertFalse(use.public()['mp_observed'])

    def test_shield_natural_mp_adjacent_second_debit_and_maximum(self):
        use=self.make();use.observe_stats({11:120},11);use.observe_stats({11:70},12)
        use.observe_stats({11:75},13)
        self.assertEqual(use.observe_alarm(alarm(skill=7),14),'result_observed')
        for values in ({11:50},{11:69},{13:199},{11:201}):
            use=self.make();use.observe_stats({11:120},11)
            self.assertEqual(use.observe_stats(values,12),'conflict')
        use=self.make(mp=200);use.observe_stats({11:150},11)
        self.assertEqual(use.observe_stats({11:100},12),'conflict')

    def test_shield_non1_and_terminal_freeze(self):
        for raw,prefix in itertools.product((0,2,14,255),('none','mp','success')):
            use=self.make()
            if prefix=='mp':use.observe_stats({11:50},11)
            if prefix=='success':use.observe_alarm(alarm(skill=7),11)
            expected='unconfirmed'if prefix=='none'else'conflict'
            self.assertEqual(use.observe_alarm(alarm(raw,skill=7),12),expected)
            self.assertEqual(use.public()['raw_result'],raw)
            self.assertTrue(use.public()['result_observed']);self.assertFalse(use.public()['effect_observed'])
            before=deepcopy(vars(use));use.observe_alarm(alarm(skill=7),13);use.observe_stats({11:0},14)
            self.assertEqual(vars(use),before)
        use=self.make();use.observe_stats({11:50},11);use.observe_alarm(alarm(skill=7),12)
        before=deepcopy(vars(use));use.observe_alarm(alarm(0,skill=7),13);use.finish('conflict')
        self.assertEqual(vars(use),before)

    def test_shield_atomic_bad_input_and_shared_watermark(self):
        for method,value in (('observe_stats',{11:False}),('observe_stats',{11:50.0}),
                             ('observe_alarm',alarm(skill=True)),('observe_alarm',alarm(skill=7,extra=1))):
            use=self.make();before=deepcopy(vars(use))
            with self.assertRaises(ValueError):getattr(use,method)(value,11)
            self.assertEqual(vars(use),before)
            use.observe_stats({11:50},11)
            self.assertEqual(use.observe_alarm(alarm(skill=7),12),'result_observed')
        use=self.make();use.observe_other(12);before=deepcopy(vars(use))
        use.observe_stats({11:50},11);use.observe_alarm(alarm(skill=7),12)
        self.assertEqual(vars(use),before)
        use.observe_alarm(alarm(skill=7),13);use.observe_stats({11:50},13)
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.observe_stats({11:50},14),'result_observed')

    def test_shield_target_and_identity_boundaries_still_strict(self):
        for kw in (dict(target_slot=True),dict(target_slot=3),dict(entity_id=1024),
                   dict(identity=bytearray(IDENTITY)),dict(identity=b'')):
            with self.assertRaises(ValueError)as e:
                owner_pet_positive_request(**(dict(entity_id=37,target_slot=0,identity=IDENTITY,skill=7,level=5)|kw))
            self.assertNotIn(IDENTITY.hex(),str(e.exception))
        for change in (dict(caster_kind=0),dict(target_kind=1),dict(target_id=38)):
            use=self.make();use.observe_alarm(alarm(skill=7,**change),11)
            self.assertFalse(use.public()['result_observed'])
        for value in (target(generation=True),target(entry_generation=0),target(extra=1)):
            with self.assertRaises(ValueError):self.make(target=value)


if __name__=='__main__':
    unittest.main()
