"""Root integration: real private sender, standalone dispatch and reducers only."""
import _paths
import asyncio
from copy import deepcopy
from itertools import permutations
import struct
from types import MethodType
import unittest
from client import GameClient,Connection,ProtocolError
from protocol import crypt
from test_guarded_transport import MemoryWriter
from test_owner_pet_session import packet,delta
from test_pet_positive_session import alarm,effect
import test_pet_positive_integration as owner_fixture

class OtherClientTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        c=GameClient(None,None,lambda *a:None);z=Connection(None,MemoryWriter(),0,'zone',c.trace)
        c.zone=c._self_heal_zone=z;c._self_heal_identity=b'FAKE!';return c,z
    async def test_six_pairs_use_private_identity_and_callback_inside_real_write_lock(self):
        for source,target in permutations(range(3),2):
            c,z=self.make();calls=[]
            def started():
                self.assertTrue(z.lock.locked());self.assertFalse(z.writer.frames);calls.append(True)
            await z.lock.acquire()
            task=asyncio.create_task(c.send_pet_positive_other(22,source,target,guard=lambda:True,on_write_started=started))
            await asyncio.sleep(0);self.assertFalse(calls);z.lock.release();await task
            self.assertEqual(calls,[True]);wire,=z.writer.frames
            self.assertEqual(crypt(wire[3:],wire[2],z.mix)[4:],bytes((0x98,source,18,target,22,0))+b'FAKE!')
    async def test_queued_connection_identity_or_target_permission_revocation_is_zero_write(self):
        for revoke in ('connection','identity','target'):
            c,z=self.make();allowed=True;calls=[];await z.lock.acquire()
            task=asyncio.create_task(c.send_pet_positive_other(22,0,1,guard=lambda:allowed,on_write_started=lambda:calls.append(1)))
            await asyncio.sleep(0)
            if revoke=='connection':c.zone=None
            elif revoke=='identity':c._self_heal_identity=bytes(bytearray(b'FAKE!'))
            else:allowed=False
            z.lock.release()
            with self.assertRaises(ProtocolError):await task
            self.assertFalse(calls);self.assertFalse(z.writer.frames)
    async def test_invalid_pair_and_callback_failure_never_send_or_expose_identity(self):
        for entity,source,target in ((22,0,0),(22,0,3),(22,True,1),(22,0,True),(1024,0,1)):
            c,z=self.make()
            with self.assertRaises(ValueError):
                await c.send_pet_positive_other(entity,source,target,guard=lambda:True,on_write_started=lambda:None)
            self.assertFalse(z.writer.frames)
        c,z=self.make()
        def fail():raise ValueError('FAKE!')
        with self.assertRaises(ProtocolError) as caught:
            await c.send_pet_positive_other(22,0,1,guard=lambda:True,on_write_started=fail)
        self.assertEqual(str(caught.exception),'Pet-positive-other send failed')
        self.assertIsNone(caught.exception.__context__);self.assertFalse(z.writer.frames)

class OtherIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await owner_fixture.PetPositiveIntegrationTests.asyncSetUp(self)
        raw=bytearray(packet(storage=0,slot=1));struct.pack_into('<H',raw,3,208);struct.pack_into('<H',raw,36,20)
        self.target_packet=bytes(raw);await self.b.on_packet(self.target_packet,111)
        self.b.client.send_pet_positive_other=MethodType(GameClient.send_pet_positive_other,self.b.client)
        target=self.b.world['pets']['0:1'];self.obj['target'].update(kind=1,**{k:target[k] for k in ('generation','resource','level')})
        self.obj['request_id']='production-positive18-other';self.frames.clear()
    asyncTearDown=owner_fixture.PetPositiveIntegrationTests.asyncTearDown
    use=owner_fixture.PetPositiveIntegrationTests.use
    result=owner_fixture.PetPositiveIntegrationTests.result
    async def test_real_dispatch_matching_two_facts_and_target_mp_never_proves_caster_cost(self):
        owner=deepcopy(self.b.world['player']);effects=deepcopy(self.b.world['skill_effects'])
        r=await self.use();self.assertEqual((r['kind'],r['status']),('pet_positive_other','pending'))
        self.assertEqual(len(self.frames),1)
        await self.b.on_packet(delta(active=1,index=11,value=0),120)
        await self.b.on_packet(alarm(owner=self.obj['target']['id'],kind=1),121)
        await self.b.on_packet(effect(owner=self.obj['target']['id']),122)
        self.assertEqual(self.result()['status'],'pending')
        await self.b.on_packet(delta(active=0,index=11,value=self.mp-16),123)
        result=self.result();self.assertEqual(result['status'],'result_observed');self.assertFalse(result['effect_observed'])
        self.assertEqual(result['target'],self.obj['target']);self.assertEqual(self.b.world['player']['stats'],owner['stats'])
        self.assertEqual((await self.use())['status'],'result_observed');self.assertEqual(len(self.frames),1)
        wrong=deepcopy(self.obj);wrong['target']=dict(kind=3,id=self.obj['target']['id'],entry_generation=self.obj['target']['entry_generation'])
        with self.assertRaises(ValueError):await self.b.api_post('/api/skill/pet-positive',wrong)
    async def test_real_queued_target_replacement_revokes_before_sender_callback(self):
        z=self.b.client.zone;await z.lock.acquire();task=asyncio.create_task(self.use())
        await asyncio.sleep(0);await asyncio.sleep(0)
        await self.b.on_packet(self.target_packet,120);z.lock.release();await task
        self.assertFalse(self.frames);self.assertEqual(self.result()['status'],'unconfirmed')
        self.assertIsNone(self.result()['write_started_ms'])
    async def test_pending_target_removal_recovers_once_and_frozen_receipt_cannot_rebind(self):
        await self.use();target=deepcopy(self.obj['target'])
        await self.b.on_packet(bytes((0x53,1)),120)
        self.assertEqual(self.result()['status'],'unconfirmed');self.assertEqual(self.result()['target'],target)
        self.assertTrue(self.aborted);self.assertEqual(len(self.frames),1)
