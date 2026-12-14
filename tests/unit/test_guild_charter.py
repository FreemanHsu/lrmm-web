"""Four synthetic, independent 1707 connections. No sockets."""
import _paths
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from client import ProtocolError
from dialogs import DialogSession
from guild_charter import Charter, GuildCharter, REJECTED, ledger
from test_region_travel import fixture


NAMES = ('Lead','East','West','North')
PLAN = Charter('Pines', NAMES)


class Tests(unittest.IsolatedAsyncioTestCase):
    def make(self, index=0):
        path = Path(self.enterContext(TemporaryDirectory())).resolve()/'ledger.json'
        g = GuildCharter(path)
        g.config = PLAN
        host,_ = fixture(SimpleNamespace(resource=70,npc_cell=(121,95),source='057',
                                         candidate=1,destination='057'))
        host.dialog_session = DialogSession()
        host.client.character['name'] = NAMES[index]
        host.world['player'].update(name=NAMES[index],gold=1000000,guild=dict(id=0,name='',rank=0))
        peers = {name:(dict(name=name,entry_generation=i+1,id=i,level=20 if i else 30),
                       (i+200,1)) for i,name in enumerate(NAMES) if i!=index}
        host.party_context = SimpleNamespace(peers=peers,owner=(index+200,1),name=NAMES[index],
             actor=29,generation=6,invitation=None,members={},pending=lambda:False,uncertain=False)
        host._party_allowed = lambda p:True
        host._party_peer = lambda p,key:peers[key]
        host.check_shop_idle = lambda:None
        host.request_lock = asyncio.Lock()
        host.sent, host.events = [], []
        host.emit = lambda kind,**kw:host.events.append(kw)
        host.mutate = lambda:None
        async def send(body,guard):
            host.mutate()
            if not guard():
                raise ProtocolError('stale')
            self.assertEqual(json.loads(path.read_text())[-1]['status'],'pending')
            host.sent.append(body)
        host.client.send_guarded = send
        return g,host,path

    async def preview(self,g,h,action='propose'):
        obj = dict(view=g.view(h),action=action,token=None)
        obj.update(await g.action(h,obj))
        return obj

    async def test_four_distinct_observers_refusal_and_restart(self):
        seats = [self.make(i) for i in range(4)]
        g,h,_ = seats[0]
        x = await self.preview(g,h)
        self.assertFalse(h.sent or g.rows)
        await g.action(h,x)
        self.assertEqual(h.sent,[b'\xc8\0East\0West\0North\0Pines\0Private\0\0'])
        for g,h,_ in seats[1:]:
            g.observe(h,b'\xc8\x01Lead\0Pines\0')
            g.observe(h,PLAN.invitation())
            self.assertEqual(g.view(h)['status'],'invited')
            self.assertEqual(len(g.rows),1)
            with self.assertRaises(ValueError):
                await self.preview(g,h,'accept')
        g,h,_ = seats[3]
        obj = await self.preview(g,h,'decline')
        await g.action(h,obj)
        with self.assertRaises(ValueError):
            await g.action(h,obj)
        self.assertEqual(h.sent,[b'\xc8\x01\x02'])
        for g,h,path in seats:
            g.observe(h,REJECTED)
            self.assertEqual(g.view(h)['status'],'declined')
            g.recheck(h)
            with self.assertRaises(ValueError):
                g.check_idle()
            r = GuildCharter(path)
            r.config = PLAN
            h.epoch += 1
            h.world['player']['gold'] -= 1
            r.recheck(h)
            self.assertEqual(r.last['status'],'declined')
            h.world['player']['gold'] += 1
            r.recheck(h)
            r.check_idle()
            self.assertEqual(r.view(h)['status'],'rechecked')
            with self.assertRaises(ValueError):
                await self.preview(r,h)
            self.assertNotIn('token',str(h.events))

    async def test_stale_queued_mutation_rejects_before_mark(self):
        for change in (lambda h:h.world['player'].update(gold=999999),
                       lambda h:h.world['player'].update(guild=dict(id=1,name='Pines',rank=10)),
                       lambda h:h.party_context.peers['East'][0].update(level=19),
                       lambda h:h.party_context.peers['East'][0].update(entry_generation=8),
                       lambda h:h.party_context.peers.pop('North'),
                       lambda h:h.world['entities']['5:7'].update(cell=[120,95]),
                       lambda h:setattr(h.client,'zone',object())):
            g,h,path = self.make()
            obj = await self.preview(g,h)
            h.mutate = lambda:change(h)
            with self.assertRaises(ValueError):
                await g.action(h,obj)
            self.assertFalse(h.sent or path.exists())

    async def test_timeout_unknown_and_no_reply_replay(self):
        g,h,path = self.make()
        obj = await self.preview(g,h)
        async def lose(body,guard):
            self.assertTrue(guard())
            raise TimeoutError
        h.client.send_guarded = lose
        with self.assertRaises(ValueError):
            await g.action(h,obj)
        g.observe(h,REJECTED)
        r = GuildCharter(path)
        self.assertEqual(r.last['status'],'unconfirmed')
        with self.assertRaises(ValueError):
            r.check_idle()

    async def test_nonmatching_or_late_invitation_cannot_send(self):
        g,h,path = self.make(1)
        for packet in (b'\xc8\x01Other\0Pines\0',PLAN.invitation()+b'\0',REJECTED):
            g.observe(h,packet)
        self.assertFalse(path.exists())
        g.observe(h,PLAN.invitation())
        obj = await self.preview(g,h,'decline')
        g.clear()
        h.epoch += 1
        g.observe(h,PLAN.invitation())
        g.observe(h,REJECTED)
        with self.assertRaises(ValueError):
            await g.action(h,obj)
        self.assertFalse(h.sent)
        self.assertEqual(g.view(h)['status'],'unconfirmed')

    async def test_decline_never_inferred_from_other_results(self):
        for result in (b'\xc8\0\3',REJECTED+b'\0',b'\xc8\0\0'):
            g,h,path = self.make()
            await g.action(h,await self.preview(g,h))
            g.observe(h,result)
            g.observe(h,REJECTED)
            self.assertEqual(GuildCharter(path).last['status'],'unconfirmed')

    async def test_expired_preview_and_disk_error_do_not_send(self):
        g,h,path = self.make()
        with patch('guild_charter.monotonic',return_value=1):
            obj = await self.preview(g,h)
        with patch('guild_charter.monotonic',return_value=32), self.assertRaises(ValueError):
            await g.action(h,obj)
        obj = await self.preview(g,h)
        with patch.object(g.store,'write',side_effect=OSError), self.assertRaises(ValueError):
            await g.action(h,obj)
        self.assertFalse(h.sent or path.exists())

    async def test_wrong_role_or_modified_offer(self):
        g,h,_ = self.make()
        obj = await self.preview(g,h)
        for altered in (dict(action='decline'),dict(token='fake'),dict(view=dict(obj['view'],fee=0))):
            with self.assertRaises(ValueError):
                await g.action(h,dict(obj,**altered))
        self.assertFalse(h.sent)
        for name,founders in [('Foo\0bar',NAMES),('Pines',NAMES[:3]),('Pines',(*NAMES[:3],'west'))]:
            with self.assertRaises(ValueError):
                Charter(name,founders)
        with self.assertRaises(ValueError):
            ledger([])
