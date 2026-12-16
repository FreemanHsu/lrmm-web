"""Private single-page guild queries on synthetic connections."""
import _paths
import asyncio
import struct
from types import SimpleNamespace
import unittest
from client import ProtocolError
from guild_members import GuildMembers, members
from test_region_travel import fixture


def person(number,rank,name):
    return struct.pack('<HB',number,rank)+name.encode()+b'\0\x1f\0\1'


A = person(1,12,'East')
B = person(2,10,'West')
ALLOWED = frozenset(('East','West'))
DETAIL = b'memo\0\x39\0\x01'
PAGE = b'\xc8\x05\0\1'+A+b'\2'+A+DETAIL+B+DETAIL+b'\2\0'


class Members(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        h,_ = fixture(SimpleNamespace(resource=70,npc_cell=(121,95),source='057',
                                      candidate=1,destination='057'))
        h.world['player'].update(name='West',guild=dict(id=8,name='Pines',rank=10))
        h.client.character['name'] = 'West'
        h.party_context = SimpleNamespace(name='West',owner=(12,1))
        h._party_current = lambda p:p is h.party_context
        h.social_allowed_names = ALLOWED
        h.charter = SimpleNamespace(last=dict(owner='West',slot=1,status='verified',
            founders=list(ALLOWED),evidence=dict(guild=8),name='Pines'),store=SimpleNamespace(faulted=False))
        h.request_lock = asyncio.Lock()
        h.sent = []
        h.emit = lambda *args,**kwargs:None
        h.task = lambda c:c.close()
        h.modify = lambda:None
        async def send(body,guard):
            h.modify()
            if not guard():
                raise ProtocolError('changed')
            h.sent.append(body)
        h.client.send_guarded = send
        self.h,self.g = h,GuildMembers()
        self.query = dict(epoch=h.epoch,entry_generation=h.entry_generation,revision=self.g.revision)

    def test_page_checks_truncation_roles_and_owner(self):
        self.assertEqual(members(PAGE,ALLOWED,'West',10),((1,12,'East',True),(2,10,'West',True)))
        for body in [PAGE[:i] for i in range(len(PAGE))]+[
               PAGE+b'\0', PAGE[:-2]+b'\3\0', PAGE.replace(B,A),
               PAGE.replace(B,person(1,10,'West')), PAGE.replace(B,person(2,12,'West')),
               PAGE.replace(B,person(2,10,'Other')), PAGE.replace(B,person(2,11,'West')),
               PAGE.replace(DETAIL,DETAIL[:-1]+b'\0'),PAGE.replace(b'memo',b'x'*33)]:
            with self.assertRaises(ValueError):
                members(body,ALLOWED,'West',10)

    async def test_bound_and_public(self):
        h,g = self.h,self.g
        g.observe(h,PAGE)
        self.assertIsNone(g.view(h)['guild_view'])
        await g.query(h,self.query)
        self.assertEqual(h.sent,[b'\xc8\x05\x01\0\x01'])
        with self.assertRaises(ValueError):
            await g.query(h,self.query)
        g.observe(h,PAGE)
        view = g.view(h)
        self.assertEqual([m['name'] for m in view['guild_view']['members']],['East','West'])
        self.assertNotIn('memo',str(view))
        self.assertFalse(view['guild_view']['channel'])
        with self.assertRaises(ValueError):
            await g.query(h,self.query)
        h.world['player']['guild'].update(id=0,name='',rank=0)
        self.assertFalse(any(g.view(h).values()))

    async def test_stale_and_foreign(self):
        for alter in (lambda h:h.world['player']['guild'].update(id=2),
                      lambda h:h.charter.last.update(status='unconfirmed'),
                      lambda h:setattr(h,'entry_generation',7)):
            self.setUp()
            self.h.modify=lambda:alter(self.h)
            with self.assertRaises(ValueError):
                await self.g.query(self.h,self.query)
            self.assertFalse(self.h.sent)

    async def test_replacement_and_late_packet(self):
        h,g = self.h,self.g
        await g.query(h,self.query)
        g.clear()
        g.observe(h,PAGE)
        self.assertIsNone(g.model)
        self.query.update(revision=g.revision)
        await g.query(h,self.query)
        g.observe(h,PAGE[:-1])
        g.observe(h,PAGE)
        self.assertTrue(g.failed)
        self.assertIsNone(g.model)
        self.assertEqual(g.view(h)['guild_members']['status'],'unknown')

    async def test_chat_sender_is_owner_and_delivery_is_not_synthetic(self):
        h,g = self.h,self.g
        g.channel = True
        await g.query(h,self.query)
        g.observe(h,PAGE)
        body = dict(self.query,revision=g.revision,text='会内集合',request_id='1'*36)
        for bad in (dict(owner='East'),dict(text='中'*64),dict(text='@a'),
                    dict(revision=g.revision-1),dict(text='ok\0')):
            with self.assertRaises(ValueError):
                await g.send(h,dict(body,**bad))
        await g.send(h,body)
        with self.assertRaises(ValueError):
            await g.send(h,body)
        self.assertEqual(h.sent[1:],[b'\xc8\x0cWest\0'+'会内集合'.encode('gb18030')+b'\0'])
        self.assertFalse(g.model.messages)
        for packet in (b'\xc8\x0cOther\0hi\0',b'\xc8\x0cEast\0hi',b'\xc8\x0cEast\0hi\0more'):
            g.observe(h,packet)
        self.assertFalse(g.model.messages)
        g.observe(h,b'\xc8\x0cEast\0hello\0')
        self.assertEqual(list(g.model.messages),[('East','hello')])
        h.world['player']['guild']['rank']=11
        self.assertIsNone(g.view(h)['guild_view'])
        with self.assertRaises(ValueError):
            await g.send(h,dict(body,request_id='2'*36))

    async def test_offline_sender_suggests_one_manual_refresh_without_replay(self):
        h,g = self.h,self.g
        g.channel = True
        published = []
        h.emit = lambda kind,**kw:published.append((kind,kw))
        await g.query(h,self.query)
        g.observe(h,PAGE.replace(A+DETAIL,A+DETAIL[:-1]+b'\0'))
        self.assertFalse(g.view(h)['guild_view']['members'][0]['online'])
        before = g.view(h)
        published.clear()
        for body in (b'Other\0unknown\0',b'East\0bad',b'East\0\0',b'East\0bad\0tail'):
            g.observe(h,b'\xc8\x0c'+body)
        self.assertEqual(published,[])
        for _ in range(2):
            g.observe(h,b'\xc8\x0cEast\0private\0')
        self.assertEqual(len(published),1)
        kind,event = published[0]
        self.assertEqual(kind,'guild_state')
        self.assertEqual(event['guild_view'],before['guild_view'])
        self.assertEqual(event['guild_members'],dict(before['guild_members'],refresh_needed=True))
        self.assertNotIn('private',str(event))
        self.assertEqual(len(h.sent),1)
        g.observe(h,b'\xc8\x0cWest\0self\0')
        self.assertEqual(list(g.model.messages),[('West','self')])
        self.assertTrue(g.view(h)['guild_members']['refresh_needed'])
        old = g.revision
        await g.query(h,dict(self.query,revision=old))
        self.assertNotIn('refresh_needed',g.view(h)['guild_members'])
        g.observe(h,PAGE)
        self.assertNotIn('refresh_needed',g.view(h)['guild_members'])
        self.assertFalse(g.model.messages)
        g.observe(h,b'\xc8\x0cEast\0new\0')
        self.assertEqual(list(g.model.messages),[('East','new')])
        self.assertEqual(len(h.sent),2)
        with self.assertRaises(ValueError):
            await g.send(h,dict(self.query,revision=old,text='stale',request_id='a'*36))

    async def test_channel_stays_closed_on_different_roster(self):
        h,g = self.h,self.g
        g.channel = True
        h.social_allowed_names = ALLOWED|{'South'}
        h.charter.last.update(founders=['East','West','South'])
        await g.query(h,self.query)
        g.observe(h,PAGE)
        self.assertFalse(g.view(h)['guild_view']['channel'])
