"""Synthetic gateway/packet integration for current HP/MP families."""
import _paths
import asyncio
import copy
import struct
import unittest
import test_hp_session
from consumable_profiles import consumable_profiles
from client import ProtocolError


class StatItemSessionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = test_hp_session.HpSessionTests.asyncSetUp
    asyncTearDown = test_hp_session.HpSessionTests.asyncTearDown
    update = test_hp_session.HpSessionTests.update

    def prepare(self, item=3705):
        self.b.world['player']['name']=self.b.client.character['name']
        if getattr(self,'clock_bridge',None) is not self.b:
            self.clock_bridge=self.b
            self.clock_ms=0
            self.b._stat_delay_clock=lambda:self.clock_ms
            self.b.stat_item_delay_state()
            self.clock_ms=967
        self.item['item'] = item
        self.obj['expected'] = copy.deepcopy(self.item)
        self.b.world['inventory']['pocket']['18'] = copy.deepcopy(self.item)
        self.b.world['player'].update(stats=[0]*10+[65535,0,65535,100])
        self.b.world.update(pets_snapshot_complete=True, skills_snapshot_complete=True)
        self.b.seen.add(0x68)

    async def use(self, obj=None):
        return await self.b.api_post('/api/inventory/use-stat', obj or self.obj)

    async def stat(self, index, value, actor=3):
        await self.b.on_packet(bytes([0xbd,actor,index])+struct.pack('<H',value), 100)

    async def reduce(self):
        await self.b.on_packet(self.update(18,dict(self.item,count=2)), 101)

    async def test_all_supported_profiles_dispatch_and_dual_evidence_after_delays(self):
        for p in consumable_profiles():
            with self.subTest(item=p['item']):
                self.prepare(p['item']);self.obj['request_id']='family-'+str(p['item'])
                before=copy.deepcopy(self.b.world['inventory'])
                result=await self.use();self.assertEqual(result['status'],'pending')
                self.assertEqual(self.b.world['inventory'],before)
                self.assertEqual(self.sent[-1],bytes([0x84,18,3]))
                await self.stat(p['stat_index'],42)
                self.assertEqual(self.b.world['inventory_operation']['status'],'pending')
                await self.reduce()
                self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')
                old=len(self.sent);result=await self.use()
                self.assertEqual(result['status'],'confirmed');self.assertEqual(old,len(self.sent))
                self.clock_ms+=967  # Each independent case starts beyond the previous original delay.

    async def test_mp_does_not_accept_hp_or_pet_stat(self):
        self.prepare();await self.use();await self.reduce();await self.stat(10,42);await self.stat(11,42,0)
        self.assertEqual(self.b.world['inventory_operation']['status'],'pending')
        await self.stat(11,17)
        self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')
        self.assertEqual(self.b.world['player']['stats'][11],17)

    async def test_same_id_collision_and_invalid_inputs_never_send(self):
        self.prepare()
        for patch in ({'epoch':True},{'epoch':0},{'source_slot':True},{'target':3},
                      {'expected':dict(self.item,duration=1)},{'expected':dict(self.item,item=107)}):
            with self.assertRaises(ValueError):await self.use(dict(self.obj,**patch))
        self.assertFalse(self.sent)
        await self.use()
        with self.assertRaises(ValueError):await self.use(dict(self.obj,expected=dict(self.item,count=4)))
        with self.assertRaises(ValueError):await self.b.api_post('/api/inventory/use-hp',self.obj)
        self.assertEqual(len(self.sent),1)

    async def test_queued_packets_do_not_ack_and_write_rechecks_source(self):
        self.prepare();entered=asyncio.Event();release=asyncio.Event()
        async def guarded(payload,guard):
            entered.set();await release.wait()
            if not guard():raise ProtocolError('guard')
            self.sent.append(payload)
        self.b.client.send_guarded=guarded
        task=asyncio.create_task(self.use());await entered.wait()
        await self.stat(11,10);await self.reduce()
        self.assertEqual(self.b.world['inventory_operation']['status'],'pending')
        release.set();result=await task
        self.assertEqual(result['status'],'unconfirmed');self.assertFalse(self.sent)
        self.assertTrue(self.aborted)

    async def test_full_stats_cannot_replace_mp_delta_ack(self):
        self.prepare();await self.use();await self.reduce()
        packet=b'\xbc\x03'+struct.pack('<14H',*([0]*10+[65535,100,65535,100]))+b'\x00\x00\x05'
        await self.b.on_packet(packet,102)
        self.assertEqual(self.b.world['inventory_operation']['status'],'pending')
        await self.stat(11,100)
        self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')

    async def test_full_inventory_is_unconfirmed_not_ack(self):
        self.prepare();await self.use();await self.stat(11,100)
        self.b.world['inventory']['pocket']['18']['count']=2
        self.b.observe_inventory(full=True)
        self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed');self.assertTrue(self.aborted)

    async def test_guard_rejects_dead_character_and_replaced_entry(self):
        for change in ('dead','entry'):
            await self.asyncTearDown();await self.asyncSetUp();self.prepare()
            async def guarded(payload,guard):
                if change=='dead':self.b.world['player']['hp']=0
                else:self.b.entry_generation+=1
                if not guard():raise ProtocolError('guard')
                self.sent.append(payload)
            self.b.client.send_guarded=guarded
            if change=='entry':
                with self.assertRaises(ValueError):await self.use()
            else:self.assertEqual((await self.use())['status'],'unconfirmed')
            self.assertFalse(self.sent)


if __name__ == '__main__':
    unittest.main()
