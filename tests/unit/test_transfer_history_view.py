"""Pure T128 guard tests: fake streams only, no sockets, browser, Probe or game."""
import asyncio
import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

FILE = Path(__file__).resolve().parents[1] / 'browser' / 'transfer_history_view.py'
SPEC = importlib.util.spec_from_file_location('transfer_history_view_under_test', FILE)
view = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(view)


class Writer:
    def __init__(self):
        self.data = bytearray()
        self.closed = False

    def write(self, data):
        self.data.extend(data)

    async def drain(self):
        pass

    def close(self):
        self.closed = True

    async def wait_closed(self):
        pass


def recovered_probe():
    item = view._item(18, 986)
    operation = dict(kind='transfer', request_id='t118-split-once', source_slot=18,
                     target_slot=79, count=1, mode='split', status='unconfirmed',
                     item=item, target_item=None)
    history = dict(original_epoch=4, prior_session=True, operation=operation)
    world = dict(inventory_previous=history, inventory_operation=None,
                 inventory={'pocket': {'18': view._item(18, 985), '79': view._item(79, 1)}},
                 pets_snapshot_complete=True, skills_snapshot_complete=True)
    state = dict(mode='standalone', phase='online', ready=True, connected=True,
                 epoch=5, world=world)
    return SimpleNamespace(state=lambda: state, world=world, listeners=set(),
        intent=dict(epoch=4, request_id='t118-split-once', source_slot=18, target_slot=79,
                    count=1, expected_source=item, expected_target=None),
        prior_intent_evidence=dict(**copy.deepcopy(history), source_observed=True, target_observed=False),
        bound_operation=SimpleNamespace(_state='unconfirmed', _observed={18}),
        inventory_intent=None, inventory_requests={}, transfer_sends=1, send_epochs=[4])


class HistoryTests(unittest.TestCase):
    def test_static_path_restrictions(self):
        self.assertEqual(view._static_file('/'), view.WEB / 'index.html')
        self.assertEqual(view._static_file('/live-connection.js'), view.WEB / 'live-connection.js')
        for target in ('/api/config', '/api/state', '/config.local.json', '/../config.local.json',
                       '/%2e%2e/config.local.json', '/.hidden.js', '/live-connection.js?',
                       '/live-connection.js#', '//example.com/live-connection.js',
                       'https://example.com/live-connection.js', '/%00.js', '/%5csecret.js'):
            with self.subTest(target=target):
                self.assertIsNone(view._static_file(target))

    def test_recovered_history_and_projection(self):
        probe = recovered_probe()
        epoch, history = view._probe_checkpoint(probe)
        self.assertEqual(epoch, 5)
        self.assertEqual(view._history(history), history)
        history['operation']['unexpected_secret'] = 'must not project'
        self.assertNotIn('unexpected_secret', view._history(history)['operation'])
        self.assertNotIn('unexpected_secret', probe.world['inventory_previous']['operation'])

    def test_invalid_live_evidence_fails_closed(self):
        mutators = (
            lambda p: p.world['inventory_previous'].update(original_epoch=5),
            lambda p: p.world['inventory_previous'].update(original_epoch=True),
            lambda p: p.world['inventory_previous']['operation'].update(status='confirmed'),
            lambda p: p.prior_intent_evidence.update(target_observed=True),
            lambda p: p.world.update(inventory_operation={'status': 'pending'}),
            lambda p: p.world.update(pets_snapshot_complete=False),
            lambda p: p.world['inventory']['pocket']['18'].update(count=986),
            lambda p: setattr(p, 'transfer_sends', 2),
            lambda p: p.bound_operation._observed.add(79),
        )
        for mutate in mutators:
            with self.subTest(mutate=mutate):
                probe = recovered_probe()
                mutate(probe)
                with self.assertRaises(AssertionError):
                    view._probe_checkpoint(probe)


class SurfaceTests(unittest.IsolatedAsyncioTestCase):
    async def request(self, method, target, headers=''):
        surface = view._ReadOnlyHTTP(SimpleNamespace(listeners=set(), state=lambda: {'ready': True}))
        surface.port = 12345  # No socket is created; this is only a fake Host value.
        reader, writer = asyncio.StreamReader(), Writer()
        reader.feed_data((f'{method} {target} HTTP/1.1\r\n'
                          f'Host: 127.0.0.1:12345\r\n{headers}\r\n').encode())
        reader.feed_eof()
        await surface.handle(reader, writer)
        self.assertTrue(writer.closed)
        self.assertFalse(surface.tasks)
        self.assertFalse(surface.writers)
        return surface, bytes(writer.data)

    async def test_every_post_rejected_before_body_or_auth(self):
        for path in ('/api/login', '/api/logout', '/api/inventory/transfer', '/'):
            surface, data = await self.request('POST', path,
                'X-Bridge-Token: test-only\r\nContent-Length: 4096\r\n')
            self.assertIn(b'403 Forbidden', data)
            self.assertEqual(surface.audit['posts'], 1)
            self.assertEqual(surface.audit['state_gets'], 0)

    async def test_only_explicit_get_surface(self):
        for method, target, headers in (
            ('GET', '/api/config', ''), ('GET', '/api/login', ''),
            ('GET', '/api/state?', ''), ('GET', '/api/state#', ''),
            ('GET', '/api/state', 'Host: example.com\r\n'),
            ('GET', '/api/state', 'Origin: https://example.com\r\n'),
            ('GET', '/api/state', 'Upgrade: websocket\r\n'),
            ('HEAD', '/api/state', ''), ('PUT', '/api/state', ''),
            ('GET', 'http://example.com/api/state', ''),
        ):
            surface, data = await self.request(method, target, headers)
            self.assertNotIn(b'200 OK', data)
            self.assertEqual(surface.audit['state_gets'], 0)

    async def test_real_state_method_is_delegated_without_config(self):
        surface, data = await self.request('GET', '/api/state')
        self.assertIn(b'200 OK', data)
        self.assertTrue(data.endswith(b'{"ready": true}'))
        self.assertEqual(surface.audit['state_gets'], 1)
        self.assertNotIn(b'token', data)

    async def test_cancelled_sse_cleans_up_subscription(self):
        probe = SimpleNamespace(listeners=set())
        surface = view._ReadOnlyHTTP(probe)
        task = asyncio.create_task(surface.events(asyncio.StreamReader(), Writer()))
        await asyncio.sleep(0)
        self.assertEqual(len(probe.listeners), 1)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        self.assertFalse(probe.listeners)
        self.assertFalse(surface.queues)

    async def test_close_cancels_owned_handlers_and_queues(self):
        probe = SimpleNamespace(listeners=set())
        surface = view._ReadOnlyHTTP(probe)
        surface.port = 12345
        reader, writer = asyncio.StreamReader(), Writer()
        reader.feed_data(b'GET /api/events HTTP/1.1\r\nHost: 127.0.0.1:12345\r\n\r\n')
        task = asyncio.create_task(surface.handle(reader, writer))
        for _ in range(10):
            await asyncio.sleep(0)
            if surface.queues:
                break
        self.assertTrue(surface.queues)
        await surface.close()
        self.assertTrue(task.done())
        self.assertTrue(writer.closed)
        self.assertFalse(surface.tasks)
        self.assertFalse(surface.writers)
        self.assertFalse(surface.queues)
        self.assertFalse(probe.listeners)


if __name__ == '__main__':
    unittest.main()
