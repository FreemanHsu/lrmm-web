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
from profession_session import _TEXT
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

    async def make(self, phase):
        h = self.host = Host(phase)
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
