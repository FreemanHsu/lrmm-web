"""One invitation to a former member. No live connection."""
import _paths
import asyncio
from unittest.mock import patch
import unittest
from guild_members import GuildMembers
import test_guild_departure as departure


INVITE = b'\xc8\x19N\0\2\0\0\0'
INCOMING = INVITE+b'Pines\0'


class Invite(unittest.IsolatedAsyncioTestCase):
    async def setup(self,leader):
        d = departure.Departure('test_only_one_removal_and_survivors_unchanged')
        d.addCleanup = self.addCleanup
        await d.prepare(False)
        b = self.b = d.b
        h = b.h
        if leader:
            await d.act(**await d.act())
            await b.login(12)
            b.g.departure.configure(d.plan,b.config,h.social_allowed_names)
            await b.base.fetch(b.g,departure.three())
        else:
            b.base.path.with_name('outside').mkdir(mode=0o700)
            b.g = GuildMembers(b.base.path.with_name('outside')/'duty.json')
            b.g.admission.config = b.config
            b.g.departure.configure(d.plan,b.config,h.social_allowed_names)
            h.world['player'].update(name='North',guild=dict(id=8,name='Pines',rank=4))
            h.charter.last.update(owner='North')
            h.client.character.update(name='North')
            h.party_context.name = 'North'
            b.base.peer.update(name='East',level=35)
        h.sent.clear()
        self.g,self.h = b.g,h
        self.inv = self.g.invitation
        self.inv.configure(self.g,'North')

    def view(self):
        return self.g.view(self.h)['guild_invite']

    async def act(self,token=None):
        return await self.inv.action(self.h,self.g,dict(view=self.view(),token=token))

    async def test_confirmed_once_and_refusal_is_only_a_notice(self):
        await self.setup(True)
        self.assertEqual(self.view()['status'],'invite')
        token = await self.act()
        results = await asyncio.gather(self.act(**token),self.act(**token),return_exceptions=True)
        self.assertEqual(sum(isinstance(r,ValueError) for r in results),1)
        self.assertEqual(self.h.sent,[INVITE])
        self.assertEqual(self.view()['status'],'sent')
        self.g.observe(self.h,b'\xc8\x15\0')
        self.assertEqual(self.view()['status'],'refused')
        self.g.observe(self.h,b'\xc8\x15\5')
        self.assertEqual(self.view()['status'],'refused')
        with self.assertRaises(ValueError):
            await self.act()

    async def test_decline_only_authenticated_incoming(self):
        await self.setup(False)
        for fake in [INCOMING[:-1],INCOMING+b'\0',INCOMING.replace(b'Pines',b'Other'),
                     INCOMING.replace(b'N',b'O'),INCOMING.replace(b'\2',b'\3')]:
            self.g.observe(self.h,fake)
            self.assertIsNone(self.view())
        self.g.observe(self.h,INCOMING)
        self.assertEqual(self.view()['status'],'decline')
        self.assertNotIn('identity',self.view())
        await self.act(**await self.act())
        self.assertEqual(self.h.sent,[b'\xc8\x1a\0'+INVITE[2:]])
        self.g.observe(self.h,INCOMING)
        self.assertEqual(self.view()['status'],'declined')
        self.assertIsNone(self.g.view(self.h)['guild_view'])

    async def test_decline_clock_is_anchored_to_receipt_not_preview(self):
        await self.setup(False)
        with patch('guild_invitation.monotonic', return_value=10) as now:
            self.g.observe(self.h, INCOMING)
            original = self.view()
            self.assertEqual(original['local_answer_until_ms'], 40000)
            now.return_value = 35
            self.g.observe(self.h, INCOMING)
            self.assertEqual(self.view(), original)
            for value in [40000.0, 40001, None, True]:
                with self.assertRaises(ValueError):
                    await self.inv.action(self.h, self.g, dict(
                        view=dict(original, local_answer_until_ms=value), token=None))
            token = await self.act()
            now.return_value = 40
            self.assertNotIn('local_answer_until_ms', self.view())
            self.assertEqual(self.view()['status'], 'expired')
            with self.assertRaises(ValueError):
                await self.inv.action(self.h, self.g, dict(view=original, **token))
            self.assertFalse(self.h.sent)
            self.assertFalse(self.inv.records)

    async def test_expired_and_replaced_invites_never_send(self):
        await self.setup(False)
        with patch('guild_invitation.monotonic',return_value=10):
            self.g.observe(self.h,INCOMING)
            token = await self.act()
        with patch('guild_invitation.monotonic',return_value=42):
            self.g.observe(self.h,INCOMING)
            self.assertEqual(self.view()['status'],'expired')
            with self.assertRaises(ValueError):
                await self.act(**token)
        self.assertFalse(self.h.sent)

    async def test_disappearing_target_and_membership_change(self):
        await self.setup(True)
        token = await self.act()
        self.h.modify = lambda:self.b.base.peer.update(entry_generation=200)
        with self.assertRaises(ValueError):
            await self.act(**token)
        self.assertFalse(self.h.sent)
        self.g.observe(self.h,b'\xc8\x1b')
        self.assertIsNone(self.view())

    async def test_guard_does_not_prove_delivery_or_allow_retry_after_disconnect(self):
        await self.setup(True)
        preview = await self.act()
        obj = dict(view=self.view(),**preview)
        states = []
        self.h.emit = lambda _,**kw:states.append(kw['guild_invite']['status'])

        async def broken(body,guard):
            self.assertTrue(guard())
            self.assertEqual(self.view()['status'],'invite_sending')
            self.h.sent.append(body)
            raise OSError()

        self.h.client.send_guarded = broken
        with self.assertRaises(ValueError):
            await self.act(**preview)
        self.assertEqual(states,['invite_sending','invite_uncertain'])
        self.assertEqual(self.view()['status'],'invite_uncertain')
        with self.assertRaises(ValueError):
            await self.inv.action(self.h,self.g,obj)
        self.assertEqual(self.h.sent,[INVITE])
        self.g.observe(self.h,b'\xc8\x15\0')
        self.assertEqual(self.view()['status'],'refused')
        self.assertNotIn('token',self.view())

    async def test_decline_during_drain_cancelled_and_restored(self):
        await self.setup(False)
        self.g.observe(self.h,INCOMING)
        preview = await self.act()

        async def cancelled(body,guard):
            self.assertTrue(guard())
            self.assertEqual(self.view()['status'],'invite_sending')
            raise asyncio.CancelledError()

        self.h.client.send_guarded = cancelled
        with self.assertRaises(asyncio.CancelledError):
            await self.act(**preview)
        self.assertEqual(self.view()['status'],'invite_uncertain')
        fresh = GuildMembers(self.b.base.path.with_name('outside')/'duty.json').invitation
        fresh.configure(self.g,'North')
        self.assertEqual(fresh.view(self.h,self.g)['status'],'invite_uncertain')
        with self.assertRaises(ValueError):
            await fresh.action(self.h,self.g,dict(view=fresh.view(self.h,self.g),token=None))
        self.assertFalse(self.h.sent)
        self.h.entry_generation += 1
        self.assertIsNone(fresh.view(self.h,self.g))

    async def test_reply_observed_during_drain_wins_over_transport_error(self):
        await self.setup(True)
        async def replied(body,guard):
            self.assertTrue(guard())
            self.g.observe(self.h,b'\xc8\x15\0')
            self.assertEqual(self.view()['status'],'refused')
            raise TimeoutError()
        self.h.client.send_guarded = replied
        with self.assertRaises(ValueError):
            await self.act(**await self.act())
        self.assertEqual(self.view()['status'],'refused')

    async def test_early_wakeup_cannot_extend_or_cancel_local_lease(self):
        await self.setup(False)
        tasks = []
        self.h.task = tasks.append
        with patch('guild_invitation.monotonic',return_value=10) as clock:
            self.g.observe(self.h,INCOMING)
            await self.act()
            delays = []
            async def wake(delay):
                delays.append(delay)
                self.assertLessEqual(len(delays),2)
                clock.return_value = 39.75 if len(delays)==1 else 40
            with patch('guild_invitation.asyncio.sleep',side_effect=wake):
                await tasks.pop()
            self.assertEqual(delays,[30,0.25])
            self.assertEqual(self.view()['status'],'expired')
            self.assertIsNone(self.inv.offer)
            self.assertFalse(self.h.sent)
