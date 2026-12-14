"""Local-only session reducer and single-use departure checks."""
import _paths
import json
from pathlib import Path
from types import SimpleNamespace
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import bridge
import standalone
import review_multiplayer_session as review

with patch.object(sys, 'path', [str(_paths.ROOT/'tests/browser'), *sys.path]):
    from interrupt_exit import InterruptedExit
    from interrupt_synthesis_reply import InterruptedSynthesisReply
    from delay_store_listing import DelayedStoreListing
    from multiplayer_session import Seat


class Review(unittest.IsolatedAsyncioTestCase):
    async def test_synthesis_interruption_only_ends_local_stream_after_durable_dispatch(self):
        import asyncio
        from unittest.mock import AsyncMock, Mock
        host = object.__new__(InterruptedSynthesisReply)
        host.emit = Mock()
        queue = asyncio.Queue(maxsize=1)
        queue.put_nowait('event')
        host.listeners = {queue}
        pending = dict(status='pending', request_id='fixture')
        operation = dict(write_started=False, receipt=dict(result=pending))
        host.pet_synthesis_execution_pending = operation
        host.synthesis_journal = SimpleNamespace(active=operation)
        path = '/api/pets/synthesis/execute'
        with patch.object(standalone.StandaloneBridge, 'api_post', new_callable=AsyncMock,
                          return_value=pending) as submit:
            self.assertEqual(await host.api_post(path, {}), pending)
            operation['write_started'] = True
            self.assertEqual(await host.api_post('/api/pets/synthesis/query', {}), pending)
            host.synthesis_journal.active = None
            self.assertEqual(await host.api_post(path, {}), pending)
            self.assertTrue(queue.full())
            host.synthesis_journal.active = operation
            with self.assertRaises(ConnectionAbortedError):
                await host.api_post(path, {})
            self.assertIsNone(queue.get_nowait())
            self.assertEqual(host.listeners, set())
            self.assertEqual(await host.api_post(path, {}), pending)
            self.assertEqual(submit.await_count, 5)
            host.emit.assert_called_once_with('fault', action='test_drop_synthesis_browser', streams=1)

    async def test_only_first_expected_empty_listing_delayed_and_never_replayed(self):
        from unittest.mock import AsyncMock, Mock, call
        host = object.__new__(DelayedStoreListing)
        host.ready, host.phase, host.world = True, 'online', {'map': '057'}
        vault = SimpleNamespace(waiter=None)
        host.guild_members = SimpleNamespace(vault=vault)
        host.emit = Mock()
        empty = b'\xc8\x16\0\0\0'
        packets = [empty, b'\xc8\x16\6\2West\0', empty, empty]
        with patch('delay_store_listing.asyncio.sleep', new_callable=AsyncMock) as sleep, \
                patch.object(standalone.StandaloneBridge, 'on_packet', new_callable=AsyncMock) as forward:
            for i, body in enumerate(packets):
                await host.on_packet(body, i)
                self.assertEqual(sleep.await_count, int(i >= 2))
                vault.waiter = object()
            sleep.assert_awaited_once_with(1.5)
            self.assertEqual(forward.await_args_list, [call(body, i) for i, body in enumerate(packets)])
            host.emit.assert_called_once_with('fault', action='test_delay_empty_store_listing', delay_ms=1500)

    def test_founders_and_observer_still_require_explicit_names(self):
        for raw in ('', 'A,,B', 'A,B,', 'A,B,b', 'A,B, C', 'A,*', 'A,B,C,D,E,F',
                    'A,'+'B'*13, 'A,B\n', 'A,Ａ'):
            self.assertEqual(standalone.allowed_social_names(raw), frozenset())
        for raw in ('A1,B2', 'A,B,C,D', 'A,B,C,D,E'):
            self.assertEqual(standalone.allowed_social_names(raw), frozenset(raw.split(',')))

    def test_warehouse_detail_timing_does_not_capture_query_or_unrelated_urls(self):
        origin = 'http://127.0.0.1:5555/'
        for path in ('api/storage/pet_detail', 'api/storage/pet', 'api/storage/detail',
                     'api/pets/revive/one', 'api/characters/select', 'api/login'):
            self.assertEqual(Seat.measured_path(origin, 'POST', origin+path+'?name=Private'), path)
            self.assertIsNone(Seat.measured_path(origin, 'GET', origin+path))
        for url in ('https://example.invalid/api/storage/pet_detail', origin+'api/storage/pet_detail_more',
                    origin+'api/other_private', origin+'api/storage/../pet', origin+'api/storage/pet#secret'):
            self.assertIsNone(Seat.measured_path(origin, 'POST', url))

    def test_friend_count_waits_for_authoritative_list(self):
        for contacts in (None, {}, dict(known=True), dict(known=1, friends=[]),
                         dict(known=False, friends=[{'name':'Private'}])):
            summary = Seat.social_summary(dict(chat=dict(contacts=contacts)))
            self.assertIs(summary['friends_known'], False)
            self.assertIsNone(summary['friends'])
            self.assertNotIn('Private', str(summary))
        for rows in ([], [{'name':'Private'}]):
            summary = Seat.social_summary(dict(chat=dict(contacts=dict(known=True, friends=rows))))
            self.assertIs(summary['friends_known'], True)
            self.assertEqual(summary['friends'], len(rows))
            self.assertNotIn('Private', str(summary))

    def test_friend_view_binding_excludes_partial_empty_and_other_entry(self):
        from review_friend_reads import Mismatch, views
        waiting = dict(event='chat_state', epoch=99, mono=1.0, friends_view='waiting',
                       friends_known=False, friends=None)
        rows = [waiting, dict(waiting, event='snapshot', mono=1.05),
                dict(waiting, mono=1.35, friends_view='complete', friends_known=True, friends=1)]
        self.assertEqual(views(rows), 350)
        for index, delta in [(0,dict(friends=0)), (1,dict(friends_view='unavailable')),
                             (2,dict(friends_known=False)), (2,dict(epoch=100)), (2,dict(friends=True)),
                             (2,dict(friends=0)), (2,dict(mono=1.04))]:
            changed = rows.copy()
            changed[index] = dict(rows[index], **delta)
            with self.assertRaises(Mismatch):
                views(changed)

    def test_friend_projection_distinguishes_no_view_waiting_and_empty(self):
        for source, chat in (
            ('absent', None), ('unavailable', dict(active=True, contacts=None)),
            ('invalid', dict(contacts=dict(known=1, friends=[]))),
            ('waiting', dict(contacts=dict(known=False, friends=[{'name':'Private'}]))),
            ('complete', dict(contacts=dict(known=True, friends=[]))),
        ):
            with self.subTest(source=source):
                result = Seat.social_summary(dict(chat=chat))
                self.assertEqual(result['friends_view'], source)
                self.assertNotIn('Private', repr(result))
                self.assertEqual(result['friends'], 0 if source=='complete' else None)

    async def test_only_once_after_real_transition_processing(self):
        # macOS TMPDIR may start at /var, a link. Supply its canonical test root.
        runtime = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for module in (bridge, standalone):
            self.enterContext(patch.object(module, 'RUNTIME', runtime))
        self.enterContext(patch.object(standalone, 'WEB', runtime))
        gateway = InterruptedExit()
        gateway.client = SimpleNamespace(characters=[],zone=object(),character={'pets': []})
        entry = b'\x66' + struct.pack('<IH',100,2) + bytes(113)
        for i in range(2):
            await gateway.on_packet(entry,1)
            gateway.world['map']='057'
            gateway.phase='online'
            gateway.ready=gateway.loaded=True
            if i==0:
                with self.assertRaises(ConnectionAbortedError):
                    await gateway.on_packet(b'\xb0',2)
            else:
                await gateway.on_packet(b'\xb0',3)
            self.assertEqual(gateway.phase,'transitioning')
            self.assertIsNone(gateway.world)
        events=[r['type']for r in gateway.events]
        self.assertEqual(events.count('fault'),1)
        self.assertLess(events.index('map_leave'),events.index('fault'))

    def test_measured_time_ignores_long_gaps_and_unready_frames(self):
        rows=[dict(kind='sample',stamp=t*1000,input='pointerdown')for t in (0,15,50,60)]
        rows.extend(dict(kind='sample',stamp=t*1000,frames=100,ready=t!=50,visible=True,
                        map='003',epoch=2,entry=3)for t in range(0,61,10))
        window=review.window(rows)
        self.assertEqual(window['net_s'],15)
        self.assertEqual(window['gaps_s'],[35])

    def test_same_generation_updates_not_double_spawns(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        row=dict(epoch=5,type='entity',entity=dict(key='3:12',entry_generation=4))
        gone=dict(epoch=5,type='entity_removed',key='3:12',entry_generation=4)
        log=root/'events'
        log.write_text(''.join(json.dumps(e)+'\n' for e in (row,row,gone,gone)))
        self.assertEqual(review.boundaries(log,5,5,2048),dict(hero_enter=1,hero_update=1,hero_exit=2,wrong_exit=1))
