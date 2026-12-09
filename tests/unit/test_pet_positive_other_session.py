"""T1087 real reducers and Connection lock, no live I/O or config cache."""
import _paths
import asyncio
from copy import deepcopy
from itertools import permutations
import unittest
from unittest.mock import patch
import test_pet_positive_session as h
from pet_positive_skill import other_profile, pet_positive_other_request
from protocol import crypt


class Client(h.Client):
    async def send_pet_positive_other(self, entity_id, slot, target_slot, *, guard=None, on_write_started=None):
        self.attempts.append((entity_id,slot,target_slot));self.entered.set()
        def final_guard():
            if not guard():return False
            on_write_started()
            return True
        await self._send_self_skill_guarded(entity_id,final_guard,
            lambda owner,identity:pet_positive_other_request(slot,target_slot,owner,identity),'PetPositiveOther')


class Owner(h.Owner):
    def __init__(self):
        super().__init__()
        self.client.__class__=Client
        # This target has no caster profile, no skill18 and no MP requirement.
        self.pet(h.pet_packet(slot=1,resource=208,level=20,mp=0))


class OtherSessionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=h.PetPositiveSessionTests.asyncSetUp
    asyncTearDown=h.PetPositiveSessionTests.asyncTearDown
    submit=h.PetPositiveSessionTests.submit
    queued=h.PetPositiveSessionTests.queued

    def fresh(self):
        self.b=Owner();self.owners.append(self.b);self.obj=self.intent()

    def intent(self,slot=0,target_slot=1,request_id='other18'):
        obj=self.b.intent(slot,request_id)
        row=self.b.world['pets'][f'0:{target_slot}']
        obj['target']=dict(kind=target_slot,id=12,entry_generation=self.b.entry_generation,
            **{k:row[k] for k in ('generation','resource','level')})
        return obj

    async def test_explicit_capability_current_targets_and_no_target_profile_mp_gate(self):
        view=self.b.pet_positive_capability_view()
        self.assertEqual([r['caster']['slot'] for r in view['other_pet_casters']],[0,2])
        row=view['other_pet_casters'][0]
        self.assertEqual(row['profile'],other_profile(self.obj['caster']))
        self.assertEqual(row['targets'],[self.obj['target'],self.intent(target_slot=2)['target']])
        row['targets'][0]['resource']=999
        self.assertEqual(self.b.pet_positive_capability_view()['other_pet_casters'][0]['targets'][0]['resource'],208)
        self.b.invalidate_skill_effects()
        self.assertEqual(self.b.pet_positive_capability_view()['casters'],[])
        await self.submit();self.b.result(h.alarm(0,kind=1))
        self.assertEqual(self.b.result()['status'],'failed')
        self.fresh();self.b.pet(h.delta(slot=1,index=10,value=0));self.b.pet(b'\x53\x02')
        self.assertEqual(self.b.pet_positive_capability_view()['other_pet_casters'],[])
        self.fresh();self.b.config_allowed=False
        self.assertEqual(self.b.pet_positive_capability_view(),dict(casters=[],self_casters=[],other_pet_casters=[]))

    async def test_both_orders_all_pairs_and_true_sender_boundary(self):
        for source,dest in permutations(range(3),2):
            for order in ('mp_first','alarm_first'):
                self.fresh()
                if source==1:self.b.pet(h.pet_packet(slot=1,resource=278,level=35,mp=40))
                self.obj=self.intent(source,dest)
                before=deepcopy(self.b.world)
                receipt=await self.submit()
                self.assertEqual(receipt['kind'],'pet_positive_other')
                self.assertEqual(self.b.client.attempts,[(12,source,dest)])
                self.assertEqual(self.b.world,before)
                if order=='mp_first':self.b.pet(h.delta(slot=source,value=24))
                self.b.result(h.alarm(slot=source,kind=dest))
                if order=='alarm_first':self.b.pet(h.delta(slot=source,value=24))
                self.assertEqual(self.b.result()['status'],'result_observed')
                self.assertFalse(self.b.result()['effect_observed'])
                self.assertEqual(self.b.result()['target'],self.obj['target'])
                self.assertEqual(self.b.world['skill_effects'],before['skill_effects'])
                self.assertEqual(len(self.b.client.zone.writer.frames),1)
                wire,=self.b.client.zone.writer.frames
                self.assertEqual(crypt(wire[3:],wire[2],self.b.client.zone.mix)[4:],
                    bytes((0x98,source,18,dest,12,0))+b'ABCDE')

    async def test_target_eight_nine_cells_and_owner_distance_is_not_substitute(self):
        self.b.latest[1].update(cell=[30,40],target=[30,40])
        self.b.latest[2].update(cell=[38,48],target=[38,48])
        await self.submit();self.b.result(h.alarm(0,kind=1))
        self.assertEqual(self.b.result()['status'],'failed')
        self.fresh();self.b.latest[1].update(cell=[3,4],target=[3,4])
        self.b.latest[2].update(cell=[12,4],target=[12,4])
        self.b.latest[0].update(cell=[12,4],target=[12,4])
        with self.assertRaises(ValueError):await self.submit()
        self.assertEqual(self.b.client.attempts,[])
        for actor in (0,1,2):
            for change in ({'target':[4,4]},{'position_valid':False},{'position_requires_resync':True},{'generation':True}):
                self.fresh();self.b.latest[actor].update(change)
                with self.assertRaises(ValueError):await self.submit()
                self.assertEqual(self.b.client.attempts,[])

    async def test_strict_target_shapes_types_identities_and_current_lifecycle(self):
        for key in self.obj['target']:
            for value in (True,float(self.obj['target'][key]),None):
                with self.assertRaises(ValueError):await self.submit(target=self.obj['target']|{key:value})
        for change in ({'kind':0},{'kind':3},{'id':13},{'generation':99},{'resource':278},
                       {'level':21},{'entry_generation':4},{'extra':1}):
            with self.assertRaises(ValueError):await self.submit(target=self.obj['target']|change)
        self.assertEqual(self.b._pet_positive_requests,{})
        self.assertEqual(self.b.client.attempts,[])
        for change in (lambda b:b.pet(h.delta(slot=1,index=10,value=0)),
                       lambda b:b.pet(b'\x53\x01'),
                       lambda b:b.world['pets']['0:1'].update(stats_current=False),
                       lambda b:b.world['pets']['0:1'].update(variant=1),
                       lambda b:b.pet_target_attack(1)):
            self.fresh();change(self.b)
            with self.assertRaises(ValueError):await self.submit()
            self.assertEqual(self.b.client.attempts,[])

    async def test_queued_guard_both_identities_and_context_fail_zero_write(self):
        changes=(lambda b:b.pet(h.pet_packet(resource=278,level=35,mp=40)),
                 lambda b:b.pet(h.pet_packet(slot=1,resource=208,level=20,mp=0)),
                 lambda b:b.pet(b'\x53\x00'),lambda b:b.pet(b'\x53\x01'),
                 lambda b:b.pet(h.delta(slot=1,index=10,value=0)),
                 lambda b:b.latest[2].update(target=[4,4]),
                 lambda b:b.latest[2].update(cell=[4,4],target=[4,4]),
                 lambda b:b.latest[1].update(cell=[4,4],target=[4,4]),
                 lambda b:setattr(b,'epoch',8),lambda b:setattr(b,'entry_generation',4),
                 lambda b:setattr(b,'world',deepcopy(b.world)),
                 lambda b:setattr(b.client,'zone',h.Client().zone),
                 lambda b:setattr(b,'asset_busy',True),lambda b:setattr(b,'config_allowed',False),
                 lambda b:b.pet(h.delta(value=15)))
        for change in changes:
            self.fresh();client,lock,task=await self.queued();change(self.b);lock.release()
            result=await task
            self.assertEqual(result['status'],'unconfirmed');self.assertIsNone(result['write_started_ms'])
            self.assertEqual(client.zone.writer.frames,[]);self.assertEqual(self.b._pet_target_cooldowns,{})

    async def test_target_mp_changes_and_write_regen_do_not_change_attribution(self):
        client,lock,task=await self.queued()
        self.b.pet(h.delta(slot=1,value=60));self.b.pet(h.delta(value=47))
        self.b.effect(h.effect(skill=7))
        with patch('pet_positive_session.now',return_value=2500.5):lock.release();receipt=await task
        self.assertEqual(receipt['expected']['mp'],47)
        self.assertEqual(receipt['cooldown_until'],7500.5)
        self.b.pet(h.delta(slot=1,value=44));self.b.result(h.alarm(kind=1))
        self.assertEqual(self.b.result()['status'],'pending');self.assertFalse(self.b.result()['mp_observed'])
        self.b.world['player']['stats'][11]=14
        self.b.check_pet_positive_continuity()
        self.assertEqual(self.b.result()['status'],'pending')
        self.b.pet(h.delta(value=31))
        self.assertEqual(self.b.result()['status'],'result_observed')
        self.assertEqual(len(client.zone.writer.frames),1)

    async def test_pending_target_or_caster_lifecycle_motion_combat_disconnect_seal_once(self):
        for change in (lambda b:b.pet(b'\x53\x00'),lambda b:b.pet(b'\x53\x01'),
                       lambda b:b.pet(h.pet_packet(resource=278,level=35,mp=40)),
                       lambda b:b.pet(h.pet_packet(slot=1,resource=208,level=20,mp=0)),
                       lambda b:b.pet(h.delta(slot=1,index=10,value=0)),
                       lambda b:b.pet(h.delta(index=10,value=0)),
                       lambda b:b.latest[2].update(position_requires_resync=True),
                       lambda b:b.pet_target_attack(1),lambda b:b.pet_positive_combat('4:37'),
                       lambda b:b.set_phase('offline')):
            self.fresh();await self.submit();old=self.b.client;change(self.b)
            self.b.check_pet_positive_continuity()
            self.assertEqual(self.b.result()['status'],'unconfirmed')
            before=self.b.result();self.b.check_pet_positive_continuity()
            self.b.result(h.alarm(kind=1));self.assertEqual(self.b.result(),before)
            self.assertEqual(len(old.zone.writer.frames),1)
            self.assertLessEqual(sum(e['type']=='pet_positive_operation' and
                e['operation']['status']=='unconfirmed' for e in self.b.events if e.get('operation')),2)

    async def test_shared_request_id_cooldown_business_locks_and_terminal_freeze(self):
        a,b=await asyncio.gather(self.submit(),self.submit())
        self.assertEqual(a,b);self.assertEqual(len(self.b.client.zone.writer.frames),1)
        for obj in (self.intent(target_slot=2),self.b.intent(request_id='other18'),
                    self.intent(request_id='different')):
            with self.assertRaises(ValueError):await self.b.cast_pet_positive(obj)
        self.b.result(h.alarm(0,kind=1));before=self.b.result()
        self.b.pet(b'\x53\x01');self.assertEqual(self.b.result(),before)
        for obj in (self.intent(target_slot=2,request_id='next-target'),self.b.intent(request_id='owner')):
            with self.assertRaises(ValueError):await self.b.cast_pet_positive(obj)
        await self.b.cast_pet_positive(self.intent(slot=2,target_slot=0,request_id='other-caster'))
        self.b.result(h.alarm(0,slot=2,kind=0))
        for change in (lambda b:setattr(b,'asset_busy',True),lambda b:setattr(b,'skill_intent',object()),
                       lambda b:setattr(b,'inventory_intent',object()),lambda b:setattr(b.dialog_session,'uncertain',True)):
            self.fresh();change(self.b)
            with self.assertRaises(ValueError):await self.submit()
            self.assertEqual(self.b.client.attempts,[])
        for attr in ('_pet_target_requests','skill_requests'):
            self.fresh();getattr(self.b,attr)['other18']={}
            with self.assertRaises(ValueError):await self.submit()

    async def test_results_two_orders_missing_evidence_and_recovery_history(self):
        for raw,status in ((0,'failed'),(2,'rejected'),(4,'rejected'),(6,'rejected'),(9,'rejected'),(3,'unconfirmed'),(5,'unconfirmed')):
            self.fresh();await self.submit();self.b.result(h.alarm(raw,kind=1))
            self.assertEqual(self.b.result()['status'],status)
        for order in ('mp_first','alarm_first'):
            self.fresh();await self.submit()
            if order=='mp_first':self.b.pet(h.delta(value=24))
            self.b.result(h.alarm(14,kind=1))
            if order=='alarm_first':self.b.pet(h.delta(value=24))
            self.assertEqual(self.b.result()['status'],'resisted')
        for partial in ('mp','alarm','none'):
            self.fresh();await self.submit();old=self.b.client
            self.b.result(h.alarm());self.b.result(h.alarm(slot=1,kind=1))
            self.b.effect();self.b.pet(h.delta(slot=2,value=24))
            if partial=='mp':self.b.pet(h.delta(value=24))
            if partial=='alarm':self.b.result(h.alarm(kind=1))
            self.assertEqual(self.b.result()['status'],'pending')
            with patch('pet_positive_session.REPLY_TIMEOUT',0):await self.b._pet_positive_expire(self.b._pet_positive_pending)
            self.assertEqual(self.b.result()['status'],'unconfirmed');self.assertTrue(old.zone.writer.aborted)
            self.b.relogin();self.b.check_shop_idle()
            self.b.result(h.alarm(kind=1));self.b.pet(h.delta(value=24))
            self.assertEqual(self.b.result()['status'],'unconfirmed')
            with self.assertRaises(ValueError):await self.submit()
            self.assertEqual(len(old.zone.writer.frames),1);self.assertEqual(self.b.client.zone.writer.frames,[])
        for change in (lambda b:b.pet(h.delta(value=30)),lambda b:b.result(b'\x99'),
                       lambda b:(b.pet(h.delta(value=24)),b.pet(h.delta(value=8))),
                       lambda b:(b.pet(h.delta(value=24)),b.result(h.alarm(0,kind=1)))):
            self.fresh();await self.submit();change(self.b)
            self.assertEqual(self.b.result()['status'],'unconfirmed');self.assertTrue(self.b.client.zone.writer.aborted)

    async def test_self_other_modes_share_id_cd_and_one_recovery(self):
        self_obj=self.b.intent(request_id='other18')
        self_obj['target'].update(kind=0,generation=self.obj['caster']['generation'])
        await self.submit()
        with self.assertRaises(ValueError):await self.b.cast_pet_positive(self_obj)
        self.b.result(h.alarm(0,kind=1));self_obj['request_id']='self-after-other'
        with self.assertRaises(ValueError):await self.b.cast_pet_positive(self_obj)
        self.fresh();self_obj=self.b.intent(request_id='self-first')
        self_obj['target'].update(kind=0,generation=self.obj['caster']['generation'])
        await self.b.cast_pet_positive(self_obj);self.b.result(h.alarm(0,kind=0))
        with self.assertRaises(ValueError):await self.submit()
        self.fresh();await self.submit();writer=self.b.client.zone.writer
        with patch.object(writer,'abort',wraps=writer.abort) as abort:
            self.b.pet(b'\x53\x01')
            self.b.check_pet_positive_continuity()
            self.b._pet_positive_recover(self.b._pet_positive_pending)
            with patch('pet_positive_session.REPLY_TIMEOUT',0):
                await self.b._pet_positive_expire(self.b._pet_positive_pending)
            self.assertEqual(abort.call_count,1)


if __name__=='__main__':unittest.main()
