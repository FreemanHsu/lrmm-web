"""Both sides of a single private application. Synthetic transport only."""
import _paths
import asyncio
import unittest

from guild_admission import applicant,pin
from guild_members import GuildMembers
import test_guild_duty as duty
import test_guild_members as m
from test_region_travel import collision


WAIT = b'\xc8\x06\0\1\5\0Lake\0\x01\0\1'+bytes(4)+b'\1\0'
REGISTERED = b'\xc8\x03\0\x08\0\1Pines\0\5\0'


def five(number=5):
    return duty.page().replace(m.A+b'\4',m.A+b'\5')[:-2]+m.person(number,10,'Lake')+m.DETAIL+b'\5\0'


class Application(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.base = b = duty.Duty('test_race_invalidates_and_exact_relogin')
        b.addCleanup = self.addCleanup
        await b.asyncSetUp()
        self.h,self.g = h,g = b.h,b.g
        h.charter.config = None
        h.social_allowed_names = h.social_allowed_names|{'Lake'}
        self.config = pin('8,Pines,East,Lake',h.social_allowed_names)
        g.admission.config = self.config
        g.duty.enabled = False
        b.peer.update(name='Lake')
        h.sent.clear()

    def become_applicant(self):
        self.g.clear()
        h = self.h
        h.charter.last = None
        h.party_context.name = h.client.character['name'] = 'Lake'
        h.world['player'].update(name='Lake',guild=dict(id=0,rank=0,name=''))
        self.base.peer.update(name='East')

    def view(self):
        return self.g.view(self.h)['guild_admission']

    async def act(self,token=None):
        return await self.g.admission.action(self.h,self.g,dict(view=self.view(),token=token))

    async def login(self,rank):
        self.g = GuildMembers(self.base.path)
        self.g.admission.config = self.config
        self.g.channel = True
        self.h.epoch+=1
        self.h.world['map_collision'] = collision(self.h)
        self.h.world['player'].update(guild=dict(id=8,name='Pines',rank=rank))

    async def test_application_needs_later_login_and_complete_roster(self):
        self.become_applicant()
        self.assertEqual(self.view()['status'],'apply')
        confirm = await self.act()
        self.assertFalse(self.h.sent)
        await self.act(**confirm)
        self.assertEqual(self.h.sent,[b'\xc8\x03\x08\0Hello\0'])
        self.g.observe(self.h,REGISTERED[:-1])
        self.assertEqual(self.view()['status'],'unconfirmed')
        self.g.observe(self.h,REGISTERED)
        self.assertEqual(self.view()['status'],'submitted')
        self.assertIsNone(self.g.view(self.h)['guild_view'])
        with self.assertRaises(ValueError):
            await self.act(**confirm)
        await self.login(10)
        self.assertEqual(self.view()['status'],'recheck')
        await self.base.fetch(self.g,five(6))
        self.assertFalse(self.g.admission.record['verified'])
        self.assertIsNone(self.g.model)
        await self.login(10)
        await self.base.fetch(self.g,five())
        self.assertTrue(self.g.admission.record['verified'])
        self.assertTrue(self.g.view(self.h)['guild_view']['channel'])
        self.assertIsNone(self.view())

    async def test_read_before_approval_and_single_commit(self):
        self.assertEqual(self.view()['status'],'list')
        await self.act()
        self.assertEqual(self.view()['status'],'loading')
        with self.assertRaises(ValueError):
            await self.base.fetch(self.g,duty.page())
        self.g.observe(self.h,WAIT)
        self.assertEqual(self.view()['status'],'approve')
        token = await self.act()
        both = await asyncio.gather(self.act(**token),self.act(**token),return_exceptions=True)
        self.assertEqual(sum(isinstance(x,ValueError) for x in both),1)
        self.assertEqual(self.h.sent,[b'\xc8\x06\1\0',b'\xc8\x07\5\0\1'])
        self.g.observe(self.h,b'\xc8\x07\0\1Lake\0')
        self.assertFalse(self.g.admission.record['verified'])
        await self.login(12)
        await self.base.fetch(self.g,five())
        self.assertTrue(self.g.admission.record['verified'])

    async def test_no_unrelated_names_or_officer_approval(self):
        for body in [WAIT[:i] for i in range(len(WAIT))]+[WAIT+b'\0',WAIT.replace(b'Lake',b'West'),
                  WAIT[:-2]+b'\2\0',WAIT[:3]+b'\2'+WAIT[4:]]:
            with self.assertRaises(ValueError):
                applicant(body,'Lake')
        forged = self.view()
        self.h.world['player']['guild']['rank']=10
        with self.assertRaises(ValueError):
            await self.g.admission.action(self.h,self.g,dict(view=forged,token=None))
        self.assertFalse(self.h.sent)

    async def test_target_change_and_stale_preview(self):
        await self.act()
        self.g.observe(self.h,WAIT)
        preview = await self.act()
        self.h.modify = lambda:self.base.peer.update(entry_generation=101)
        with self.assertRaises(ValueError):
            await self.act(**preview)
        self.assertEqual(len(self.h.sent),1)
        self.assertIsNone(self.g.admission.record)

    async def test_lost_receipt_remains_locked_after_restart(self):
        self.become_applicant()
        preview = await self.act()
        async def lose(body,guard):
            self.assertTrue(guard())
            raise OSError()
        self.h.client.send_guarded = lose
        with self.assertRaises(ValueError):
            await self.act(**preview)
        self.g = GuildMembers(self.base.path)
        self.g.admission.config = self.config
        self.assertEqual(self.view()['status'],'unconfirmed')
        with self.assertRaises(ValueError):
            await self.act()
