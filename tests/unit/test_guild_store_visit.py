"""A synthetic clerk and two receipt streams. No live connections."""
import _paths
import asyncio
import unittest
from unittest.mock import patch

import test_guild_store as clerk
import test_guild_store_item as items
from guild_store import GuildStore

DEPOSIT = b'\xc8\x16\2\1\0\0\0\x15\1\0'
WITHDRAW = b'\xc8\x16\3\1\0\0\0\0\1\0'


class Visit(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        c = self.c = clerk.Store('test_empty_once_and_account_only_view')
        c.addCleanup = self.addCleanup
        await c.asyncSetUp()
        h,g = self.h,self.g = c.h,c.g
        h.world['inventory'] = items.world()['inventory']
        h.world['player']['gold'] = 111
        self.v = g.vault
        self.v.visit.mode = 'deposit'
        self.request = dict(c.obj,action='deposit',token=None)
        initial = h.client.send_guarded
        async def send(data,guard):
            await initial(data,guard)
            if data==DEPOSIT:
                self.pocket(9)
                g.observe(h,items.listing())
            if data==WITHDRAW:
                g.observe(h,items.EMPTY)
                self.pocket(10)
        h.client.send_guarded = send

    def pocket(self,count):
        self.h.world['inventory'] = items.world(count)['inventory']
        self.v.observe(self.h,self.g,items.change(count))

    def call(self,obj):
        return self.v.inspect(self.h,self.g,obj)

    async def preview(self):
        out = await self.call(self.request)
        self.assertEqual(set(out),{'guild_store_preview'})
        p = out['guild_store_preview']
        self.assertEqual(set(p),{'token','action','slot','count'})
        self.assertEqual((p['slot'],p['count']),(21,10 if self.request['action']=='deposit' else 9))
        self.assertFalse(self.h.sent)
        return dict(self.request,token=p['token'])

    async def test_open_deposit_pair_close_and_no_balance_claim(self):
        obj = await self.preview()
        self.assertEqual(await self.call(obj),dict(guild_store_result='relogin'))
        self.assertEqual(self.h.sent,[clerk.OPEN,DEPOSIT,clerk.CLOSE])
        self.assertIsNone(self.v.record['counts'])
        self.assertEqual(GuildStore(self.c.path).cycle.status,'relogin')
        with self.assertRaises(ValueError):
            await self.call(obj)

    async def test_withdraw_and_listing_first(self):
        self.c.pending()
        self.v = self.g.vault
        r = self.v.cycle.store.value
        self.v.cycle.verify(r['key'],2,self.h.world,self.c.reply)
        self.v.visit.mode = self.request['action'] = 'withdraw'
        out = await self.call(await self.preview())
        self.assertEqual(out,dict(guild_store_result='relogin'))
        self.assertEqual(self.h.sent,[clerk.OPEN,WITHDRAW,clerk.CLOSE])
        self.assertEqual(GuildStore(self.c.path).cycle.status,'relogin')

    async def test_stale_token_and_changed_bag(self):
        old = await self.preview()
        new = await self.preview()
        for obj in (old,new):
            with self.assertRaises(ValueError):
                await self.call(obj)
        new = await self.preview()
        self.h.world['player']['gold'] -= 1
        with self.assertRaises(ValueError):
            await self.call(new)
        self.assertFalse(self.h.sent)

    async def test_nonempty_before_no_transfer(self):
        self.c.reply = items.listing()
        out = await self.call(await self.preview())
        self.assertEqual(out,dict(guild_store_result='mismatch'))
        self.assertEqual(self.h.sent,[clerk.OPEN,clerk.CLOSE])
        self.assertEqual(self.v.cycle.status,'unused')

    async def test_expiry_inside_write_guard(self):
        token = await self.preview()
        initial = self.h.client.send_guarded
        async def stall(data,guard):
            if data==DEPOSIT:
                with patch('guild_store_visit.monotonic',return_value=10**15):
                    return await initial(data,guard)
            await initial(data,guard)
        self.h.client.send_guarded = stall
        with self.assertRaises(ValueError):
            await self.call(token)
        self.assertEqual(self.h.sent,[clerk.OPEN,clerk.CLOSE])
        self.assertEqual(self.v.cycle.status,'unused')

    async def test_parallel_confirm(self):
        obj = await self.preview()
        out = await asyncio.gather(self.call(obj),self.call(obj),return_exceptions=True)
        self.assertEqual(sum(isinstance(o,ValueError) for o in out),1)
        self.assertEqual(self.h.sent,[clerk.OPEN,DEPOSIT,clerk.CLOSE])

    async def test_optin_and_forbidden_parameter(self):
        for obj in [dict(self.request,slot=21),dict(self.request,actor=1),
                    dict(self.request,quantity=1),dict(self.request,action='withdraw'),
                    dict(self.request,action=None),dict(self.request,token='')]:
            with self.assertRaises(ValueError):
                await self.call(obj)
        self.v.visit.mode = None
        with self.assertRaises(ValueError):
            await self.call(self.request)
        self.assertFalse(self.h.sent)

    async def test_busy_no_close_without_lease(self):
        self.c.reply = b'\xc8\x16\6\2West\0'
        out = await self.call(await self.preview())
        self.assertEqual(out['guild_members']['vault'],dict(status='busy'))
        self.assertEqual(self.h.sent,[clerk.OPEN])
        self.assertEqual(self.v.cycle.status,'unused')

    async def test_disconnect_after_85_no_second_operation(self):
        initial = self.h.client.send_guarded
        async def lose(data,guard):
            if data==DEPOSIT:
                self.assertTrue(guard())
                self.assertEqual(GuildStore(self.c.path).cycle.status,'unknown')
                self.h.sent.append(data)
                self.pocket(9)
                self.h.client.zone = object()
                raise OSError('disconnected')
            await initial(data,guard)
        self.h.client.send_guarded = lose
        obj = await self.preview()
        with self.assertRaises(ValueError):
            await self.call(obj)
        self.g.observe(self.h,items.listing())
        self.assertEqual(self.h.sent,[clerk.OPEN,DEPOSIT])
        old = GuildStore(self.c.path)
        self.assertEqual(old.cycle.status,'unknown')
        self.assertEqual(old.record['status'],'received')
        with self.assertRaises(ValueError):
            old.cycle.check_idle()
        with self.assertRaises(ValueError):
            await self.call(obj)

    async def test_duplicate_after_pair_before_close(self):
        initial = self.h.client.send_guarded
        async def extra(data,guard):
            await initial(data,guard)
            if data==clerk.CLOSE:
                self.g.observe(self.h,items.listing())
        self.h.client.send_guarded = extra
        with self.assertRaises(ValueError):
            await self.call(await self.preview())
        self.assertEqual(self.h.sent,[clerk.OPEN,DEPOSIT,clerk.CLOSE])
        self.assertEqual(GuildStore(self.c.path).cycle.status,'unknown')

    async def test_body_drift_inside_send_lock(self):
        initial = self.h.client.send_guarded
        async def drift(data,guard):
            if data==DEPOSIT:
                self.h.world['inventory'] = items.world(11)['inventory']
            await initial(data,guard)
        self.h.client.send_guarded = drift
        with self.assertRaises(ValueError):
            await self.call(await self.preview())
        self.assertEqual(self.h.sent,[clerk.OPEN,clerk.CLOSE])
        self.assertEqual(self.v.cycle.status,'unused')

    async def test_wrong_clerk_after_open(self):
        initial = self.h.client.send_guarded
        async def move(data,guard):
            await initial(data,guard)
            if data==clerk.OPEN:
                self.h.latest[0]['cell'] = [30,30]
        self.h.client.send_guarded = move
        with self.assertRaises(ValueError):
            await self.call(await self.preview())
        self.assertEqual(self.h.sent,[clerk.OPEN,clerk.CLOSE])
        self.assertEqual(self.v.cycle.status,'unused')

    async def test_revoked_before_write(self):
        initial = self.h.client.send_guarded
        async def revoked(data,guard):
            await initial(data,guard)
            if data==clerk.OPEN:
                self.g.invalidate(self.h)
        self.h.client.send_guarded = revoked
        with self.assertRaises(ValueError):
            await self.call(await self.preview())
        self.assertEqual(self.h.sent,[clerk.OPEN])
        self.assertEqual(self.v.cycle.status,'unused')

    async def test_second_listing_without_item_reply_stops_before_send(self):
        initial = self.h.client.send_guarded
        async def duplicate(data,guard):
            await initial(data,guard)
            if data==clerk.OPEN:
                self.g.observe(self.h,items.listing())
        self.h.client.send_guarded = duplicate
        with self.assertRaises(ValueError):
            await self.call(await self.preview())
        self.assertEqual(self.h.sent,[clerk.OPEN,clerk.CLOSE])
        self.assertEqual(self.v.cycle.status,'unused')

    async def test_bridge_dispatch_and_private_request_fields(self):
        from pathlib import Path
        import struct
        import tempfile
        import bridge
        import standalone
        from test_player_trade import Client
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for module in (bridge, standalone):
            self.enterContext(patch.object(module,'RUNTIME',root))
        self.enterContext(patch.object(standalone,'WEB',root))
        b = standalone.StandaloneBridge()
        b.client = Client()
        b.client.characters,b.client.character = [],dict(pets=[],name='East',slot=1,type=1)
        b.epoch = self.h.epoch
        b.entry_generation = self.h.entry_generation-1
        row = bytearray(106)
        struct.pack_into('<13sxHBBHI',row,0,b'East',57,20,30,8,111)
        struct.pack_into('<HHH',row,71,10,0,10)
        await b.on_packet(struct.pack('<BIH',0x66,100,4)+row+bytes(7),100)
        await b.on_packet(b'\x68\1\x15'+items.change(10)[3:]+b'\0',101)
        b.world.update(self.h.world)
        b.world['pets_snapshot_complete'] = True
        for k in ('epoch','entry_generation','phase','loaded','ready','social_allowed_names',
                  'party_context','_party_current','_party_allowed','motion_proof','motion_attack_tainted',
                  'width','height','flags','latest'):
            setattr(b,k,getattr(self.h,k))
        b.client.character.update(self.h.client.character)
        b.charter.rows = [self.h.charter.last]
        b.guild_members = self.g
        self.assertEqual(self.g.view(b)['guild_members']['vault_item'],'deposit')
        async def send(body,guard):
            self.assertTrue(guard())
            b.client.sent.append(body)
            if body==clerk.OPEN:
                await b.on_packet(items.EMPTY,102)
            if body==DEPOSIT:
                await b.on_packet(items.change(),103)
                await b.on_packet(items.listing(),104)
        b.client.send_guarded = send
        with self.assertRaisesRegex(ValueError,'仅办理'):
            await b.api_post('/api/player-trade',{})
        path = '/api/guild/store'
        preview = (await b.api_post(path,self.request))['guild_store_preview']
        self.assertNotIn('token',str(self.g.view(b)))
        out = await b.api_post(path,dict(self.request,token=preview['token']))
        self.assertEqual(out,dict(guild_store_result='relogin'))
        self.assertEqual(b.client.sent,[clerk.OPEN,DEPOSIT,clerk.CLOSE])
        self.assertEqual(b.world['inventory']['pocket']['21']['count'],9)
        self.assertNotIn('vault_item',self.g.view(b)['guild_members'])
        with self.assertRaisesRegex(ValueError,'公会仓库'):
            await b.api_post('/api/inventory/use-hp',{})
