"""Root API -> session -> sole reader -> durable journal, entirely offline.

Real Connection framing and temporary files; no sockets, accounts or SQL.
Name validation is an explicit seam, not a production policy claim.
"""
import _paths
import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import client as transport
import standalone
from entry import characters
from protocol import crypt, frame
from test_selection_templates_review import MemoryReader, MemoryWriter
from test_client_character_creation import BODY, OLD_LIST, FRESH_LIST


class CreationIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.runtime = Path(self.tmp.name).resolve()
        self.runtime_patch = patch.object(standalone, 'RUNTIME', self.runtime)
        self.runtime_patch.start(); self.addCleanup(self.runtime_patch.stop)
        import bridge
        bridge_runtime = patch.object(bridge, 'RUNTIME', self.runtime)
        bridge_runtime.start(); self.addCleanup(bridge_runtime.stop)
        self.policy_patch = patch('character_creation_session.load_policy', return_value=object())
        self.policy_patch.start(); self.addCleanup(self.policy_patch.stop)
        self.name_patch = patch('character_creation_intent.validate_creation_name',
                                side_effect=lambda name, policy: name.encode('ascii'))
        self.name_patch.start(); self.addCleanup(self.name_patch.stop)
        self.b = standalone.StandaloneBridge()
        self.reader, self.writer = MemoryReader(), MemoryWriter()
        self.c = transport.GameClient(lambda *a: None, self.b.set_phase, self.b.trace)
        self.manager = transport.Connection(self.reader, self.writer, 29, 'manager', self.b.trace)
        self.manager.envelope = b'FAKE\0'
        self.c.connections.append(self.manager)
        self.c.characters = characters(OLD_LIST)
        self.b.client = self.c; self.b.desired = True; self.b.epoch += 1
        self.c.character_selector = lambda rows: self.b.choose_character(self.c, rows)
        self.tasks = [asyncio.create_task(self.c._select_on_manager(self.manager))]
        await self.until(lambda: self.b.character_selection is not None)
        self.identity = {k: self.b.character_selection[k] for k in ('epoch', 'selection_id')}
        request = self.spawn(self.b.api_post('/api/characters/templates', self.identity))
        await self.until(lambda: self.writes() == [b'\x03'])
        self.feed(BODY)
        await asyncio.wait_for(request, 1)
        self.body = dict(self.identity, slot=1, type=0, head=8569,
                        attributes=dict(str=9, dex=4, aim=4, luck=4),
                        name='Probe1707', request_id='offline-integration')

    async def asyncTearDown(self):
        await self.c.close()
        for task in self.tasks: task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)

    def spawn(self, coro):
        task = asyncio.create_task(coro); self.tasks.append(task); return task

    async def until(self, condition):
        for _ in range(200):
            if condition(): return
            await asyncio.sleep(0)
        self.fail('Offline integration did not settle')

    def feed(self, body):
        self.reader.feed_data(frame(body, 3, self.manager.mix))

    def writes(self):
        return [crypt(raw[3:], raw[2], self.manager.mix)[5:] for raw in self.writer.writes]

    def persisted(self):
        return json.loads((self.runtime/'character-creation-journal.json').read_text())

    async def submit(self):
        task = self.spawn(self.b.api_post('/api/characters/create', self.body))
        await self.until(lambda: len(self.writes()) == 2)
        return task

    async def test_success_requires_real02_new_lobby_and_keeps_durable_watermark(self):
        request = await self.submit()
        self.assertEqual(self.persisted()['status'], 'pending')
        self.assertEqual(self.writes()[1][0], 5)
        self.assertEqual(len(self.writes()[1]), 27)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/characters/select', dict(self.identity, slot=0, name='Synthetic'))
        self.feed(b'\x05\x00')
        await self.until(lambda: len(self.writes()) == 3)
        self.assertEqual(self.writes()[2], b'\x02')
        self.assertFalse(request.done())
        self.assertTrue(self.b._creation_journal.blocked)
        self.feed(FRESH_LIST)
        await self.until(lambda: self.b.character_selection is not None and
                         self.b.character_selection['selection_id'] > self.identity['selection_id'])
        result = await asyncio.gather(request, return_exceptions=True)
        # A completed HTTP snapshot may win before the new02 lobby is published;
        # otherwise the post-await guard rejects it. Neither can edit new state.
        self.assertTrue(isinstance(result[0], ValueError) or result[0]['status'] == 'created_unverified')
        self.assertIsNone(self.b.creation_operation)
        self.assertTrue(self.b.creation_last_result['listed'])
        self.assertFalse(self.b._creation_journal.blocked)
        self.assertEqual([r['name'] for r in self.b.character_selection['characters']], ['Synthetic', 'Probe1707'])
        self.assertIsNone(self.b._selected_character)
        newbody = dict(self.body, selection_id=self.b.character_selection['selection_id'], slot=2,
                       request_id='second-manager-intent')
        await self.b.api_post('/api/characters/templates', {k:newbody[k] for k in ('epoch','selection_id')})
        with self.assertRaises(transport.ProtocolError):
            await self.b.api_post('/api/characters/create', newbody)
        self.assertEqual([b[0] for b in self.writes()], [3,5,2])
        restarted = standalone.StandaloneBridge()
        self.assertGreaterEqual(restarted.epoch, self.identity['epoch'])
        self.assertGreaterEqual(restarted._character_selection_serial, self.identity['selection_id'])
        self.assertTrue(restarted.creation_last_result['listed'])
        self.assertIsNone(restarted.creation_previous)

    async def test_http_cancellation_keeps_command_and_pending_journal_blocks_restart(self):
        request = await self.submit(); request.cancel()
        await asyncio.gather(request, return_exceptions=True)
        self.assertTrue(self.c._selection_creation[0].pending)
        restarted = standalone.StandaloneBridge()
        self.assertEqual(restarted.creation_previous['status'], 'unconfirmed')
        self.assertTrue(restarted._creation_journal.blocked)
        self.assertEqual(self.persisted()['status'], 'pending')
        self.assertEqual([b[0] for b in self.writes()], [3,5])

    async def test_journal_failure_before_write_prevents05(self):
        original = self.b._creation_journal.record
        def fail_pending(state):
            if state['status'] == 'pending': raise OSError('synthetic disk failure')
            original(state)
        with patch.object(self.b._creation_journal, 'record', side_effect=fail_pending):
            request = self.spawn(self.b.api_post('/api/characters/create', self.body))
            await self.until(lambda: self.tasks[0].done())
            await asyncio.gather(request, return_exceptions=True)
        self.assertEqual(self.writes(), [b'\x03'])
        self.assertTrue(self.b.creation_unavailable)
        self.assertEqual(self.persisted()['status'], 'prepared')

    async def test_known_rejection_persisted_no02_and_same_manager_no_retry(self):
        request = await self.submit(); self.feed(b'\x05\x01')
        result = await asyncio.wait_for(request, 1)
        self.assertEqual(result['status'], 'name_taken')
        self.assertEqual(self.persisted()['status'], 'name_taken')
        self.assertFalse(self.b._creation_journal.blocked)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/characters/create', dict(self.body, request_id='retry'))
        await self.b.api_post('/api/characters/select', dict(self.identity, slot=0, name='Synthetic'))
        chosen, receive, notices = await asyncio.wait_for(self.tasks[0], 1)
        self.assertEqual(chosen['name'], 'Synthetic')
        if receive:
            receive.cancel(); await asyncio.gather(receive, return_exceptions=True)
        self.assertEqual([b[0] for b in self.writes()], [3,5])

    async def test_validation_reports_not_submitted_without_journal_or05(self):
        result = await self.b.api_post('/api/characters/create', dict(self.body, attributes=dict(str=100,dex=4,aim=4,luck=4)))
        self.assertEqual(result['status'], 'not_submitted')
        self.assertFalse((self.runtime/'character-creation-journal.json').exists())
        self.assertIsNone(self.c._selection_creation)
        self.assertEqual(self.writes(), [b'\x03'])

    async def test_corrupt_journal_blocks_creation_only(self):
        await self.c.close()
        await asyncio.gather(self.tasks[0], return_exceptions=True)
        (self.runtime/'character-creation-journal.json').write_text('{broken')
        restarted = standalone.StandaloneBridge()
        self.assertTrue(restarted.creation_unavailable)
        self.assertEqual(restarted.state()['phase'], 'offline')
        self.assertFalse(restarted.creation_blocks_selection(None))


if __name__ == '__main__': unittest.main()
