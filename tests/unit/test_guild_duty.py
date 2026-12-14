"""Offline guild rank changes. All actors and replies are synthetic."""
import _paths
import asyncio
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from guild_members import GuildMembers
import test_guild_members as m
from test_region_travel import collision


def page(grade=10):
    rows = [m.A,m.person(2,grade,'West'),m.person(3,10,'South'),m.person(4,10,'North')]
    return b'\xc8\x05\0\1'+m.A+b'\4'+b''.join(x+m.DETAIL for x in rows)+b'\4\0'


class Duty(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name).resolve()/'duty.json'
        base = m.Members()
        base.setUp()
        h = self.h = base.h
        h.world['player'].update(name='East',guild=dict(id=8,name='Pines',rank=12))
        h.charter.check_idle = lambda:None
        h.social_allowed_names = m.ALLOWED|{'South','North'}
        h.charter.last.update(owner='East',founders=sorted(h.social_allowed_names))
        h.client.character.update(name='East')
        h.party_context = SimpleNamespace(name='East',owner=(1,1),members={},peers=['west'],
                    invitation=None,uncertain=False,pending=lambda:False)
        h._party_allowed = h._party_current
        self.peer = dict(id=78,name='West',entry_generation=78)
        h._party_peer = lambda p,k:(self.peer,(2,1))
        h.dialog_session = SimpleNamespace(pending=None,dialog=None,uncertain=False)
        h.check_shop_idle = lambda:None
        self.g = GuildMembers(self.path)
        self.g.duty.enabled = True
        await self.fetch(self.g,page())
        self.obj = dict(epoch=h.epoch,entry_generation=h.entry_generation,revision=self.g.revision,
                        target='West',grade=10,token=None)

    async def fetch(self,g,body):
        h = self.h
        await g.query(h,dict(epoch=h.epoch,entry_generation=h.entry_generation,revision=g.revision))
        g.observe(h,body)

    async def confirm(self):
        action = self.g.duty.action
        return dict(self.obj,**await action(self.h,self.g,self.obj))

    async def test_race_invalidates_and_exact_relogin(self):
        g,h = self.g,self.h
        self.assertFalse(self.path.exists())
        body = await self.confirm()
        result = await asyncio.gather(*(g.duty.action(h,g,body) for i in range(2)),return_exceptions=True)
        self.assertEqual(sum(isinstance(r,ValueError) for r in result),1)
        self.assertEqual(h.sent[1:],[b'\xc8\x17\2\0\x0b'])
        self.assertIsNone(g.model)
        self.assertEqual(g.view(h)['guild_members']['status'],'changed')
        with self.assertRaises(ValueError):
            await self.fetch(g,page(11))
        notice = b'\xc8\x1b\x08\0\x0bPines\0\2\0'+bytes(6)
        g.observe(h,notice[:-1])
        self.assertFalse(g.duty.pending['notice'])
        g.observe(h,notice)
        g.observe(h,notice)
        self.assertTrue(g.duty.pending['notice'])
        fresh = GuildMembers(self.path)
        fresh.duty.enabled = True
        await self.fetch(fresh,page(11))
        self.assertTrue(fresh.duty.pending)
        h.client.guild_login_epoch = h.epoch
        h.epoch += 1
        h.world['map_collision']=collision(h)
        g.clear()
        with self.assertRaises(ValueError):
            await self.fetch(g,page(11))
        fresh.clear()
        await self.fetch(fresh,page(11))
        self.assertTrue(fresh.duty.pending)
        h.client.guild_login_epoch = h.epoch
        fresh.clear()
        await self.fetch(fresh,page())
        self.assertTrue(fresh.duty.pending)
        self.assertEqual(fresh.view(h)['guild_members']['duties'],[])
        await self.fetch(fresh,page(11))
        self.assertIsNone(fresh.duty.pending)
        self.assertEqual(fresh.view(h)['guild_members']['officers'],['West'])
        self.assertEqual(GuildMembers(self.path).duty.records[-1]['status'],'verified')
        fresh.observe(h,notice)
        self.assertIsNone(fresh.model)

    async def test_guard_must_see_same_appearance(self):
        body = await self.confirm()
        self.h.modify = lambda:self.peer.update(entry_generation=79)
        with self.assertRaises(ValueError):
            await self.g.duty.action(self.h,self.g,body)
        self.assertFalse(self.path.exists())
        self.assertEqual(len(self.h.sent),1)

    async def test_no_master_self_stale_cross_role_or_substituted_target(self):
        g,h = self.g,self.h
        for delta in [dict(target='East'),dict(grade=11),dict(grade=12),dict(grade=True),
                      dict(revision=1),dict(target='Other'),dict(number=3),dict(token='a'*32)]:
            with self.assertRaises(ValueError):
                await g.duty.action(h,g,dict(self.obj,**delta))
        body = await self.confirm()
        h.world['player']['guild']['rank']=10
        with self.assertRaises(ValueError):
            await g.duty.action(h,g,body)
        self.assertFalse(self.path.exists())

    async def test_timeout_after_write_keeps_record(self):
        h,g = self.h,self.g
        body = await self.confirm()
        async def disconnect(payload,guard):
            self.assertTrue(guard())
            raise OSError()
        h.client.send_guarded = disconnect
        with self.assertRaises(ValueError):
            await g.duty.action(h,g,body)
        self.assertIsNotNone(GuildMembers(self.path).duty.pending)
        self.assertIsNone(g.model)
        with self.assertRaises(ValueError):
            await g.duty.action(h,g,body)
