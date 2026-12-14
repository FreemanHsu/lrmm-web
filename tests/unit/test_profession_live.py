"""No sockets. Real in-memory dialog reducer, synthetic host and private temporary journal."""
import asyncio
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import _paths
from client import ProtocolError
from profession_live import ProfessionLive, refusal
from profession_session import _TEXT, _FINN_TEXT, _FINN_LABELS, _DITT_TEXT, _DITT_LABELS
from test_profession_chain import item, fox
from quest_level_reward import NEXT
from test_profession_session import Host, log, reply, stack, xp
from test_region_travel import fixture
from types import SimpleNamespace


class LiveTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name).resolve()/'quests.json'
        self.session = ProfessionLive(self.path)
        hashes = patch.dict(_TEXT, {key:sha256(f'离线样本{key}'.encode()).hexdigest()[:16] for key in _TEXT})
        hashes.start()
        self.addCleanup(hashes.stop)
        self.sent = []

    async def make(self, phase, finn=False, ditt=False):
        h = self.host = Host(phase)
        if ditt:
            hashes = patch.dict(_DITT_TEXT, {k:sha256(f'离线样本{k}'.encode()).hexdigest()[:16] for k in _DITT_TEXT})
            hashes.start()
            self.addCleanup(hashes.stop)
            h.world['player'].update(name='迪特', type=0, level=31, experience=str(NEXT[30]),
                                     next_experience=str(NEXT[31]), base_experience=str(NEXT[30]))
            h.client.character.update(name='迪特', type=0)
            h.world['entities']['5:3'].update(resource=269, cell=[152,47])
            h.latest[0].update(cell=[151,47], target=[151,47])
            for slot in range(3):
                h.apply(b'\x67\x00'+fox(201+slot, slot)[2:])
            for slot in range(19):
                h.apply(fox(340+slot, slot))
        if finn:
            hashes = patch.dict(_FINN_TEXT, {k:sha256(f'离线样本{k}'.encode()).hexdigest()[:16] for k in _FINN_TEXT})
            hashes.start()
            self.addCleanup(hashes.stop)
            h.world['player'].update(name='芬莉', type=2)
            h.client.character.update(name='芬莉', type=2)
            h.world['entities']['5:3'].update(resource=322, cell=[70,126])
            h.latest[0].update(cell=[71,126], target=[71,126])
            h.world['quests'] = {str(int(k)+6):v for k,v in h.world['quests'].items() if k!='1'}
            bag = h.world['inventory']['pocket']
            if phase == 1:
                bag['1'] = item(1,4437,10)
            if phase >= 2:
                bag['1'] = item(1,4438)
            if phase == 3:
                bag['7'] = item(7,4444,5)
        h.ready = True
        h.request_lock = asyncio.Lock()
        h.world['entities']['5:3'].update(entry_generation=11,received_ms=2612510061.68575)
        h.publish_dialog = lambda *args: None
        h.emit = lambda *args, **kw: None
        h.task = lambda c: c.close()
        async def write(body, guard):
            if not guard():
                raise ProtocolError('guard refused')
            self.sent.append(body)
        h.client.send_guarded = write
        return await self.session.preview(h,dict(epoch=5,npc_key='5:3',npc_generation=11))

    def feed(self, body):
        self.host.apply(body)
        self.session.observe(self.host,body)

    async def submit(self, candidate):
        self.intent = dict(epoch=5,request_id=f"job-{candidate['revision']}",expected=candidate)
        return await self.session.submit(self.host, self.intent)

    async def ditt_path(self):
        c = await self.make(0, ditt=True)
        for target in (2, 3):
            self.assertEqual((c['quest'], c['action'], c['expected_resource']), (115, 'read', 269))
            await self.submit(c)
            self.feed(reply(target,label=_DITT_LABELS[target]))
            c = self.session.view(self.host)['profession_candidate']
            self.assertEqual(c['choice'],target)
        self.assertEqual(c['action'],'accept')
        await self.submit(c)
        return c

    async def test_ditt_last_pocket_slot_with_three_deployed(self):
        c = await self.ditt_path()
        for packet in (log(115,1),fox(488,19),xp(NEXT[30]+600)):
            self.feed(packet)
            self.assertIsNotNone(self.session.active)
            with self.assertRaises(ValueError):
                ProfessionLive(self.path).check_idle()
        self.feed(reply('accept115'))
        self.assertEqual((await self.submit(c))['status'],'effects_observed')
        self.assertEqual(len(self.sent),3)
        ProfessionLive(self.path).check_idle()
        with self.assertRaises(ValueError):
            self.session.offer(self.host,'5:3')

    async def ditt_reentry(self, epoch, option, extra=(), login=None, label=None):
        if epoch==6:
            await self.ditt_path()
            for packet in (log(115,1),fox(488,19),xp(NEXT[30]+600),reply('accept115')):
                self.feed(packet)
        previous = self.host
        h = self.host = Host(0,epoch)
        for k in ('ready','request_lock','latest','publish_dialog','emit','task'):
            setattr(h,k,getattr(previous,k))
        h.client.character = previous.client.character
        h.client.login_epoch = login or epoch
        h.client.send_guarded = previous.client.send_guarded
        for k in ('player','entities','quests'):
            h.world[k] = deepcopy(previous.world[k])
        for r in previous.pets.snapshot()['records'].values():
            h.apply(b'\x67'+bytes.fromhex(r['projection']['origin']['record_hex']))
        for b in extra:
            h.apply(b)
        self.session = ProfessionLive(self.path)
        h.dialog_session.request('review',3,269)
        packet = reply(option,label=label or _DITT_LABELS[option])
        h.apply(packet)
        self.session.review_ditt(h,packet)
        return self.session.view(h)['profession_candidate']

    async def advance(self,c):
        obj = dict(epoch=self.host.epoch,request_id='part'+str(c['choice']),expected=c)
        return await self.session.submit(self.host,obj)

    async def test_ditt_separate_delivery_and_claim(self):
        c = await self.ditt_reentry(6,12)
        self.assertEqual(c['action'],'deliver')
        await self.advance(c)
        self.feed(b'\x91\x13')
        self.assertEqual((await self.advance(c))['status'],'effects_observed')
        self.assertFalse(self.host.dialog_session.pending)
        self.assertIsNone(await self.ditt_reentry(7,22,login=6))
        self.assertIsNone(await self.ditt_reentry(8,12))
        c = await self.ditt_reentry(9,22)
        self.assertEqual(c['action'],'claim')
        await self.advance(c)
        for b in (log(115,2),log(116,1),xp(NEXT[30]+20600)):
            self.feed(b)
            self.assertIsNotNone(self.session.active)
        self.feed(fox(489,19))
        self.assertEqual((await self.advance(c))['status'],'effects_observed')
        self.assertEqual(len(self.sent),5)
        self.assertFalse(self.host.dialog_session.pending)
        ProfessionLive(self.path).check_idle()

    async def test_ditt_wrong_removal_latches(self):
        c = await self.ditt_reentry(6,12)
        await self.advance(c)
        self.feed(b'\x91\x12')
        self.feed(b'\x91\x13')
        self.assertEqual(self.session.receipt['status'],'unconfirmed')
        with self.assertRaises(ValueError):
            ProfessionLive(self.path).check_idle()

    async def test_ditt_duplicate_and_changed_pets(self):
        c = await self.ditt_reentry(6,12)
        self.host.apply(fox(488,18))
        self.assertEqual((await self.advance(c))['status'],'rejected')
        self.assertIsNone(await self.ditt_reentry(7,12))
        self.assertEqual(len(self.sent),3)

    async def test_ditt_premature_claim_wrong_menu_or_low_level(self):
        self.assertIsNone(await self.ditt_reentry(6,22))
        self.assertIsNone(await self.ditt_reentry(7,12,label='继续'))
        low = bytearray(fox(488,19))
        low[36:38] = bytes((25,0))
        self.assertIsNone(await self.ditt_reentry(8,12,extra=[bytes(low)]))

    async def test_ditt_wrong_reward_quarantined(self):
        await self.ditt_path()
        self.feed(fox(489,19))
        self.assertEqual(self.session.receipt['status'],'unconfirmed')
        with self.assertRaises(ValueError):
            ProfessionLive(self.path).check_idle()

    async def test_ditt_closed_branches_before_send(self):
        await self.make(0,ditt=True)
        h = self.host
        for key in range(114,120):
            h.world['quests'][str(key)] = 1
            with self.assertRaises(ValueError):
                self.session.offer(h,'5:3')
            del h.world['quests'][str(key)]
        h.apply(fox(488,4))
        with self.assertRaises(ValueError):
            self.session.offer(h,'5:3')
        h.apply(fox(450,4))
        h.apply(fox(451,19))
        with self.assertRaises(ValueError):
            self.session.offer(h,'5:3')
        self.assertFalse(self.sent)

    async def test_silent_accept_and_duplicate(self):
        view = await self.make(0)
        for next_choice in (2,12,22,32,42,52):
            self.assertEqual((await self.submit(view))['status'],'pending')
            self.feed(reply(next_choice))
            view = self.session.view(self.host)['profession_candidate']
            self.assertEqual(view['choice'],next_choice)
        self.assertFalse(self.path.exists())
        await self.submit(view)
        with self.assertRaises(ValueError):
            self.session.check_idle()
        self.feed(log(120,1))
        self.assertIsNone(self.host.dialog_session.pending)
        self.assertEqual((await self.submit(view))['status'],'effects_observed')
        self.assertEqual(len(self.sent),7)
        new = ProfessionLive(self.path)
        new.check_idle()
        with self.assertRaises(ValueError):
            new.offer(Host(0),'5:3')

    async def finn_path(self, phase, targets):
        c = await self.make(phase, finn=True)
        for target in targets:
            self.assertEqual(c['expected_resource'],322)
            self.assertEqual((await self.submit(c))['status'],'pending')
            self.feed(reply(target,label=_FINN_LABELS[target]))
            c = self.session.view(self.host)['profession_candidate']
            self.assertEqual(c['choice'],target)
        await self.submit(c)
        return c

    async def test_finn_accept_waits_for_both(self):
        c = await self.finn_path(0,[2,12,22,32,42])
        self.feed(log(126,1))
        self.assertIsNotNone(self.session.active)
        with self.assertRaises(ValueError):
            ProfessionLive(self.path).check_idle()
        self.feed(reply('accept126'))
        self.assertEqual((await self.submit(c))['status'],'effects_observed')
        self.assertEqual(len(self.sent),6)
        ProfessionLive(self.path).check_idle()

    async def test_finn_second_accept_dialog_first(self):
        await self.finn_path(2,[52,62,72,82])
        self.feed(reply('accept127'))
        self.assertIsNotNone(self.session.active)
        self.feed(log(127,1))
        self.assertEqual(self.session.receipt['status'],'effects_observed')
        ProfessionLive(self.path).check_idle()

    async def test_finn_consumption_before_reward(self):
        c = await self.finn_path(1,[])
        self.assertEqual((c['action'],c['choice']),('submit',1))
        for packet in (b'\x85\x01\x00', stack(1,4438), xp(3628),log(126,2)):
            self.feed(packet)
            self.assertIsNotNone(self.session.active)
        self.feed(reply('end126'))
        self.assertEqual(self.session.receipt['status'],'effects_observed')
        ProfessionLive(self.path).check_idle()

    async def test_finn_second_log_first_not_enough(self):
        await self.finn_path(3,[92])
        for packet in (log(127,2),b'\x85\x07\x00',b'\x85\x01\x00',stack(6,4439),
                       xp(NEXT[29]+20000),fox(resource=539)):
            self.feed(packet)
            self.assertIsNotNone(self.session.active)
        self.feed(reply('end127'))
        self.assertEqual(self.session.receipt['status'],'effects_observed')
        ProfessionLive(self.path).check_idle()

    async def test_finn_wrong_dialog_or_quantity(self):
        c = await self.make(1, finn=True)
        self.host.world['inventory']['pocket']['1']['count'] = 9
        self.assertEqual((await self.submit(c))['status'],'rejected')
        with self.assertRaises(ValueError):
            self.session.offer(self.host,'5:3')
        self.assertFalse(self.sent)
        await self.finn_path(0,[])
        self.feed(reply(2,label='不是本次对话'))
        self.assertEqual(self.session.receipt['status'],'unconfirmed')
        self.assertEqual(len(self.sent),1)

    async def test_finn_changed_role_and_missing_debit(self):
        c = await self.make(1, finn=True)
        self.host.world['player']['type'] = 1
        with self.assertRaisesRegex(ValueError,'身份同步'):
            await self.submit(c)
        self.assertFalse(self.sent)
        await self.finn_path(1,[])
        self.feed(stack(5,4438))
        self.assertEqual(self.session.receipt['status'],'unconfirmed')
        with self.assertRaises(ValueError):
            ProfessionLive(self.path).check_idle()

    async def test_initial_contact_is_delivery(self):
        candidate = await self.make(1)
        self.assertEqual(candidate['action'],'submit')
        await self.submit(candidate)
        with self.assertRaises(ValueError):
            ProfessionLive(self.path).check_idle()
        for packet in (stack(5,4427), xp(3628), log(120,2)):
            self.feed(packet)
            self.assertIsNotNone(self.session.active)
        self.feed(reply('end120'))
        self.assertEqual(self.session.receipt['status'],'effects_observed')
        ProfessionLive(self.path).check_idle()
        self.assertEqual(len(self.sent),1)

    async def test_jane_second_read_then_ring_reuses_debited_slot(self):
        c = await self.make(3)
        before = deepcopy(self.host.world['inventory'])
        for target in (150, 151):
            self.assertEqual(c['action'], 'read')
            await self.submit(c)
            self.feed(reply(target))
            self.assertFalse(self.path.exists())
            self.assertEqual(self.host.world['inventory'], before)
            c = self.session.view(self.host)['profession_candidate']
            self.assertEqual(c['choice'], target)
        self.assertEqual(c['action'], 'submit')
        await self.submit(c)
        for packet in (b'\x85\x01\x00', b'\x85\x07\x00', stack(1,4428),
                       xp(NEXT[29]+20000), fox(slot=6), log(121,2)):
            self.feed(packet)
            with self.assertRaises(ValueError):
                ProfessionLive(self.path).check_idle()
        self.feed(reply('end121'))
        self.assertEqual(self.session.receipt['status'], 'effects_observed')
        ProfessionLive(self.path).check_idle()
        self.assertEqual(len(self.sent), 3)

    async def test_disconnect_no_replay(self):
        await self.submit(await self.make(1))
        self.session.phase(self.host,'offline')
        self.assertIsNone(self.session.view(self.host)['profession_operation'])
        with self.assertRaises(ValueError):
            ProfessionLive(self.path).check_idle()
        self.assertEqual(len(self.sent),1)

    async def test_changed_at_write(self):
        candidate = await self.make(1)
        writer = self.host.client.send_guarded
        async def replace(body,guard):
            self.host.world['player']['gold'] += 1
            await writer(body,guard)
        self.host.client.send_guarded = replace
        self.assertEqual((await self.submit(candidate))['status'],'rejected')
        self.assertFalse(self.path.exists() or self.sent or self.host.dialog_session.pending)

    async def test_altered_preview(self):
        c = await self.make(0)
        for change in (dict(choice=52),dict(action='submit'),dict(epoch=True),dict(revision=1.0)):
            with self.assertRaises(ValueError):
                await self.submit(dict(c,**change))
        self.assertFalse(self.sent)

    async def test_changed_entity_timestamp(self):
        view = await self.make(0)
        self.host.world['entities']['5:3']['received_ms'] += .001
        self.assertEqual((await self.submit(view))['status'],'rejected')
        self.assertFalse(self.sent)

    async def test_unexpected_log(self):
        await self.submit(await self.make(1))
        self.feed(log(121,1))
        self.assertEqual(self.session.receipt['status'],'unconfirmed')
        with self.assertRaises(ValueError):
            ProfessionLive(self.path).check_idle()

    def test_ordinary_open_excludes_jane(self):
        h,_=fixture(SimpleNamespace(source='057',resource=265,npc_cell=(88,131),candidate=1,destination='057',bounds=(88,88,131,131)))
        for kind in (0,1,2,3,4):
            h.client.character['type']=h.world['player']['type']=kind
            self.assertEqual(bool(refusal(h,'5:7',26)),kind in (0,2,3))
            self.assertIsNone(refusal(h,'5:7',27))
