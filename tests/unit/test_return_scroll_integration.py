"""Real Standalone API/packet/entry lifecycle; synthetic authority, no network."""
import _paths
from copy import deepcopy
import struct
import unittest
import test_hero_revival_session as hero


class ReturnScrollIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await hero.ProductionHeroRevivalTests.asyncSetUp(self)
        self.item=dict(slot=1,item=8593,count=99,option=0,option_level=0,
                       duration=0,synergy=0,synergy_level=0)
        await self.b.on_packet(self.delta(self.item),2)
        self.before=deepcopy(self.b.world['inventory'])
        self.obj=dict(epoch=self.b.epoch,request_id='return-production',source_slot=1,
                      expected=deepcopy(self.item))
        self.sent.clear()

    asyncTearDown=hero.ProductionHeroRevivalTests.asyncTearDown

    @staticmethod
    def record(item):
        return struct.pack('<HHBBIBB',*(item[k]for k in
            ('item','count','option','option_level','duration','synergy','synergy_level')))

    def delta(self,item):
        return b'\x85\x01\x01'+self.record(item)

    def inventory(self,count):
        inv=deepcopy(self.before);inv['pocket']['1']['count']=count
        return b'\x68'+b''.join(bytes([len(inv[group])])+b''.join(
            bytes([item['slot']])+self.record(item)for item in inv[group].values())
            for group in ('pocket','equipment'))

    async def enter(self,count=98):
        for packet in self.packets:
            await self.b.on_packet(self.inventory(count)if packet[0]==0x68 else packet,9)

    async def use(self):
        return await self.b.api_post('/api/inventory/use-return-scroll',self.obj)

    def result(self):
        return self.b.state()['return_scroll_operation']

    async def test_b0_then_old85_without_world_then_normal_same_map_ready(self):
        self.assertEqual((await self.use())['status'],'pending')
        self.assertEqual(self.sent,[b'\x84\x01\x03'])
        for gate in (self.b.check_shop_idle,self.b.check_storage_shared_idle,self.b._starter_reward_other_idle):
            with self.assertRaises(ValueError):gate()
        await self.b.on_packet(b'\xb0',3)
        self.assertIsNone(self.b.world)
        await self.b.on_packet(self.delta(dict(self.item,count=98)),4)
        self.assertIsNone(self.b.world)
        self.assertTrue(self.result()['observed']['source85'])
        self.assertEqual(self.result()['status'],'transitioning')
        await self.enter()
        result=self.result()
        self.assertEqual(result['status'],'confirmed')
        self.assertEqual(result['consumption_evidence'],'source85_and_entry_inventory')
        self.assertEqual(result['from']['map'],result['to']['map'])
        self.assertEqual(self.sent,[b'\x84\x01\x03',b'\x69'])

    async def test_normal_entry_consumption_poststate_does_not_invent85(self):
        await self.use();await self.b.on_packet(b'\xb0',3);await self.enter()
        result=self.result()
        self.assertEqual(result['status'],'confirmed')
        self.assertFalse(result['observed']['source85'])
        self.assertEqual(result['consumption_evidence'],'normal_entry_inventory')
        self.assertEqual(self.b.world['inventory']['pocket']['1']['count'],98)

    async def test_only85_cannot_confirm_and_relogin_cannot_backfill_old_ack(self):
        await self.use();await self.b.on_packet(self.delta(dict(self.item,count=98)),3)
        self.assertEqual(self.result()['status'],'pending')
        self.b.set_phase('reconnecting')
        self.assertEqual(self.result()['status'],'unconfirmed')
        self.b.world=None;self.b.epoch+=1;self.b.set_phase('entering')
        await self.enter()
        self.assertEqual(self.result()['status'],'unconfirmed')
        self.assertEqual(self.b.world['inventory']['pocket']['1']['count'],98)
        self.assertEqual(self.sent.count(b'\x84\x01\x03'),1)

    async def test_b0_with_unchanged_source_never_claims_return_success(self):
        await self.use();await self.b.on_packet(b'\xb0',3);await self.enter(count=99)
        self.assertIn(self.result()['status'],('conflict','unconfirmed'))
        self.assertEqual(self.b.world['inventory']['pocket']['1']['count'],99)
        self.assertEqual(self.b.phase,'reconnecting')
        self.assertFalse(self.b.ready)
        self.assertNotEqual(self.b.events[-1].get('phase'),'online')
        self.assertEqual(self.sent.count(b'\x84\x01\x03'),1)


if __name__=='__main__':unittest.main()
