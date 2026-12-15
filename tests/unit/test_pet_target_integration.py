"""Production dispatcher/API with real Connection, synthetic pets and target."""
import _paths
from copy import deepcopy
import struct,unittest
from types import MethodType
from client import GameClient
import test_pet_summon_session as fixture
from test_owner_pet_session import packet,delta


class PetTargetIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        raw=bytearray(packet(storage=0,slot=0));struct.pack_into('<H',raw,3,269);struct.pack_into('<H',raw,36,16)
        await self.b.on_packet(bytes(raw),110)
        c=self.b.client;c._self_heal_zone=c.zone;c._self_heal_identity=b'\0'*5
        c._send_self_skill_guarded=MethodType(GameClient._send_self_skill_guarded,c)
        c.send_pet_target_guarded=MethodType(GameClient.send_pet_target_guarded,c)
        cell=self.b.latest[1]['cell'];pet=self.b.world['pets']['0:0']
        self.b.world['entities']['4:23']=dict(key='4:23',kind=4,id=23,resource=1,entry_generation=900001,cell=[cell[0]+1,cell[1]],hp=100,max_hp=100,status=0)
        self.obj=dict(epoch=self.b.epoch,request_id='production-pet20',caster=dict(slot=0,generation=pet['generation'],resource=269,level=16),target=dict(kind=4,id=23,generation=900001,resource=1),expected=dict(skill=20,level=2,mp_cost=10))
        self.mp=pet['stats'][11];self.frames.clear()

    asyncTearDown=fixture.PetSummonSessionTests.asyncTearDown

    async def use(self):return await self.b.api_post('/api/skill/pet-target',deepcopy(self.obj))
    def result(self):return self.b.state()['pet_target_operation']
    async def alarm(self):
        await self.b.on_packet(struct.pack('<BHBHH',0x99,(4<<10)|23,1,20,0xbeef),120)

    async def test_high_owner_pet_target_does_not_alias_a_low_monster(self):
        self.b.world['player']['entity_id']=1024+23
        self.assertEqual((await self.use())['status'],'pending')
        await self.b.on_packet(struct.pack('<BHBHH',0x99,(4<<10)|23,14,20,0),120)
        self.assertEqual(self.result()['status'],'pending')
        await self.b.on_packet(delta(active=0,index=11,value=self.mp-10),125)
        self.assertEqual(self.result()['status'],'resisted')
        self.assertEqual(self.result()['target'],self.obj['target'])
        self.assertEqual(self.b.world['player']['entity_id'],1047)
        self.assertEqual(self.b.world['entities']['4:23']['hp'],100)
        self.assertEqual(len(self.frames),1)

    async def test_real_owner_reducer_and_alarm_confirm_without_owner_cd(self):
        owner=deepcopy(self.b.world['player']['stats']);self.b.skill_cooldown_until=10**15
        self.assertEqual((await self.use())['status'],'pending');self.assertEqual(len(self.frames),1)
        for gate in (self.b.check_skill_idle,self.b.check_shop_idle,self.b.check_storage_shared_idle,self.b._starter_reward_other_idle):
            with self.assertRaises(ValueError):gate()
        await self.b.on_packet(delta(active=0,index=11,value=self.mp-10),115)
        self.assertEqual(self.result()['status'],'pending');await self.alarm()
        self.assertEqual(self.result()['status'],'confirmed')
        self.assertEqual(self.b.world['pets']['0:0']['stats'][11],self.mp-10)
        self.assertEqual(self.b.world['player']['stats'],owner)
        self.assertEqual(self.b.skill_cooldown_until,10**15)
        self.assertEqual(len(self.frames),1)

    async def test_owner_mp_does_not_ack_pet_and_reverse_two_proofs(self):
        await self.use();await self.alarm()
        v=self.b.world['player']['stats'][11]
        await self.b.on_packet(delta(active=3,index=11,value=max(0,v-10)),121)
        self.assertEqual(self.result()['status'],'pending')
        await self.b.on_packet(delta(active=0,index=11,value=self.mp-10),122)
        self.assertEqual(self.result()['status'],'confirmed')

    async def test_actual_combat_packet_invalidates_pending_automatic_attribution(self):
        await self.use()
        await self.b.on_packet(struct.pack('<BHBHH',0x7b,(4<<10)|23,0,1,0),121)
        self.assertEqual(self.result()['status'],'unconfirmed')
        await self.alarm()
        self.assertEqual(self.result()['status'],'unconfirmed')

    async def test_known_pet_attack_history_disables_same_actor_until_new_entry(self):
        self.assertEqual(len(self.b.state()['pet_target_capabilities']['casters']),1)
        self.b.pet_target_attack(0)
        self.b.world['combat']['target']=None
        self.assertEqual(self.b.state()['pet_target_capabilities']['casters'],[])
        with self.assertRaises(ValueError):await self.use()
        self.assertFalse(self.frames)

    async def test_phase_ends_pending_and_late99_never_acknowledges(self):
        await self.use();self.b.set_phase('reconnecting');await self.alarm()
        self.assertEqual(self.result()['status'],'unconfirmed')
        self.assertEqual(len(self.frames),1)

    async def test_real_pet76_stationary_position_survives_and_can_cast(self):
        x,y=self.b.latest[1]['cell']
        await self.b.on_packet(struct.pack('<BBBBBBI',0x76,5,x,y,x,y,123),115)
        self.assertTrue(self.b.latest[1]['position_valid'])
        self.assertEqual(self.b.latest[1]['position_source'],'wire_76')
        self.assertEqual((await self.use())['status'],'pending')
        self.assertEqual(len(self.frames),1)

    async def test_moving_pet76_and_stationary_attacked_pet_remain_blocked(self):
        x,y=self.b.latest[1]['cell']
        await self.b.on_packet(struct.pack('<BBBBBBI',0x76,5,x,y,x+1,y,123),115)
        self.assertFalse(self.b.latest[1]['position_valid'])
        with self.assertRaises(ValueError):await self.use()
        self.b.pet_target_attack(0)
        await self.b.on_packet(struct.pack('<BBBBBBI',0x76,5,x,y,x,y,124),116)
        self.assertTrue(self.b.latest[1]['position_valid'])
        with self.assertRaises(ValueError):await self.use()
        self.assertFalse(self.frames)

if __name__=='__main__':unittest.main()
