"""Ordinary dialog dispatch, bound quest steps and fresh 9C prices, offline."""
import asyncio
import struct
import unittest
from unittest.mock import patch
from pathlib import Path

import _paths
import test_npc_session as npc
import test_shop_travel_ring as shops
from kelly_quest import KellyQuest, PAGES, REPLIES
from test_region_travel import collision
from shop_session import shop_capabilities


def dialogue(title,opts):
    return bytes([0xa7,3,0,1+len(opts)])+b''.join(
        struct.pack('<H',i)+t.encode('gb18030')+b'\0' for i,t in [(0,title),*opts])


class Kelly(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await npc.NpcSessionTests.asyncSetUp(self)
        b=self.b
        b.width=b.height=256
        b.flags=bytes(65536)
        b.world.update(map='057',pets_snapshot_complete=True,skills_snapshot_complete=True)
        b.world['player'].update(name=b.client.character['name'],type=0,level=43,nickname=0,gold=999999)
        b.entry_generation=4
        b.seen.add(0x68)
        b.reset_quest_entry()
        await b.on_packet(b'\x43\0\0',1)
        b.world['map_collision']=collision(b)
        b.world['entities']['5:3'].update(resource=201,entry_generation=9,cell=[130,95])
        b.latest[0].update(position_valid=True,cell=[125,97],target=[125,97])
        self.obj.update(expected_resource=201,npc_generation=9)
        self.path=Path(self.tmp.name).resolve()/'runtime'/'kelly-quest-journal.json'

    async def asyncTearDown(self):
        await npc.NpcSessionTests.asyncTearDown(self)

    async def read(self,choice,reply):
        obj=dict(self.obj,request_id='read'+str(len(self.sent)))
        if choice!=1:
            obj.update(choice=choice,revision=self.b.dialog_session.revision)
        await self.b.api_post('/api/npc/'+('open' if choice==1 else 'select'),obj)
        await self.b.on_packet(dialogue(*reply),10)

    async def draft(self):
        await self.read(1,('first',[(2,'read')]))
        for x in (2,12,22,32):
            await self.read(x,('more',[(x+10,'read')]))
        await self.read(42,PAGES[52][1:])
        return self.obj_for(52)

    def obj_for(self,choice):
        c=self.b.kelly.capture(self.b)[0]
        self.assertEqual(c['choice'],choice)
        self.assertEqual(c,self.b.kelly.snapshot(self.b,{})['kelly']['candidate'])
        return dict(epoch=self.b.epoch,expected=c,request_id='step'+str(choice))

    async def send(self,obj):
        return await self.b.api_post('/api/quests/kelly',obj)

    async def accept(self):
        b=self.b
        obj=await self.draft()
        res=await asyncio.gather(self.send(obj),self.send(obj),return_exceptions=True)
        self.assertEqual(sum(isinstance(x,ValueError) for x in res),1)
        self.assertEqual(self.sent.count(b'\xa6\3\0\x34\0'),1)
        await b.on_packet(dialogue(*REPLIES[52]),12)
        self.assertEqual(b.kelly.rows[-1]['status'],'pending')
        await b.on_packet(b'\x42\xa9\0\1',13)
        self.assertEqual(b.kelly.rows[-1]['status'],'confirmed')
        self.assertEqual(KellyQuest(self.path).rows,b.kelly.rows)

    async def present(self):
        await self.accept()
        b=self.b
        await self.read(1,PAGES[62][1:])
        self.assertNotIn('candidate',b.kelly.snapshot(b,{}).get('kelly',{}))
        with self.assertRaises(ValueError):
            b.kelly.capture(b)
        await b.on_packet(b'\x85\5\1'+struct.pack('<HH8x',8019,1),14)
        await self.read(1,PAGES[62][1:])
        await self.send(self.obj_for(62))
        await b.on_packet(b'\x42\xa9\0\2',15)
        await b.on_packet(dialogue(*REPLIES[62]),16)
        self.assertEqual(b.kelly.rows[-1]['status'],'confirmed')
        self.assertEqual(b.world['inventory']['pocket']['5']['item'],8019)
        await self.read(72,PAGES[82][1:])
        return self.obj_for(82)

    async def test_separate_holding_and_spending(self):
        obj=await self.present()
        await self.send(obj)
        for body in (b'\x85\5\0',dialogue(*REPLIES[82])):
            await self.b.on_packet(body,17)
            self.assertEqual(self.b.kelly.rows[-1]['status'],'pending')
        await self.b.on_packet(b'\x42\xaa\0\1',18)
        self.assertEqual(self.b.world['quests'],{'169':2,'170':1})
        self.assertEqual(self.b.world['inventory']['pocket'],{})
        self.assertEqual([r['status'] for r in KellyQuest(self.path).rows],['confirmed']*3)
        with self.assertRaises(ValueError):
            await self.send(obj)

    async def test_generic_choices_and_stale_draft(self):
        obj=await self.draft()
        for n in (52,62,72,82,92,93):
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select',dict(self.obj,choice=n,revision=6,request_id='invalid'))
        self.b.world['entities']['5:3']['entry_generation']+=1
        with self.assertRaises(ValueError):
            await self.send(obj)
        self.assertEqual(len(self.sent),6)

    async def test_stage_two_does_not_dispatch_or_open_cart(self):
        await self.send(await self.present())
        for packet in (b'\x85\5\0',dialogue(*REPLIES[82]),b'\x42\xaa\0\1'):
            await self.b.on_packet(packet,18)
        self.assertEqual(self.b.world['quests'],{'169':2,'170':1})
        self.assertEqual(self.b.kelly.rows[-1]['status'],'confirmed')
        before=self.path.read_bytes()
        await self.read(1,('你还想了解更多？',[(92,'是的，先生'),(93,'合成说明')]))
        sent=list(self.sent)
        rev=self.b.dialog_session.revision
        for n in (92,93,102,112,113,122,123,124,125,132,133,134,135,*range(142,158),*range(250,266)):
            with self.subTest(choice=n), self.assertRaises(ValueError):
                await self.b.api_post('/api/npc/select',dict(self.obj,choice=n,revision=rev,request_id='cart'+str(n)))
        self.assertEqual(self.sent,sent)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(self.b.world['inventory']['pocket'],{})

    async def test_preimage_must_persist(self):
        obj=await self.draft()
        with patch.object(self.b.kelly.store,'write',side_effect=OSError()):
            with self.assertRaises(ValueError):
                await self.send(obj)
        self.assertEqual(len(self.sent),6)

    async def test_unknown_on_lost_deduction_and_late_update(self):
        obj=await self.present()
        await self.send(obj)
        await self.b.on_packet(b'\x42\xaa\0\1',17)
        await self.b.on_packet(dialogue(*REPLIES[82]),18)
        self.b.kelly.finish(self.b,'unknown')
        await self.b.on_packet(b'\x85\5\0',19)
        with self.assertRaises(ValueError):
            KellyQuest(self.path).check_idle()
        with self.assertRaises(ValueError):
            await self.send(obj)

    async def test_unrelated_quest_does_not_confirm(self):
        await self.send(await self.draft())
        await self.b.on_packet(b'\x42\1\0\1',12)
        self.assertEqual(KellyQuest(self.path).rows[-1]['status'],'unknown')


class Potions(unittest.IsolatedAsyncioTestCase):
    async def checkout(self,merchant=57,price=500000):
        h,obj=await shops.TravelRingCheckout.catalog(self,merchant=merchant,item=8019,price=price)
        h.world.update(quests={'169':1},quests_snapshot_complete=True)
        h.world['player']['gold']=800000
        return h,obj

    async def test_potion_merchant_and_cost(self):
        self.assertEqual([k for k,v in shop_capabilities().items() if '8019' in v['purchase_profiles']],['57'])
        row,=[r for r in shops.rows('npc_sale','sale_idx',8019) if r['npc_idx']=='57']
        item,=shops.rows('item','idx',8019)
        self.assertEqual((row['source'],item['source'],item['maxCnt']),('s_npc_sale@7800','s_item@408568','0'))
        self.assertEqual(int(row['buy_ratio'])*int(item['price'])//100,500000)
        h,obj=await self.checkout()
        self.assertEqual((await h.buy_ordinary_shop_item(obj))['status'],'pending')
        h.world['inventory']['pocket']['1']=shops.record(1,8019)
        h.skill_rx_seq+=1
        h.observe_shop_purchase_inventory(1)
        h.skill_rx_seq+=1
        h.observe_shop_purchase_gold(300000)
        self.assertEqual((await h.buy_ordinary_shop_item(obj))['status'],'confirmed')

    async def test_only_one_potion_for_active_quest(self):
        for merchant,price,stage,owned in [(90,500000,1,False),(57,499999,1,False),
                                         (57,500000,2,False),(57,500000,1,True)]:
            h,obj=await self.checkout(merchant,price)
            h.world['quests']['169']=stage
            if owned:
                h.world['inventory']['pocket']['2']=shops.record(2,8019)
            with self.assertRaises(ValueError):
                await h.buy_ordinary_shop_item(obj)
            self.assertEqual(len(h.client.sent),1)
