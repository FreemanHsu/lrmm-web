"""Synthetic 057 one-use sample. No server or character access."""
import asyncio
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import _paths
from client import ProtocolError
from dialogs import DialogSession
from gameplay import inventory_delta
from npc import npc_dialog
from test_fare_session import host
from test_region_travel import collision
from trial_gift import TrialGift, LABELS, TITLE, SUCCESS, REFUSALS


def dialog(text,labels=()):
    return b'\xa7\7\0'+bytes([len(labels)+1])+b'\0\0'+text.encode('gb18030')+b'\0'+b''.join(
        struct.pack('<H',i)+('Q版'+name).encode('gb18030')+b'\0' for i,name in enumerate(labels,12))


ITEM = bytes([0x85,3,1])+struct.pack('<HH2xI2x',897,1,300)


class Trial(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()/'trial.json'
        h = self.h = host()
        h.world['map'] = '057'
        h.world['map_collision'] = collision(h)
        h.world['entities']['5:7'].update(resource=290,cell=[71,90])
        h.latest[0].update(cell=[73,78],target=[73,78])
        h.dialog_session = f = DialogSession()
        f.request('page',7,290)
        f.requests['page']['choice'] = 2
        f.trial_page = ('page',26)
        f.receive(npc_dialog(dialog(TITLE,LABELS)),290)
        h.publish_dialog = lambda result:None
        t = self.t = TrialGift(self.path)
        self.assertIsNone(t.view(h))
        t.name = h.client.character['name']
        self.obj = dict(epoch=h.epoch,expected=t.view(h)['candidate'],request_id='gift')

    def feed(self,b):
        if b[0]==0x85:
            slot,item=inventory_delta(b)
            self.h.world['inventory']['pocket'][str(slot)]=item
        else:
            self.h.dialog_session.receive(npc_dialog(b),290)
        self.t.observe(self.h,b)

    async def test_verified_offer_does_not_move_to_another_town_or_a_matching_category(self):
        from npc_policy import TRIAL_READS
        h,t=self.h,self.t
        for rid in range(291,295):
            zone,x,y=TRIAL_READS[rid]
            for current_map,resource in ((zone,290),('057',rid),(zone,rid)):
                with self.subTest(zone=current_map,resource=resource):
                    h.world['map']=current_map
                    h.world['entities']['5:7'].update(resource=resource,cell=[x,y])
                    h.dialog_session.dialog['resource']=resource
                    self.assertIsNone(t.view(h))
                    with self.assertRaises(ValueError):
                        await t.submit(h,self.obj)
                    self.assertEqual(h.sent,[])
                    self.assertFalse(self.path.exists())

    async def test_confirmation_once_and_reopen_after_restart(self):
        h,t = self.h,self.t
        result=await asyncio.gather(t.submit(h,self.obj),t.submit(h,self.obj),return_exceptions=True)
        self.assertEqual(sum(isinstance(x,ValueError) for x in result),1)
        self.assertEqual(h.sent,[b'\xa6\7\0\x0c\0'])
        self.assertEqual(TrialGift(self.path).view(h)['status'],'unknown')
        self.feed(ITEM)
        self.assertEqual(t.view(h)['status'],'pending')
        self.feed(dialog(SUCCESS))
        self.assertEqual(t.view(h)['status'],'delivered')
        self.assertIsNone(t.timer)
        other=TrialGift(self.path)
        self.assertEqual(other.view(h)['status'],'delivered')
        with self.assertRaises(ValueError):
            await other.submit(h,self.obj)
        h.client.character['name']='Other'
        self.assertIsNone(other.view(h))
        self.assertEqual(len(h.sent),1)

    async def test_success_text_does_not_confirm_or_override_disconnect(self):
        await self.t.submit(self.h,self.obj)
        self.feed(dialog(SUCCESS))
        self.t.finish(self.h,'unknown')
        self.feed(ITEM)
        self.assertEqual(self.t.view(self.h)['status'],'unknown')
        with self.assertRaises(ValueError):
            TrialGift(self.path).check_idle()

    async def test_receipt_first_inventory_second(self):
        await self.t.submit(self.h,self.obj)
        self.feed(dialog(SUCCESS))
        with self.assertRaises(ValueError):
            self.t.check_idle()
        self.feed(ITEM)
        self.assertEqual(self.t.view(self.h)['status'],'delivered')

    async def test_already_received_is_not_new_delivery(self):
        await self.t.submit(self.h,self.obj)
        self.feed(dialog(REFUSALS[1]))
        self.assertEqual(self.t.view(self.h)['status'],'refused')
        with self.assertRaises(ValueError):
            await self.t.submit(self.h,self.obj)
        self.assertEqual(len(self.h.sent),1)

    async def test_wrong_duration_freezes(self):
        await self.t.submit(self.h,self.obj)
        self.feed(dialog(SUCCESS))
        self.feed(ITEM[:9]+bytes(6))
        self.assertEqual(TrialGift(self.path).view(self.h)['status'],'unknown')

    async def test_post_receipt_storage_fault_keeps_reservation(self):
        await self.t.submit(self.h,self.obj)
        self.feed(ITEM)
        with patch.object(self.t.store,'write',side_effect=OSError()):
            self.feed(dialog(SUCCESS))
        self.assertEqual(self.t.view(self.h)['status'],'unknown')
        with self.assertRaises(ValueError):
            TrialGift(self.path).check_idle()

    async def test_lost_receipt_after_timeout_cannot_unlock(self):
        await self.t.submit(self.h,self.obj)
        self.feed(ITEM)
        self.t.finish(self.h,'unknown')
        self.feed(dialog(SUCCESS))
        self.assertEqual(TrialGift(self.path).view(self.h)['status'],'unknown')

    async def test_changed_gold_freezes(self):
        await self.t.submit(self.h,self.obj)
        self.h.world['player']['gold']+=1
        self.feed(ITEM)
        self.feed(dialog(SUCCESS))
        self.assertEqual(TrialGift(self.path).view(self.h)['status'],'unknown')

    async def test_stale_page_full_pocket_and_old_generation(self):
        h,t=self.h,self.t
        f=h.dialog_session
        options=f.dialog['options']
        for changes in [dict(options=options[:-1]),dict(text='changed'),dict(revision=44)]:
            with patch.dict(f.dialog,changes):
                self.assertIsNone(t.view(h))
        pocket=h.world['inventory']['pocket']
        with patch.dict(pocket,{str(i):dict(pocket['4'],slot=i) for i in range(80)}):
            self.assertIsNone(t.view(h))
        with patch.dict(pocket,{'8':dict(pocket['4'],slot=8,item=897)}):
            self.assertIsNone(t.view(h))
        with self.assertRaises(ValueError):
            await t.submit(h,dict(self.obj,expected=dict(self.obj['expected'],item=898)))
        async def change(body,guard):
            h.world['entities']['5:7']['entry_generation']+=1
            if guard():
                h.sent.append(body)
        h.client.send_guarded=change
        with self.assertRaises(ValueError):
            await t.submit(h,self.obj)
        self.assertFalse(h.sent or self.path.exists())

    async def test_preimage_failure_prevents_send(self):
        with patch.object(self.t.store,'write',side_effect=OSError()):
            with self.assertRaises(ValueError):
                await self.t.submit(self.h,self.obj)
        self.assertFalse(self.h.sent)

    async def test_loss_after_dispatch_stays_locked(self):
        async def drop(body,guard):
            self.assertTrue(guard())
            self.assertTrue(self.path.exists())
            raise ProtocolError('lost')
        self.h.client.send_guarded=drop
        await self.t.submit(self.h,self.obj)
        with self.assertRaises(ValueError):
            self.t.check_idle()
        self.assertEqual(self.t.view(self.h)['status'],'unknown')
