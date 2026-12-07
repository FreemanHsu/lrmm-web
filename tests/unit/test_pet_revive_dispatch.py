"""Root real Standalone dispatch with archived entry and synthetic type4 traffic."""
import _paths
import copy
import struct
import unittest
import test_pet_entry_session as fixtures


class ReviveDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.PetEntrySession.asyncSetUp(self)
        for packet in self.packets:
            await self.b.on_packet(packet,100)
        b=self.b
        b.world['map']='057'
        b.world['player']['cell']=[119,110]
        b.latest[0].update(cell=[119,110],target=[119,110],position_valid=True)
        b.flags=[0]*(256*256);b.width=b.height=256
        self.npc=bytearray(15);self.npc[0]=0x6a
        struct.pack_into('<HH',self.npc,1,(5<<13)|(7<<3),28<<5)
        self.npc[6:8]=bytes((119,108))
        await b.on_packet(bytes(self.npc),101)
        async def send(body,guard):
            if not guard(): raise ValueError('Synthetic guard rejected')
            self.sent.append(body)
        b.client.send_guarded=send
        self.intent=dict(epoch=b.epoch,request_id='service-1',npc_key='5:7',expected_resource=28)

    async def asyncTearDown(self):
        await fixtures.PetEntrySession.asyncTearDown(self)

    async def test_open_routes_four_byte_reply_and_blocks_reverse_actions(self):
        b=self.b
        before=copy.deepcopy((b.world['pets'],b.world['inventory'],b.world['player']))
        result=await b.api_post('/api/pets/revive/open',self.intent)
        self.assertEqual(result['status'],'pending')
        self.assertEqual(self.sent[-1],bytes.fromhex('9b0700'))
        with self.assertRaises(ValueError):b.check_shop_idle()
        with self.assertRaises(ValueError):b._pet_summon_other_idle()
        await b.on_packet(bytes.fromhex('9c070064'),102)
        self.assertEqual(b.state()['pet_revive_service']['service']['tax_ratio_raw'],100)
        self.assertIsNone(b.shop_session.catalog)
        self.assertEqual((b.world['pets'],b.world['inventory'],b.world['player']),before)
        b.check_shop_idle();b._pet_summon_other_idle()
        sent=list(self.sent)
        await b.api_post('/api/pets/revive/close',dict(epoch=b.epoch,request_id='service-1'))
        self.assertEqual(self.sent,sent)
        self.assertIsNone(b.pet_revive_flow.service)

    async def test_same_resource_entity_replacement_cannot_inherit_pending(self):
        b=self.b
        await b.api_post('/api/pets/revive/open',self.intent)
        await b.on_packet(bytes(self.npc),102)
        self.assertTrue(b.pet_revive_flow.uncertain)
        self.assertEqual(b.pet_revive_flow.requests['service-1']['status'],'unconfirmed')
        self.assertFalse(b.ready)
        await b.on_packet(bytes.fromhex('9c070064'),103)
        self.assertIsNone(b.pet_revive_flow.service)

    async def test_shared_52_notice_invalidates_revive_window(self):
        b=self.b
        await b.api_post('/api/pets/revive/open',self.intent)
        await b.on_packet(bytes.fromhex('9c070064'),102)
        await b.on_packet(bytes.fromhex('520007'),103)
        self.assertIsNone(b.pet_revive_flow.service)
        self.assertFalse(b.pet_revive_flow.uncertain)
        self.assertEqual(self.sent.count(bytes.fromhex('9b0700')),1)

    async def test_ambiguous_pending_services_fail_without_applying_reply(self):
        b=self.b
        await b.api_post('/api/pets/revive/open',self.intent)
        b.shop_session.request('invalid-parallel',7,90)
        with self.assertRaisesRegex(ValueError,'Conflicting'):
            await b.on_packet(bytes.fromhex('9c070064'),102)
        self.assertIsNone(b.pet_revive_flow.service)
        self.assertIsNone(b.shop_session.catalog)

if __name__=='__main__':unittest.main()
