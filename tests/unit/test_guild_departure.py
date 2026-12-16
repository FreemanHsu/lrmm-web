"""Voluntary and forced departure with synthetic, previously admitted members."""
import _paths
import unittest
import asyncio

import test_guild_admission as admission
import test_guild_duty as duty
import test_guild_members as m


def three():
    return duty.page().replace(m.A+b'\4',m.A+b'\3').replace(m.person(4,10,'North')+m.DETAIL,b'')[:-2]+b'\3\0'


class Departure(unittest.IsolatedAsyncioTestCase):
    async def prepare(self,leave):
        b = self.b = admission.Application('test_read_before_approval_and_single_commit')
        b.addCleanup = self.addCleanup
        await b.asyncSetUp()
        if leave:
            b.become_applicant()
            await b.act(**await b.act())
            b.g.observe(b.h,admission.REGISTERED)
        else:
            await b.act()
            b.g.observe(b.h,admission.WAIT)
            await b.act(**await b.act())
            b.base.peer.update(name='North')
        await b.login(10 if leave else 12)
        await b.base.fetch(b.g,admission.five())
        self.assertTrue(b.g.admission.record['verified'])
        self.plan = 'leave,Lake' if leave else 'remove,North'
        b.g.departure.configure(self.plan,b.config,b.h.social_allowed_names)
        if not leave:
            self.assertIsNone(self.view())
            await b.base.fetch(b.g,duty.page())
        b.h.sent.clear()

    def view(self):
        return self.b.g.view(self.b.h)['guild_departure']

    async def act(self,token=None):
        h,g = self.b.h,self.b.g
        return await g.departure.action(h,g,dict(view=self.view(),token=token))

    async def test_leaving_requires_new_login_and_no_membership(self):
        await self.prepare(True)
        h,g = self.b.h,self.b.g
        self.assertEqual(self.view()['status'],'leave')
        confirm = await self.act()
        self.assertFalse(h.sent)
        await self.act(**confirm)
        self.assertEqual(h.sent,[b'\xc8\x08'])
        g.observe(h,b'\xc8\x08Lake\0')
        self.assertTrue(g.departure.record['receipt'])
        self.assertFalse(g.model)
        self.assertEqual(self.view()['status'],'checking')
        await self.b.login(10)
        d = self.b.g.departure
        d.recheck_leave(h,h.epoch)
        self.assertTrue(d.unresolved)
        h.world['player'].update(guild=dict(id=0,name='',rank=0))
        d.recheck_leave(h,h.epoch-1)
        self.assertTrue(d.unresolved)
        d.recheck_leave(h,h.epoch)
        self.assertTrue(d.record['verified'])

    async def test_departed_grade_requires_same_guild_and_matching_receipt(self):
        await self.prepare(True)
        b = self.b
        await self.act(**await self.act())
        b.g.observe(b.h,b'\xc8\x08North\0')
        self.assertFalse(b.g.departure.record['receipt'])
        b.g.observe(b.h,b'\xc8\x08Lake\0')
        await b.login(4)
        d = b.g.departure
        b.h.world['player']['guild']['id']=9
        d.recheck_leave(b.h,b.h.epoch)
        self.assertTrue(d.unresolved)
        b.h.world['player']['guild']['id']=8
        d.recheck_leave(b.h,b.h.epoch)
        self.assertTrue(d.record['verified'])
        self.assertIsNone(b.g.view(b.h)['guild_members'])

    async def test_only_one_removal_and_survivors_unchanged(self):
        await self.prepare(False)
        b = self.b
        self.assertEqual(self.view()['status'],'remove')
        token = await self.act()
        out = await asyncio.gather(self.act(**token),self.act(**token),return_exceptions=True)
        self.assertEqual(sum(isinstance(i,ValueError) for i in out),1)
        self.assertEqual(b.h.sent,[b'\xc8\x0a\4\0'])
        b.g.observe(b.h,b'\xc8\x0a\0North\0')
        self.assertTrue(b.g.departure.record['receipt'])
        await b.login(12)
        b.g.departure.configure(self.plan,b.config,b.h.social_allowed_names)
        await b.base.fetch(b.g,three().replace(m.B,m.person(2,11,'West')))
        self.assertTrue(b.g.departure.unresolved)
        self.assertFalse(b.g.view(b.h)['guild_view']['channel'])
        await b.base.fetch(b.g,three())
        self.assertTrue(b.g.departure.record['verified'])
        self.assertTrue(b.g.view(b.h)['guild_view']['channel'])
        self.assertIsNone(self.view())

    async def test_no_master_exit_or_target_substitution(self):
        await self.prepare(False)
        b = self.b
        for plan in ('remove,East','remove,Lake','remove,Unknown','leave,East'):
            with self.assertRaises(ValueError):
                b.g.departure.configure(plan,b.config,b.h.social_allowed_names)
        token = await self.act()
        b.h.modify = lambda:b.base.peer.update(entry_generation=100)
        with self.assertRaises(ValueError):
            await self.act(**token)
        self.assertFalse(b.h.sent)
        self.assertIsNone(b.g.departure.record)

    async def test_lost_result_frozen_across_login(self):
        await self.prepare(True)
        b = self.b
        async def lose(payload,guard):
            self.assertTrue(guard())
            raise OSError()
        b.h.client.send_guarded = lose
        with self.assertRaises(ValueError):
            await self.act(**await self.act())
        await b.login(10)
        self.assertTrue(b.g.departure.unresolved)
        self.assertIsNone(b.g.admission.view(b.h,b.g))

    async def test_incoming_removal_immediately_revokes_channel(self):
        await self.prepare(False)
        b = self.b
        b.g.observe(b.h,b'\xc8\x0a\0North\0')
        self.assertFalse(b.g.view(b.h)['guild_view'])
        self.assertIsNone(self.view())
