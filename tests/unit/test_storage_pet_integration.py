"""Root HTTP/current packet/owner lifecycle pet transfers; synthetic transport."""
import _paths
from copy import deepcopy
import struct
import unittest

import test_storage_integration as fixture
from test_storage_pet import raw
from test_storage_pet_detail import catalog as pet_catalog
from pet_snapshot import PetSnapshot


class PetStorageIntegration(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.StorageIntegrationTests.asyncSetUp
    asyncTearDown=fixture.StorageIntegrationTests.asyncTearDown

    async def packet(self,body):
        await self.b.on_packet(body,100+self.b.skill_rx_seq)

    async def opened(self,with_pet=False,request_id='pet-open'):
        await self.b.api_post('/api/storage/open',dict(epoch=self.b.epoch,request_id=request_id,
                npc_key='5:7',expected_resource=84))
        body=pet_catalog() if with_pet else bytes.fromhex('f8090014001400')+struct.pack('<I',99)
        await self.packet(body)

    async def prepare(self):
        b=self.b
        b.world['player'].update(name='arlen1707',type=0,gold=9100,hp=100,max_hp=100,status=0)
        b.world.update(skills_snapshot_complete=True,skills=[],skill_points=1,
                       quests={},quests_snapshot_complete=True,initial_sections={})
        b.seen.update({0x66,0x4a,0x46,0x44,0xce})
        b.pet_snapshot=PetSnapshot();b.reset_owner_pet_entry()
        b.gold_context=(b.epoch,b.client,b.world)
        for slot in range(6):await self.packet(b'\x67'+bytes.fromhex(raw(slot=slot)))
        await self.packet(b'\x68\x00\x00')
        await self.opened()
        return self.intent('deposit',5,'pet-deposit')

    def intent(self,direction,slot,request_id):
        f=self.b.storage_session_view()
        if direction=='deposit':
            row=self.b.world['pets']['1:'+str(slot)]
            expected={k:row[k] for k in ('record_hex','generation','projection_revision')}
        else:
            row=f['state']['pet_details'][str(slot)]
            expected={k:row[k] for k in ('record_hex','raw_hash')}
        return dict(epoch=self.b.epoch,request_id=request_id,session_id=f['session_id'],
                    generation=f['generation'],revision=f['state']['revision'],direction=direction,
                    source_slot=slot,expected_source=expected)

    async def deposit(self,obj):
        await self.b.api_post('/api/storage/pet',obj)
        await self.packet(b'\xf8\x07\x01\x00'+bytes.fromhex(raw(slot=5)))
        await self.packet(b'\x91\x05')

    async def test_actual_router_owner_dual_roundtrip_and_independent_detail(self):
        obj=await self.prepare();before=deepcopy(self.b.world['inventory'])
        await self.b.api_post('/api/storage/pet',obj)
        self.assertEqual(self.sent[-1],bytes.fromhex('f707060105'))
        for gate in (self.b.check_shop_idle,self.b._pet_summon_other_idle,self.b._pet_revive_other_idle):
            with self.assertRaises(ValueError):gate()
        await self.packet(b'\xf8\x07\x01\x00'+bytes.fromhex(raw(slot=5)))
        self.assertFalse(self.b.storage_state.complete)
        self.assertIn('1:5',self.b.world['pets'])
        self.assertTrue(self.b.storage_pet_operation_view()['destination_observed'])
        await self.packet(b'\x91\x05')
        self.assertNotIn('1:5',self.b.world['pets'])
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'confirmed')
        self.assertEqual(self.b.state()['storage_pet_operation']['kind'],'storage_pet')
        sent=len(self.sent)
        self.assertEqual((await self.b.api_post('/api/storage/pet',obj))['status'],'confirmed')
        self.assertEqual(len(self.sent),sent)
        await self.opened(True,'after-deposit')
        f=self.b.storage_session_view()
        await self.b.api_post('/api/storage/pet_detail',dict(epoch=self.b.epoch,request_id='actual-pet-detail',
            session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],
            slot=0,expected=f['state']['catalog']['pets']['0']))
        await self.packet(b'\xf8\x07\x08\x00'+bytes.fromhex(raw(2,0)))
        obj=self.intent('withdraw',0,'pet-withdraw')
        await self.b.api_post('/api/storage/pet',obj)
        self.assertEqual(self.sent[-1],bytes.fromhex('f707060200'))
        actual=bytearray.fromhex(raw(slot=5));actual[96]^=1
        await self.packet(b'\x67'+actual)
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'pending')
        self.assertEqual(self.b.storage_pet_operation_view()['destination_record_hex'],actual.hex())
        self.assertFalse(self.aborted)
        await self.packet(b'\xf8\x07\x00\x00')
        op=self.b.storage_pet_operation_view()
        self.assertEqual((op['status'],op['target_slot']),('confirmed',5))
        self.assertEqual(self.b.world['pets']['1:5']['record_hex'],actual.hex())
        self.assertEqual(self.b.world['inventory'],before)
        self.assertEqual(self.b.world['player']['gold'],9100)
        self.assertFalse(self.b.storage_state.complete)

    async def test_normal_logout_clears_private_pet_history_in_real_host(self):
        obj=await self.prepare();await self.b.api_post('/api/storage/pet',obj)
        await self.packet(b'\xf8\x07\x06')
        self.assertEqual(len(self.b.storage_pet_requests),1)
        await self.b.logout()
        self.assertEqual(self.b.phase,'offline')
        self.assertEqual(self.b.storage_pet_requests,{})
        self.assertIsNone(self.b._storage_pet_result)
        self.assertIsNone(self.b._storage_pet_character)
        self.assertIsNone(self.b.storage_pet_pending)

    async def test_refusal_stays_pet_domain_and_no_asset_prediction(self):
        obj=await self.prepare();before=deepcopy(self.b.world['pets'])
        await self.b.api_post('/api/storage/pet',obj);await self.packet(b'\xf8\x07\x05')
        op=self.b.storage_pet_operation_view()
        self.assertEqual((op['status'],op['raw_result']),('rejected',5))
        self.assertIsNone(self.b.storage_gold_operation_view());self.assertIsNone(self.b.storage_operation_view())
        self.assertEqual(self.b.world['pets'],before);self.b.check_storage_idle()

    async def test_full68_is_not_pet_source_confirmation(self):
        obj=await self.prepare();await self.b.api_post('/api/storage/pet',obj)
        await self.packet(b'\xf8\x07\x01\x00'+bytes.fromhex(raw(slot=5)))
        await self.packet(b'\x68\x00\x00')
        op=self.b.storage_pet_operation_view()
        self.assertEqual(op['status'],'unconfirmed');self.assertFalse(op['source_observed'])
        self.assertTrue(op['destination_observed']);self.assertTrue(self.aborted)
        self.assertIn('1:5',self.b.world['pets'])

    async def test_unrelated_real_balance_update_conflicts_without_refund(self):
        obj=await self.prepare();await self.b.api_post('/api/storage/pet',obj)
        await self.packet(b'\xbe'+struct.pack('<I',9000))
        self.assertEqual(self.b.world['player']['gold'],9000)
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'conflict')
        self.assertTrue(self.aborted)

    async def test_variant1_supported_but_stale_projection_or_extra_field_never_send(self):
        obj=await self.prepare();sent=len(self.sent)
        self.assertEqual(self.b.world['pets']['1:5']['variant'],1)
        for bad in (dict(obj,quantity=1),dict(obj,expected_source=dict(obj['expected_source'],generation=999))):
            with self.assertRaises(ValueError):await self.b.api_post('/api/storage/pet',bad)
        self.assertEqual(len(self.sent),sent)
        await self.deposit(obj)
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'confirmed')


if __name__=='__main__':unittest.main()
