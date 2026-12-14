"""Synthetic listing, contention, interrupted ownership and recovery."""
import _paths
import asyncio
import unittest

from client import ProtocolError
from guild_store import GuildStore,listing
import test_guild_departure as departure


EMPTY = b'\xc8\x16\0\0\0'
OPEN = b'\xc8\x16\0\1\0\0\0'
CLOSE = b'\xc8\x16\1\1\0\0\0'


class Store(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        d = departure.Departure('test_only_one_removal_and_survivors_unchanged')
        d.addCleanup = self.addCleanup
        await d.prepare(False)
        b = d.b
        await d.act(**await d.act())
        await b.login(12)
        h,g = self.h,self.g = b.h,b.g
        g.departure.configure(d.plan,b.config,h.social_allowed_names)
        await b.base.fetch(g,departure.three())
        h.sent.clear()
        g.vault.enabled = True
        self.obj = dict(epoch=h.epoch,entry_generation=h.entry_generation,revision=g.revision)
        self.path = b.base.path.with_name('guild-store-journal.json')
        self.reply = EMPTY
        async def send(data,guard):
            if not guard():
                raise ProtocolError('stale')
            h.sent.append(data)
            if data==OPEN:
                g.observe(h,self.reply)
        h.client.send_guarded = send

    def read(self):
        return self.g.vault.inspect(self.h,self.g,self.obj)

    async def test_empty_once_and_account_only_view(self):
        out = await asyncio.gather(self.read(),self.read(),return_exceptions=True)
        self.assertEqual(sum(isinstance(x,ValueError) for x in out),1)
        self.assertEqual(self.h.sent,[OPEN,CLOSE])
        self.assertEqual(self.g.view(self.h)['guild_members']['vault'],dict(status='closed',counts=[0,0]))
        self.assertEqual(GuildStore(self.path).record['status'],'released_request')
        self.h.world['player']['guild']['rank']=4
        self.assertIsNone(self.g.view(self.h)['guild_members'])

    async def test_busy_never_releases_another_members_lock(self):
        self.reply = b'\xc8\x16\6\2North\0'
        result = await self.read()
        self.assertEqual(self.h.sent,[OPEN])
        self.assertEqual(result['guild_members']['vault'],dict(status='busy'))
        self.assertNotIn('North',str(result))

    async def check_stale_reply(self,change,reply):
        async def stale(data,guard):
            self.assertTrue(guard())
            self.h.sent.append(data)
            change()
            self.g.observe(self.h,reply)
            raise OSError('connection lost')
        self.h.client.send_guarded = stale
        with self.assertRaises(ValueError):
            await self.read()
        self.assertEqual(self.h.sent,[OPEN])
        self.assertIsNone(self.g.vault.waiter)
        self.g.observe(self.h,EMPTY)
        restored = GuildStore(self.path)
        self.assertEqual(restored.record['status'],'requested')
        self.assertIsNone(restored.record['counts'])

    async def test_busy_on_replacement_connection_cannot_finish_an_old_request(self):
        await self.check_stale_reply(lambda:setattr(self.h.client,'zone',object()),b'\xc8\x16\6\2West\0')
        self.assertEqual(self.g.view(self.h)['guild_members']['vault'],dict(status='unknown'))

    async def test_invalidated_roster_cannot_accept_an_old_listing(self):
        await self.check_stale_reply(lambda:self.g.invalidate(self.h),EMPTY)
        self.assertEqual(self.g.view(self.h)['guild_members']['status'],'changed')

    async def test_two_strings_are_not_one_busy_notice(self):
        await self.check_stale_reply(lambda:None,b'\xc8\x16\6\2A\0B\0')

    async def test_revoked_after_response_never_closes_or_reopens(self):
        async def revoked(data,guard):
            if not guard():
                raise ProtocolError('changed')
            self.h.sent.append(data)
            self.g.observe(self.h,EMPTY)
            self.g.invalidate(self.h)
        self.h.client.send_guarded = revoked
        with self.assertRaises(ValueError):
            await self.read()
        self.assertEqual(self.h.sent,[OPEN])
        self.assertEqual(GuildStore(self.path).record['status'],'received')
        self.assertIsNone(self.g.view(self.h)['guild_members']['vault'])
        self.assertFalse(self.g.view(self.h)['guild_view'])
        with self.assertRaises(ValueError):
            await self.read()
        self.assertEqual(self.h.sent,[OPEN])

    async def test_invalid_list_not_empty_and_no_duplicate_close(self):
        self.reply = EMPTY+b'\0'
        result = await self.read()
        self.assertIsNone(result['guild_members']['vault']['counts'])
        self.g.observe(self.h,EMPTY)
        self.assertIsNone(self.g.vault.record['counts'])
        self.assertEqual(self.h.sent,[OPEN,CLOSE])

    async def test_disconnect_never_reopens_or_closes_another_connection(self):
        async def lost(data,guard):
            if not guard():
                raise ProtocolError('changed')
            self.h.sent.append(data)
            self.g.observe(self.h,EMPTY)
            self.h.client.zone = object()
        self.h.client.send_guarded = lost
        with self.assertRaises(ValueError):
            await self.read()
        self.g.vault = GuildStore(self.path)
        self.g.vault.enabled = True
        with self.assertRaises(ValueError):
            await self.read()
        self.assertEqual(self.h.sent,[OPEN])
        self.assertEqual(self.g.view(self.h)['guild_members']['vault']['status'],'unknown')

    async def test_changed_location_before_guard_and_disabled_by_default(self):
        self.g.vault.enabled=False
        with self.assertRaises(ValueError):
            await self.read()
        self.g.vault.enabled=True
        async def moved(data,guard):
            self.h.latest[0]['cell']=[30,30]
            guard()
        self.h.client.send_guarded = moved
        with self.assertRaises(ValueError):
            await self.read()
        self.assertFalse(self.h.sent or self.path.exists())

    def test_nonempty_and_truncated(self):
        pet=b'\0\2\0Pet\0'+bytes(5)
        item=b'\3\4\0\1\0'
        full=EMPTY[:3]+b'\1'+pet+b'\1'+item
        self.assertEqual(listing(full),(1,1))
        for body in [full[:i] for i in range(len(full))]+[full+b'\0',EMPTY[:3]+b'\2'+pet*2+b'\0',
                                                          EMPTY[:4]+b'\2'+item*2]:
            with self.assertRaises(ValueError):
                listing(body)
