"""Full synthetic clerk visits, including exclusive opening and explicit release."""
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import _paths
from guild_members import GuildMembers
from guild_store import GuildStore
import test_guild_store_item as items
import test_guild_members as m
from test_guild_delivery import bag, FULL, EMPTY
from test_region_travel import collision


class DeliveryVisits(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.shared = self.root/'exchange'
        for folder in (self.shared,self.root/'East',self.root/'West'):
            folder.mkdir(mode=0o700)
        self.stock = EMPTY
        self.writes = []
        self.bags = dict(East=items.world(),West=bag())

    async def start(self,name,epoch,mode,other_online=False):
        b = m.Members()
        b.setUp()
        h = self.h = b.h
        leader = name=='East'
        self.account = 11 if leader else 22
        slot = 2 if leader else 0
        h.epoch = epoch
        h.client.login_epoch = epoch
        h.world['map_collision'] = collision(h)
        h.social_allowed_names = m.ALLOWED|{'North','South','Last'}
        h.world['player'].update(name=name,guild=dict(id=8,name='Pines',rank=12 if leader else 10),
                                 gold=self.bags[name]['player']['gold'])
        h.world['inventory'] = self.bags[name]['inventory']
        h.client.character.update(name=name,slot=slot)
        h.charter.last.update(owner=name,slot=slot,founders=['East','West','South','North'])
        h.charter.check_idle = h.check_shop_idle = lambda:None
        h.party_context = SimpleNamespace(name=name,owner=(self.account,slot),members={},invitation=None,
                                         pending=lambda:False,uncertain=False)
        h._party_allowed = h._party_current
        h.dialog_session = SimpleNamespace(pending=None,dialog=None,uncertain=False)
        self.path = self.root/name/'guild-store-journal.json'
        g = self.g = GuildMembers(self.root/name/'duty.json')
        g.admission.config = 8,'Pines','East','Last'
        g.departure.configure('remove,North',g.admission.config,h.social_allowed_names)
        v = g.vault
        v.enabled = True
        v.configure_delivery(mode,'West',self.shared)
        page = b'\xc8\x05\0\1'+m.A+b'\3'
        for i,n in enumerate(('East','West','South'),1):
            page += m.person(i,12 if i==1 else 10,n)+m.DETAIL[:-1]+bytes([n==name or other_online])
        await g.query(h,dict(epoch=epoch,entry_generation=h.entry_generation,revision=g.revision))
        g.observe(h,page+b'\3\0')
        self.obj = dict(epoch=epoch,entry_generation=h.entry_generation,revision=g.revision)
        self.assertTrue(g.model)
        self.assertEqual(h.sent,[b'\xc8\x05\x01\x00\x01'])
        h.sent.clear()
        def ack(data):
            if data==self.packet(0):
                g.observe(h,self.stock)
            elif data==self.packet(2):
                self.assertTrue(leader)
                self.writes.append((name,'give'))
                self.stock = FULL
                g.observe(h,FULL)
                self.bags[name] = items.world(9)
                h.world['inventory'] = self.bags[name]['inventory']
                v.observe(h,g,items.change())
            elif data==self.packet(3):
                self.assertFalse(leader)
                self.writes.append((name,'take'))
                self.bags[name] = bag(13)
                h.world['inventory'] = self.bags[name]['inventory']
                v.observe(h,g,items.change(13,slot=6))
                self.stock = EMPTY
                g.observe(h,EMPTY)
            else:
                self.assertEqual(data,self.packet(1))
        async def send(data,guard):
            self.assertTrue(guard())
            h.sent.append(data)
            ack(data)
        h.client.send_guarded = send

    def packet(self,mode):
        body = struct.pack('<BBBI',0xc8,0x16,mode,self.account)
        return body if mode<2 else body+struct.pack('<BH',21 if mode==2 else 17,1)

    def call(self,**extra):
        return self.g.vault.inspect(self.h,self.g,dict(self.obj,**extra))

    async def preview(self,mode):
        meta = self.g.view(self.h)['guild_members']
        self.assertEqual(meta.get('vault_item'),mode)
        expected = 'West' if mode=='give' else 'East'
        self.assertEqual(meta['vault_peer'],expected)
        first = (await self.call(action=mode,token=None))['guild_store_preview']
        self.assertEqual(first['peer'],expected)
        self.assertEqual(first['slot'],21 if mode=='give' else 6)
        self.assertEqual(self.h.sent,[])
        self.assertNotIn(first['token'],str(self.g.view(self.h)))
        return dict(action=mode,token=first['token'])

    async def reserve(self):
        await self.start('West',100,'reserve')
        self.assertEqual(await self.call(**await self.preview('reserve')),dict(guild_store_result='reserved'))
        self.assertEqual(self.h.sent,[self.packet(0),self.packet(1)])
        with self.assertRaises(ValueError):
            GuildStore(self.path).check_idle()

    async def move(self,name,epoch,mode):
        await self.start(name,epoch,mode)
        request = await self.preview(mode)
        self.assertEqual(await self.call(**request),dict(guild_store_result='relogin'))
        with self.assertRaises(ValueError):
            await self.call(**request)
        self.assertEqual(self.h.sent,[self.packet(0),self.packet(2 if mode=='give' else 3),self.packet(1)])
        with self.assertRaises(ValueError):
            GuildStore(self.path).check_idle()

    async def check(self,name,epoch,status):
        await self.start(name,epoch,'check')
        result = await self.call()
        self.assertEqual(result.get('guild_delivery_check'),status)
        self.assertNotIn('guild_delivery_check',self.g.view(self.h))
        self.assertEqual(self.h.sent,[self.packet(0),self.packet(1)])

    async def test_two_gateways_seven_clerk_visits(self):
        await self.reserve()
        await self.move('East',10,'give')
        await self.check('East',11,'stored')
        await self.move('West',101,'take')
        await self.check('West',102,'received')
        await self.check('East',12,'reviewed')
        with self.assertRaises(ValueError):
            GuildStore(self.path).check_idle()
        await self.check('West',103,'delivered')
        await self.start('East',13,'check')
        self.assertEqual(self.h.sent,[])
        self.assertTrue(self.g.view(self.h)['guild_members']['vault_reconciled'])
        self.assertEqual(self.g.vault.visit.cycle.store.value['closed'],13)
        self.g.invalidate(self.h)
        self.assertNotIn('vault_reconciled',self.g.view(self.h)['guild_members'])
        for name in self.bags:
            GuildStore(self.root/name/'guild-store-journal.json').check_idle()
        self.assertEqual(self.writes,[('East','give'),('West','take')])
        self.assertEqual((self.stock,self.bags),(EMPTY,dict(East=items.world(9),West=bag(13))))

    async def test_restarting_without_delivery_mode_keeps_sender_frozen_until_member_final(self):
        await self.reserve()
        await self.move('East',10,'give')
        await self.check('East',11,'stored')
        await self.move('West',101,'take')
        await self.check('West',102,'received')
        await self.start('East',12,'check')
        await self.call()
        with self.assertRaises(ValueError):
            GuildStore(self.path).check_idle()
        await self.start('East',13,'check')
        self.assertNotIn('vault_reconciled',self.g.view(self.h)['guild_members'])
        with self.assertRaises(ValueError):
            self.g.vault.check_idle()
        cycle = self.g.vault.visit.cycle
        final = cycle.store.value['final']
        cycle.store.write(dict(cycle.store.value,closed=final))
        with self.assertRaises(ValueError):
            GuildStore(self.path).check_idle()

    async def test_ambiguity_on_prepare_never_arms_give(self):
        await self.start('West',100,'reserve')
        token = await self.preview('reserve')
        send = self.h.client.send_guarded
        async def duplicate(data,guard):
            await send(data,guard)
            if data==self.packet(0):
                self.g.observe(self.h,EMPTY)
        self.h.client.send_guarded = duplicate
        with self.assertRaises(ValueError):
            await self.call(**token)
        await self.start('East',10,'give')
        self.assertNotIn('vault_item',self.g.view(self.h)['guild_members'])
        self.assertEqual(self.writes,[])

    async def test_wrong_actor_or_simultaneous_online(self):
        await self.reserve()
        for who,mode,others in [('East','take',False),('West','give',False),('East','give',True)]:
            await self.start(who,110,mode,others)
            self.assertNotIn('vault_item',self.g.view(self.h)['guild_members'])
            with self.assertRaises(ValueError):
                await self.call(action=mode,token=None)
            self.assertFalse(self.h.sent)

    async def test_unexpected_admission_or_transfer_retires_preview(self):
        await self.reserve()
        for epoch,notice in enumerate((b'\xc8\x07\0',b'\xc8\x0f\0'),10):
            await self.start('East',epoch,'give')
            token = await self.preview('give')
            self.g.observe(self.h,notice)
            self.assertIsNone(self.g.view(self.h)['guild_view'])
            with self.assertRaises(ValueError):
                await self.call(**token)
            self.assertFalse(self.h.sent)

    async def test_revoked_while_waiting_to_submit(self):
        await self.reserve()
        await self.start('East',10,'give')
        token = await self.preview('give')
        send = self.h.client.send_guarded
        async def revoke(data,guard):
            if data==self.packet(2):
                self.g.invalidate(self.h)
            await send(data,guard)
        self.h.client.send_guarded = revoke
        with self.assertRaises(ValueError):
            await self.call(**token)
        self.assertEqual(self.writes,[])
        self.assertEqual(self.g.vault.visit.cycle.status,'unused')
        self.assertEqual(self.g.vault.record['status'],'received')

    async def test_loss_after_transfer_keeps_both_held_on_restart(self):
        await self.reserve()
        await self.start('East',10,'give')
        token = await self.preview('give')
        send = self.h.client.send_guarded
        async def lose(data,guard):
            if data==self.packet(2):
                self.assertTrue(guard())
                self.g.observe(self.h,FULL)
                self.h.client.zone = object()
                raise OSError('transport')
            await send(data,guard)
        self.h.client.send_guarded = lose
        with self.assertRaises(ValueError):
            await self.call(**token)
        for owner in self.bags:
            with self.assertRaises(ValueError):
                GuildStore(self.root/owner/'guild-store-journal.json').check_idle()
        await self.start('West',101,'take')
        self.assertNotIn('vault_item',self.g.view(self.h)['guild_members'])

    async def test_directory_and_old_round_trip_are_not_exchange_authority(self):
        path = self.root/'East'/'guild-store-journal.json'
        v = GuildStore(path)
        v.enabled = True
        for directory in (self.root/'East',Path('exchange')):
            with self.assertRaises(ValueError):
                v.configure_delivery('give','West',directory)
        self.shared.chmod(0o755)
        with self.assertRaises(ValueError):
            v.configure_delivery('give','West',self.shared)
        self.shared.chmod(0o700)
        v.cycle.begin('deposit',items.KEY,1,1,1,items.world(),EMPTY)
        with self.assertRaises(ValueError):
            v.configure_delivery('give','West',self.shared)
        self.assertFalse(v.visit.mode)

    async def test_changed_or_busy_clerk_never_transfers(self):
        await self.reserve()
        self.stock = FULL
        await self.start('East',10,'give')
        self.assertEqual(await self.call(**await self.preview('give')),dict(guild_store_result='mismatch'))
        self.assertEqual(self.h.sent,[self.packet(0),self.packet(1)])
        self.stock = b'\xc8\x16\6\2West\0'
        await self.start('East',11,'give')
        out = await self.call(**await self.preview('give'))
        self.assertEqual(out['guild_members']['vault'],dict(status='busy'))
        self.assertEqual(self.h.sent,[self.packet(0)])
        self.assertEqual(self.writes,[])
