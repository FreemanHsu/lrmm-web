"""Real standalone dispatch, private sender and authoritative reducers; offline."""
import _paths
import asyncio,struct,unittest,json
from copy import deepcopy
from types import MethodType
import test_pet_summon_session as fixture
from test_owner_pet_session import packet,delta
from test_pet_positive_session import alarm,effect
from client import GameClient
import standalone

class PetPositiveIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        raw=bytearray(packet(storage=0,slot=0));struct.pack_into('<H',raw,3,278);struct.pack_into('<H',raw,36,35)
        await self.b.on_packet(bytes(raw),110)
        c=self.b.client;c._self_heal_zone=c.zone;c._self_heal_identity=b'FAKE!'
        c._send_self_skill_guarded=MethodType(GameClient._send_self_skill_guarded,c)
        c.send_pet_positive=MethodType(GameClient.send_pet_positive,c)
        self.b.world['player']['effects']=[];self.b.reset_skill_effect_entry()
        pet=self.b.world['pets']['0:0'];owner=self.b.world['player']['entity_id']
        self.obj=dict(epoch=self.b.epoch,request_id='production-positive18',caster=dict(slot=0,generation=pet['generation'],resource=278,level=35),target=dict(kind=3,id=owner,entry_generation=self.b.entry_generation),expected=dict(skill=18,level=3,mp_cost=16))
        self.mp=pet['stats'][11];self.frames.clear()
    asyncTearDown=fixture.PetSummonSessionTests.asyncTearDown
    async def use(self):return await self.b.api_post('/api/skill/pet-positive',deepcopy(self.obj))
    def result(self):return self.b.state()['pet_positive_operation']
    async def notice(self,kind):
        owner=self.obj['target']['id']
        b={'mp':delta(active=0,index=11,value=self.mp-16),'99':alarm(owner=owner),'45':effect(owner=owner),'end':effect(owner=owner,skill=7,action=1)}[kind]
        await self.b.on_packet(b,120+self.b.skill_rx_seq)
    async def test_real_three_proofs_and_shared_asset_gates(self):
        owner=deepcopy(self.b.world['player']['stats'])
        r=await self.use();self.assertEqual(r['status'],'pending');self.assertEqual(len(self.frames),1)
        self.assertEqual(r['cooldown_until'],r['write_started_ms']+5000)
        for gate in (self.b.check_skill_idle,self.b.check_shop_idle,self.b.check_storage_shared_idle,self.b._starter_reward_other_idle):
            with self.assertRaises(ValueError):gate()
        await self.notice('mp');await self.notice('99');self.assertEqual(self.result()['status'],'pending');await self.notice('45')
        self.assertEqual(self.result()['status'],'confirmed');self.assertEqual(self.b.world['player']['stats'],owner)
        self.assertEqual(self.b.world['pets']['0:0']['stats'][11],self.mp-16)
        self.assertIn(dict(skill=18,effect=5),self.b.world['skill_effects']['effects'])
        self.assertEqual((await self.use())['status'],'confirmed');self.assertEqual(len(self.frames),1)
    async def test_end_before_late_mp_confirms_history_without_reopening_effect(self):
        await self.use();await self.notice('99');await self.notice('45');await self.notice('end');await self.notice('mp')
        self.assertEqual(self.result()['status'],'confirmed');self.assertNotIn(dict(skill=18,effect=5),self.b.world['skill_effects']['effects'])
        self.assertEqual(len(self.frames),1)
    async def test_stale_entry_and_cross_family_id_never_send(self):
        self.obj['target']['entry_generation']+=1
        with self.assertRaises(ValueError):await self.use()
        self.assertFalse(self.frames);self.obj['target']['entry_generation']-=1
        await self.use()
        for path in ('pet-target','self-heal','owner-cleanse','fireball'):
            with self.assertRaisesRegex(ValueError,'操作编号'):await self.b.api_post('/api/skill/'+path,{'request_id':self.obj['request_id']})
        self.assertEqual(len(self.frames),1)
    async def test_queued_request_revoked_by_effect_change_writes_nothing(self):
        z=self.b.client.zone;await z.lock.acquire()
        task=asyncio.create_task(self.use());await asyncio.sleep(0);await asyncio.sleep(0)
        r=self.result();self.assertIsNotNone(r);self.assertIsNone(r['write_started_ms']);self.assertEqual(r['cooldown_until'],0)
        await self.notice('45');z.lock.release();await task
        self.assertFalse(self.frames);self.assertEqual(self.result()['status'],'unconfirmed');self.assertIsNone(self.result()['write_started_ms'])
    async def test_capture_growth_sp_and_entry_generation(self):
        self.assertEqual(self.b.state()['entry_generation'],self.b.entry_generation)
        self.b.capture_packets=True;body=b'\x46'+struct.pack('<H',91)
        await self.b.on_packet(body,123)
        rows=[json.loads(s) for s in (standalone.RUNTIME/'transition-packets.ndjson').read_text().splitlines()]
        self.assertIn(dict(epoch=self.b.epoch,received_ms=123,data=body.hex()),rows)
        self.assertEqual(self.b.world['skill_points'],91)
