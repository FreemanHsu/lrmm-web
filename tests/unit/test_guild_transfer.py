"""No connections. Exercise both sides of the isolated transfer."""
import _paths
import asyncio
import unittest
from unittest.mock import patch

from guild_members import GuildMembers
import test_guild_duty as duty
import test_guild_members as m
from test_region_travel import collision


def page(swapped=False):
    rows = [m.person(1,10 if swapped else 12,'East'),m.person(2,12 if swapped else 11,'West'),
            m.person(3,10,'South'),m.person(4,10,'North')]
    return b'\xc8\x05\0\1'+rows[int(swapped)]+b'\4'+b''.join(x+m.DETAIL for x in rows)+b'\4\0'


class Transfer(unittest.IsolatedAsyncioTestCase):
    async def prepare(self,leader):
        setup = duty.Duty('test_race_invalidates_and_exact_relogin')
        setup.addCleanup = self.addCleanup
        await setup.asyncSetUp()
        h = self.h = setup.h
        self.path = setup.path
        self.peer = setup.peer
        self.peer.update(level=35)
        self.owner = owner = 'East' if leader else 'West'
        if not leader:
            h.party_context.name = owner
            h.world['player'].update(name=owner)
            h.world['player']['guild']['rank'] = 11
            h.charter.last.update(owner=owner)
            h.client.character.update(name=owner)
            self.peer.update(name='East')
        h.charter.last['founders'] = ['East','West','North','South']
        self.g = g = GuildMembers(self.path)
        self.tx = g.transfer
        self.tx.pair = ('East','West')
        await self.fetch()
        h.sent.clear()

    async def fetch(self,swapped=False):
        g,h = self.g,self.h
        await g.query(h,dict(epoch=h.epoch,entry_generation=h.entry_generation,revision=g.revision))
        g.observe(h,page(swapped))

    def view(self):
        return self.g.view(self.h)['guild_members']['transfer']

    def request(self,token=None):
        return dict(epoch=self.h.epoch,entry_generation=self.h.entry_generation,revision=self.g.revision,
                    transfer=self.view(),token=token)

    async def preview(self):
        token = await self.tx.action(self.h,self.g,self.request())
        return self.request(**token)

    async def test_proposal_once_with_new_login_and_exact_swapped_ranks(self):
        await self.prepare(True)
        g,h = self.g,self.h
        self.assertEqual(self.view()['status'],'propose')
        body = await self.preview()
        out = await asyncio.gather(*(self.tx.action(h,g,body) for _ in range(2)),return_exceptions=True)
        self.assertEqual(sum(isinstance(x,ValueError) for x in out),1)
        self.assertEqual(h.sent,[b'\xc8\x0f\x02\0\0'])
        self.assertIsNone(g.view(h)['guild_view'])
        g.observe(h,b'\xc8\x0f\0')
        self.assertTrue(self.tx.unresolved)
        self.assertEqual(self.tx.record['result'],0)
        h.epoch+=1
        h.world['map_collision']=collision(h)
        self.g = GuildMembers(self.path)
        await self.fetch()
        self.assertTrue(self.g.transfer.unresolved)
        self.g.clear()
        h.world['player']['guild']['rank']=10
        await self.fetch(True)
        self.assertTrue(self.g.transfer.record['verified'])
        self.assertFalse(self.g.view(h)['guild_members']['duties'])
        with self.assertRaises(ValueError):
            await self.g.transfer.action(h,self.g,body)

    async def test_only_current_invitation_is_actionable(self):
        await self.prepare(False)
        h,g = self.h,self.g
        for value in (b'\xc8\x10\0', b'\xc8\x01',b'\xc8\x0f\0'):
            g.observe(h,value)
        self.assertEqual(self.view()['status'],'waiting')
        with self.assertRaises(ValueError):
            await self.preview()
        g.observe(h,b'\xc8\x10')
        self.assertEqual(self.view()['status'],'accept')
        confirm = await self.preview()
        await self.tx.action(h,g,confirm)
        self.assertEqual(h.sent,[b'\xc8\x10\x01'])
        self.assertIsNone(g.model)
        g.observe(h,b'\xc8\x1b')
        self.assertTrue(self.tx.unresolved)
        h.epoch+=1
        h.world['map_collision']=collision(h)
        h.world['player']['guild']['rank']=12
        g.clear()
        await self.fetch(True)
        self.assertTrue(self.tx.record['verified'])

    async def test_deadline_is_private_stable_and_rechecked_during_send(self):
        await self.prepare(False)
        g,h = self.g,self.h
        self.assertNotIn('local_answer_until_ms',self.view())
        with patch('guild_transfer.monotonic',return_value=100) as now:
            g.observe(h,b'\xc8\x10')
            self.assertEqual(self.view()['local_answer_until_ms'],130000)
            now.return_value = 127
            g.observe(h,b'\xc8\x10')
            self.assertEqual(self.view()['local_answer_until_ms'],130000)
            proposal = self.request()
            for value in (130000.0, True, 131000):
                bad = dict(proposal,transfer=dict(proposal['transfer'],local_answer_until_ms=value))
                with self.assertRaises(ValueError):
                    await self.tx.action(h,g,bad)
            confirm = await self.preview()
            h.modify = lambda:setattr(now,'return_value',130)
            with self.assertRaises(ValueError):
                await self.tx.action(h,g,confirm)
            self.assertEqual(self.view()['status'],'expired')
            self.assertNotIn('local_answer_until_ms',self.view())
        self.assertFalse(h.sent)
        self.assertIsNone(self.tx.record)

    async def test_early_wakeup_does_not_retire_preview_or_miss_expiry(self):
        await self.prepare(False)
        g,h = self.g,self.h
        tasks = []
        h.task = tasks.append
        with patch('guild_transfer.monotonic',return_value=100) as now:
            g.observe(h,b'\xc8\x10')
            await self.preview()
            delays = []
            async def step(delay):
                self.assertIsNotNone(self.tx.offer)
                delays.append(delay)
                now.return_value = 129 if len(delays)==1 else 130
            with patch('guild_transfer.asyncio.sleep',step),patch.object(g,'publish') as publish:
                await tasks[0]
                self.assertEqual(delays,[30,1])
                publish.assert_called_once_with(h)
                self.assertIsNone(self.tx.offer)

    async def test_leader_confirm_at_local_deadline_never_writes(self):
        await self.prepare(True)
        with patch('guild_transfer.monotonic',return_value=100) as now:
            self.assertNotIn('local_answer_until_ms', self.view())
            confirm = await self.preview()
            now.return_value = 130
            with self.assertRaises(ValueError):
                await self.tx.action(self.h,self.g,confirm)
            self.assertFalse(self.h.sent)
            self.assertIsNone(self.tx.record)
            fresh = await self.preview()
            self.assertNotEqual(fresh['token'],confirm['token'])
            await self.tx.action(self.h,self.g,fresh)
            self.assertEqual(len(self.h.sent),1)

    async def test_expiry_and_duplicate_notifications(self):
        await self.prepare(False)
        g,h = self.g,self.h
        with patch('guild_transfer.monotonic',return_value=100):
            g.observe(h,b'\xc8\x10')
            confirm = await self.preview()
        with patch('guild_transfer.monotonic',return_value=250):
            g.observe(h,b'\xc8\x10')
            self.assertEqual(self.view()['status'],'expired')
            with self.assertRaises(ValueError):
                await self.tx.action(h,g,confirm)
        self.assertFalse(h.sent)

    async def test_offline_changed_peer_or_concurrent_promotion(self):
        await self.prepare(True)
        h,g = self.h,self.g
        g.duty.enabled = True
        self.peer['level']=29
        self.assertEqual(g.view(h)['guild_members']['duties'],[])
        self.assertIsNone(self.view())
        self.peer['level']=35
        body = await self.preview()
        g.duty.enabled = True
        with self.assertRaises(ValueError):
            await g.duty.action(h,g,dict(epoch=h.epoch,entry_generation=h.entry_generation,revision=g.revision,
                                         target='West',grade=11,token=None))
        h.modify = lambda:self.peer.update(entry_generation=93)
        with self.assertRaises(ValueError):
            await self.tx.action(h,g,body)
        self.assertFalse(h.sent)
        self.assertIsNone(self.tx.record)

    async def test_disconnect_after_guard_never_reopens(self):
        await self.prepare(True)
        async def broken(payload,guard):
            self.assertTrue(guard())
            raise OSError()
        self.h.client.send_guarded = broken
        with self.assertRaises(ValueError):
            await self.tx.action(self.h,self.g,await self.preview())
        self.g = GuildMembers(self.path)
        self.assertTrue(self.g.transfer.unresolved)
