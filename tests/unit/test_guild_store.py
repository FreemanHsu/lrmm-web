"""Synthetic listing, contention, interrupted ownership and recovery."""
import _paths
import asyncio
import struct
import unittest

from client import ProtocolError
from guild_store import GuildStore,listing
from guild_store_item import identity
import test_guild_store_item as item
import test_guild_departure as departure


EMPTY = b'\xc8\x16\0\0\0'
OPEN = b'\xc8\x16\0\1\0\0\0'
CLOSE = b'\xc8\x16\1\1\0\0\0'


def full(n=20):
    pet = lambda i: struct.pack('<BH13sHBBB',i,278,b'PrivateAlias',35+i,1,2,3)
    item = lambda i: struct.pack('<BHH',i,5917,300+i)
    return (EMPTY[:3]+bytes([n])+b''.join(pet(i) for i in range(n))+
            bytes([n])+b''.join(item(i) for i in range(n)))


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

    def pending(self,withdraw=False):
        h,g = self.h,self.g
        key = identity(g._scope(h),g.rows)
        cycle = g.vault.cycle
        t = cycle.begin('deposit',key,1,1,1,item.world(),EMPTY)
        cycle.observe(t,key,1,1,item.change(),item.world(9))
        cycle.observe(t,key,1,1,item.listing(),item.world(9))
        if withdraw:
            cycle.verify(key,2,item.world(9),item.listing())
            t = cycle.begin('withdraw',key,2,2,1,item.world(9),item.listing())
            cycle.observe(t,key,2,1,item.change(10),item.world())
            cycle.observe(t,key,2,1,EMPTY,item.world())
        self.reply = EMPTY if withdraw else item.listing()
        h.world['inventory'] = item.world(10 if withdraw else 9)['inventory']
        h.world['player']['gold'] = 111
        g.vault = GuildStore(self.path)
        g.vault.enabled = True
        self.assertEqual(g.vault.cycle.status,'relogin')
        with self.assertRaises(ValueError):
            g.vault.cycle.check_idle()

    async def test_independent_clerk_read_checks_both_assets_without_publishing(self):
        self.pending()
        self.assertEqual((await self.read())['guild_store_check'],'stored')
        self.assertEqual(self.h.sent,[OPEN,CLOSE])
        self.assertNotIn('guild_store_check',self.g.view(self.h))
        with self.assertRaises(ValueError):
            GuildStore(self.path).cycle.check_idle()

    async def test_independent_empty_check_after_return_releases_gate(self):
        self.pending(withdraw=True)
        self.assertEqual((await self.read())['guild_store_check'],'returned')
        self.assertEqual(self.h.sent,[OPEN,CLOSE])
        GuildStore(self.path).cycle.check_idle()

    async def test_same_login_map_handoff_does_not_verify(self):
        self.pending()
        self.h.client.login_epoch = 1
        self.assertNotIn('guild_store_check',await self.read())
        self.assertEqual(GuildStore(self.path).cycle.status,'relogin')

    async def test_lost_roster_during_close_cannot_verify(self):
        self.pending()
        send = self.h.client.send_guarded
        async def lose(data,guard):
            await send(data,guard)
            if data==CLOSE:
                self.g.invalidate(self.h)
        self.h.client.send_guarded = lose
        result = await self.read()
        self.assertNotIn('guild_store_check',result)
        self.assertNotIn('guild_store_contents',result)
        self.assertEqual(GuildStore(self.path).cycle.status,'relogin')

    async def test_second_reply_in_same_read_cannot_verify(self):
        self.pending()
        send = self.h.client.send_guarded
        async def conflict(data,guard):
            await send(data,guard)
            if data==OPEN:
                self.g.observe(self.h,EMPTY)
        self.h.client.send_guarded = conflict
        result = await self.read()
        self.assertNotIn('guild_store_check',result)
        self.assertNotIn('guild_store_contents',result)
        self.assertIsNone(result['guild_members']['vault']['counts'])
        self.assertEqual(GuildStore(self.path).cycle.status,'relogin')

    async def test_changed_balance_after_return_keeps_blocking(self):
        self.pending(withdraw=True)
        self.h.world['player']['gold'] += 1
        with self.assertRaises(ValueError):
            await self.read()
        self.assertEqual(self.h.sent,[OPEN,CLOSE])
        self.assertEqual(GuildStore(self.path).cycle.status,'unknown')

    async def test_guard_applies_even_if_vault_view_disabled(self):
        from standalone import StandaloneBridge
        self.pending()
        self.h.guild_members = self.g
        self.g.vault.enabled = False
        for path in ('/api/guild/transfer','/api/guild/duty','/api/player-trade',
                     '/api/quests/action','/api/characters/create','/api/pets/summon'):
            with self.assertRaisesRegex(ValueError,'公会仓库'):
                await StandaloneBridge.api_post(self.h,path,{})
        self.assertFalse(self.h.sent)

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

    async def test_listing_only_in_original_response_and_never_in_replay(self):
        self.reply = full()
        result = await self.read()
        self.assertEqual(result.pop('guild_store_contents'),dict(
            pets=[dict(slot=i,resource=278,level=35+i) for i in range(20)],
            items=[dict(slot=i,item=5917,count=300+i) for i in range(20)]))
        self.assertEqual(self.h.sent,[OPEN,CLOSE])
        self.assertEqual(result,self.g.view(self.h))
        self.assertEqual(result['guild_members']['vault'],dict(status='closed',counts=[20,20]))
        self.assertNotIn('5917',str(result))
        self.assertNotIn('PrivateAlias',str(result))
        self.assertNotIn('5917',self.path.read_text())
        self.assertNotIn('PrivateAlias',self.path.read_text())
        self.g.vault = GuildStore(self.path)
        self.g.vault.enabled = True
        self.assertEqual(self.g.view(self.h),result)
        with self.assertRaises(ValueError):
            await self.read()

    async def test_roster_invalidated_during_close_cannot_receive_contents(self):
        async def stale(data,guard):
            self.assertTrue(guard())
            self.h.sent.append(data)
            if data==OPEN:
                self.g.observe(self.h,full())
            else:
                self.g.invalidate(self.h)
        self.h.client.send_guarded = stale
        result = await self.read()
        self.assertNotIn('guild_store_contents',result)
        self.assertIsNone(result['guild_members']['vault'])
        self.assertEqual(self.h.sent,[OPEN,CLOSE])

    async def test_nonempty_malformed_never_yields_a_partial_catalog(self):
        self.reply = full()[:-1]
        result = await self.read()
        self.assertNotIn('guild_store_contents',result)
        self.assertIsNone(result['guild_members']['vault']['counts'])
        self.assertEqual(self.h.sent,[OPEN,CLOSE])

    def test_zero_id_oversized_alias_repeated_and_truncated_rows(self):
        body = full()
        self.assertEqual(listing(body),(20,20))
        for bad in [body[:i] for i in range(len(body))]+[
                body[:5]+b'\0\0'+body[7:],body[:19]+b'Z'+body[19:],
                body[:25]+b'\0'+body[26:],body[:-5]+body[-10:-5],full(21)]:
            with self.assertRaises(ValueError):
                listing(bad)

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
