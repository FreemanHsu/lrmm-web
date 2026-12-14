"""T1077 real local reducers/lock with synthetic sender; no live I/O."""
import _paths
import asyncio
from copy import deepcopy
import unittest
from unittest.mock import patch
import test_pet_positive_session as h
from pet_positive_skill import self_profile


class SelfSessionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=h.PetPositiveSessionTests.asyncSetUp
    asyncTearDown=h.PetPositiveSessionTests.asyncTearDown
    submit=h.PetPositiveSessionTests.submit
    queued=h.PetPositiveSessionTests.queued

    def fresh(self):
        self.b=h.Owner();self.owners.append(self.b);self.obj=self.self_intent()

    def self_intent(self,slot=0,request_id='self18'):
        obj=self.b.intent(slot,request_id)
        obj['target']=dict(kind=slot,id=12,entry_generation=self.b.entry_generation,
                           generation=obj['caster']['generation'])
        return obj

    async def test_capabilities_config_and_owner_effects_are_separate(self):
        view=self.b.pet_positive_capability_view()
        self.assertEqual(len(view['casters']),3);self.assertEqual(len(view['self_casters']),3)
        self.assertEqual(view['self_casters'][0]['profile'],self_profile(self.obj['caster']))
        self.b.effect(h.effect(skill=7))
        with self.assertRaises(ValueError):await self.b.cast_pet_positive(self.b.intent())
        self.b.invalidate_skill_effects()
        view=self.b.pet_positive_capability_view()
        self.assertEqual(view['casters'],[]);self.assertEqual(len(view['self_casters']),3)
        self.b.config_allowed=False
        self.assertEqual(self.b.pet_positive_capability_view(),dict(casters=[],self_casters=[],other_pet_casters=[]))
        with self.assertRaises(ValueError):await self.submit()
        self.assertEqual(self.b.client.attempts,[])

    async def test_both_orders_all_slots_and_self_sender_without_effect_projection(self):
        for slot in range(3):
            for order in ('mp_first','alarm_first'):
                self.fresh();self.obj=self.self_intent(slot)
                self.b.client.send_pet_positive=lambda *a,**kw:self.fail('owner sender used')
                before=deepcopy(self.b.world)
                receipt=await self.submit()
                self.assertEqual(receipt['kind'],'pet_positive_self')
                self.assertEqual(self.b.world,before)
                if order=='mp_first':self.b.pet(h.delta(slot=slot,value=24))
                self.b.result(h.alarm(slot=slot,kind=slot))
                if order=='alarm_first':self.b.pet(h.delta(slot=slot,value=24))
                result=self.b.result()
                self.assertEqual(result['status'],'result_observed');self.assertFalse(result['effect_observed'])
                self.assertEqual(result['target']['generation'],self.obj['caster']['generation'])
                self.assertEqual(self.b.world['skill_effects'],before['skill_effects'])
                self.assertEqual(len(self.b.client.zone.writer.frames),1)
                old=deepcopy(result);self.b.pet_positive_combat();self.b.effect()
                self.assertEqual(self.b.result(),old)

    async def test_single_slot_end_notice_only_after_success_in_current_entry(self):
        self.fresh()
        await self.submit()
        notice = lambda:[e for e in self.b.events if e['type']=='pet_effect_end']
        end = h.effect(kind=0,action=1)
        self.b.effect(end)
        self.assertEqual(notice(),[])
        self.b.result(h.alarm(kind=0))
        self.b.pet(h.delta(value=24))
        op = self.b.result()
        self.assertEqual(op['status'],'result_observed')
        for edit in (dict(kind=1),dict(action=0),dict(skill=7),dict(slot=4),dict(owner=11)):
            self.b.effect(h.effect(**dict({'kind':0,'action':1},**edit)))
        self.assertEqual(notice(),[])
        self.b.effect(end)
        self.b.effect(end)
        self.assertEqual(notice(),[dict(type='pet_effect_end',epoch=self.b.epoch,
            owner_id=12,slot=0,pet_generation=op['caster']['generation'],
            entry_generation=self.b.entry_generation,skill=18,effect=5)])
        self.assertEqual(op,self.b.result())
        self.b.relogin()
        self.b.effect(end)
        self.assertEqual(len(notice()),1)

    async def test_end_after_replacement_or_reentry_is_not_a_new_notice(self):
        for action in ('replace','relogin','unavailable'):
            self.fresh()
            await self.submit()
            self.b.pet(h.delta(value=24))
            self.b.result(h.alarm(kind=0))
            self.assertEqual(self.b.result()['status'],'result_observed')
            if action=='replace':
                self.b.world['pets']['0:0']['generation'] += 1
            elif action=='relogin':
                self.b.relogin()
            else:
                self.b.ready=False
            self.b.effect(h.effect(kind=0,action=1))
            self.assertFalse(any(e['type']=='pet_effect_end' for e in self.b.events))

    async def test_owner45_cannot_supply_self_evidence_or_change_outcome(self):
        await self.submit();self.b.effect();self.b.effect(h.effect(skill=7))
        self.b.result(h.alarm()) # owner kind3 cannot confirm self kind0
        self.b.pet(h.delta(value=24))
        self.assertEqual(self.b.result()['status'],'pending');self.assertFalse(self.b.result()['effect_observed'])
        self.b.result(h.alarm(kind=0))
        self.assertEqual(self.b.result()['status'],'result_observed')
        self.fresh();await self.submit();self.b.skill_rx_seq+=1
        self.b.observe_pet_positive_effect(b'\x45')
        self.assertEqual(self.b.result()['status'],'unconfirmed')

    async def test_self_distance_zero_but_both_real_positions_still_required(self):
        self.b.latest[1].update(cell=[30,40],target=[30,40])
        with self.assertRaises(ValueError):await self.b.cast_pet_positive(self.b.intent())
        await self.submit();self.b.result(h.alarm(0,kind=0))
        self.assertEqual(self.b.result()['status'],'failed')
        for slot,change in ((0,{'target':[4,4]}),(1,{'target':[4,4]}),(1,{'position_valid':False}),(0,{'position_requires_resync':True}),(1,{'position_requires_resync':True})):
            self.fresh();self.b.latest[slot].update(change)
            with self.assertRaises(ValueError):await self.submit()
            self.assertEqual(self.b.client.attempts,[])

    async def test_wrong_self_identity_generation_kind_and_bool_never_reserve(self):
        for change in ({'kind':1},{'kind':3},{'kind':True},{'generation':True},
                       {'generation':self.obj['caster']['generation']+1},{'id':13},
                       {'entry_generation':4},{'extra':1}):
            with self.assertRaises(ValueError):await self.submit(target=self.obj['target']|change)
        with self.assertRaises(ValueError):await self.submit(caster=self.b.intent(1)['caster'])
        self.assertEqual(self.b.client.attempts,[]);self.assertEqual(self.b._pet_positive_requests,{})

    async def test_id_shared_with_owner_and_exact_duplicates_never_resend(self):
        first,second=await asyncio.gather(self.submit(),self.submit())
        self.assertEqual(first,second);self.assertEqual(len(self.b.client.zone.writer.frames),1)
        with self.assertRaises(ValueError):await self.b.cast_pet_positive(self.b.intent(request_id='self18'))
        with self.assertRaises(ValueError):await self.submit(request_id='different')
        self.b.result(h.alarm(0,kind=0))
        self.assertEqual((await self.submit())['status'],'failed')
        self.assertEqual(len(self.b.client.zone.writer.frames),1)
        for attr in ('_pet_target_requests','skill_requests'):
            self.fresh();getattr(self.b,attr)['self18']={}
            with self.assertRaises(ValueError):await self.submit()
            self.assertEqual(self.b.client.attempts,[])
        self.fresh();await self.b.cast_pet_positive(self.b.intent(request_id='self18'))
        with self.assertRaises(ValueError):await self.submit()

    async def test_shared_cooldown_owner_and_other_skills_and_busy_gates(self):
        for busy in (lambda b:setattr(b,'asset_busy',True),lambda b:setattr(b,'skill_intent',object()),
                     lambda b:setattr(b,'inventory_intent',object()),lambda b:setattr(b.dialog_session,'uncertain',True)):
            self.fresh();busy(self.b)
            with self.assertRaises(ValueError):await self.submit()
            self.assertEqual(self.b.client.attempts,[])
        self.fresh();await self.submit();self.b.result(h.alarm(0,kind=0))
        key=self.b._pet_target_cd_key(self.obj['caster'])
        self.assertEqual(self.b._pet_target_cooldowns[key],6000.25)
        with self.assertRaises(ValueError):await self.b.cast_pet_positive(self.b.intent(request_id='owner-after-self'))
        with self.assertRaises(ValueError):await self.submit(request_id='self-again')
        await self.b.cast_pet_positive(self.self_intent(1,'other-caster'))
        self.b.result(h.alarm(0,slot=1,kind=1))
        self.fresh();await self.b.cast_pet_positive(self.b.intent(request_id='owner-first'))
        self.b.result(h.alarm(0))
        with self.assertRaises(ValueError):await self.submit()

    async def test_write_lock_rechecks_identity_source_context_and_zero_cd(self):
        changes=(lambda b:b.pet(h.pet_packet(resource=278,level=35,mp=40)),
                 lambda b:b.pet(b'\x53\x00'),lambda b:setattr(b,'epoch',8),
                 lambda b:setattr(b,'entry_generation',4),lambda b:setattr(b,'world',deepcopy(b.world)),
                 lambda b:setattr(b.client,'zone',h.Client().zone),lambda b:b.world['player'].update(hp=0),
                 lambda b:b.latest[1].update(target=[4,4]),lambda b:setattr(b,'config_allowed',False),
                 lambda b:setattr(b,'asset_busy',True),lambda b:b.pet(h.delta(value=15)))
        for change in changes:
            self.fresh();client,lock,task=await self.queued();change(self.b);lock.release()
            receipt=await task
            self.assertEqual(receipt['status'],'unconfirmed');self.assertIsNone(receipt['write_started_ms'])
            self.assertEqual(client.zone.writer.frames,[]);self.assertEqual(self.b._pet_target_cooldowns,{})

    async def test_queued_owner_effect_change_does_not_invalidate_self_write(self):
        client,lock,task=await self.queued()
        self.b.effect(h.effect(skill=7));self.b.pet(h.delta(value=47))
        with patch('pet_positive_session.now',return_value=2500.5):lock.release();receipt=await task
        self.assertEqual(receipt['expected']['mp'],47);self.assertEqual(receipt['started_ms'],1000.25)
        self.assertEqual(receipt['write_started_ms'],2500.5);self.assertEqual(receipt['cooldown_until'],7500.5)
        self.assertEqual(len(client.zone.writer.frames),1)
        self.b.pet(h.delta(value=31));self.b.result(h.alarm(kind=0))
        self.assertEqual(self.b.result()['status'],'result_observed')

    async def test_pending_recall_replacement_combat_and_disconnect_seal_once(self):
        for change in (lambda b:b.pet(b'\x53\x00'),lambda b:b.pet(h.pet_packet(resource=278,level=35,mp=40)),
                       lambda b:b.pet_positive_combat('4:37'),lambda b:b.pet_target_attack(0),
                       lambda b:b.set_phase('offline')):
            self.fresh();await self.submit();change(self.b);self.b.check_pet_positive_continuity()
            self.assertEqual(self.b.result()['status'],'unconfirmed')
            before=self.b.result();self.b.check_pet_positive_continuity()
            self.assertEqual(self.b.result(),before)
            self.b.result(h.alarm(kind=0));self.assertEqual(self.b.result()['status'],'unconfirmed')

    async def test_results_malformed_and_debit_conflicts_recover_without_retry(self):
        for raw,expected in ((0,'failed'),(2,'rejected'),(4,'rejected'),(6,'rejected'),(9,'rejected'),(3,'unconfirmed')):
            self.fresh();await self.submit();self.b.result(h.alarm(raw,kind=0))
            self.assertEqual(self.b.result()['status'],expected)
        for order in ('mp_first','alarm_first'):
            self.fresh();await self.submit()
            if order=='mp_first':self.b.pet(h.delta(value=24))
            self.b.result(h.alarm(14,kind=0))
            if order=='alarm_first':self.b.pet(h.delta(value=24))
            self.assertEqual(self.b.result()['status'],'resisted')
        for change in (lambda b:b.pet(h.delta(value=30)),lambda b:b.pet(h.delta(index=13,value=101)),
                       lambda b:b.result(b'\x99'),lambda b:(b.pet(h.delta(value=24)),b.pet(h.delta(value=8)))):
            self.fresh();await self.submit();change(self.b)
            self.assertEqual(self.b.result()['status'],'unconfirmed')
            self.assertTrue(self.b.client.zone.writer.aborted);self.assertEqual(len(self.b.client.zone.writer.frames),1)

    async def test_stale_foreign_and_partial_only_timeout_then_history(self):
        for partial in ('mp','alarm','none'):
            self.fresh();await self.submit();old=self.b.client
            self.b.observe_pet_positive_alarm(h.alarm(kind=0)) # write-floor event
            self.b.result(h.alarm(slot=1,kind=0));self.b.result(h.alarm(kind=1))
            self.b.pet(h.delta(slot=1,value=24))
            self.assertFalse(self.b.result()['mp_observed']);self.assertFalse(self.b.result()['result_observed'])
            if partial=='mp':self.b.pet(h.delta(value=24))
            elif partial=='alarm':self.b.result(h.alarm(kind=0))
            self.assertEqual(self.b.result()['status'],'pending')
            with patch('pet_positive_session.REPLY_TIMEOUT',0):await self.b._pet_positive_expire(self.b._pet_positive_pending)
            self.assertEqual(self.b.result()['status'],'unconfirmed')
            self.b.relogin();self.b.check_shop_idle()
            self.assertTrue(self.b.result()['prior_session'])
            self.b.result(h.alarm(kind=0));self.b.pet(h.delta(value=24))
            self.assertEqual(self.b.result()['status'],'unconfirmed')
            with self.assertRaises(ValueError):await self.submit()
            self.assertEqual(len(old.zone.writer.frames),1);self.assertEqual(self.b.client.zone.writer.frames,[])


if __name__=='__main__':unittest.main()
