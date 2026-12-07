"""Pure T568 driver boundaries. No browser, server, cache or network activity."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / 'browser/test_quest_action_browser.py'


def load():
    spec = importlib.util.spec_from_file_location('t568_driver', PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


driver = load()
UUID = '12345678-1234-1234-1234-123456789abc'


class Request:
    def __init__(self, path, method='POST', body=None):
        self.url = 'http://127.0.0.1:34567' + path
        self.method = method
        self.post_data_json = body


class Route:
    def __init__(self, request):
        self.request = request
        self.responses = []

    def fulfill(self, **kwargs):
        self.responses.append(kwargs)


class QuestActionBrowserDriverTests(unittest.TestCase):
    def test_import_inert(self):
        with patch('socket.socket', side_effect=AssertionError('no socket')), \
             patch('subprocess.Popen', side_effect=AssertionError('no process')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('no cache read')), \
             patch.dict(sys.modules, {'playwright.sync_api': None}):
            module = load()
        self.assertEqual(module.MAX_SECONDS, 180)
        self.assertEqual(module.MAX_REQUESTS, 1024)

    def test_static_only_same_origin_readonly_and_no_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = Path(tmp).resolve() / 'web'
            web.mkdir()
            index = web / 'index.html'
            index.write_text('synthetic')
            outside = Path(tmp) / 'secret'
            outside.write_text('test sentinel')
            (web / 'escape').symlink_to(outside)
            origin = 'http://127.0.0.1:34567'
            self.assertEqual(driver.static_path(web, origin, 'GET', origin + '/'), index)
            for path in ('/../secret', '/%2e%2e/secret', '/escape', '/api/state', '/api/config',
                         '/api/quests/action', '/index.html?x=1', '/index.html#x', '/missing', '/%5cescape'):
                self.assertIsNone(driver.static_path(web, origin, 'GET', origin + path), path)
            for url in ('http://127.0.0.1:18800/', 'http://example.invalid/',
                        'https://127.0.0.1:34567/', 'http://user@127.0.0.1:34567/'):
                self.assertIsNone(driver.static_path(web, origin, 'GET', url))
            for method in ('POST', 'HEAD', 'PUT', 'DELETE', 'OPTIONS'):
                self.assertIsNone(driver.static_path(web, origin, method, origin + '/'))

    def test_fresh_output_confined_to_dedicated_var(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(driver, 'ROOT', Path(tmp).resolve()):
            self.assertEqual(driver.fresh_output('var/t568-quest-browser-01'), Path(tmp).resolve() / 'var/t568-quest-browser-01')
            for path in ('var/other', 'var/t568-quest-browser-a/nested', '../t568-quest-browser-x', '/tmp/t568-quest-browser-x'):
                with self.assertRaises(ValueError):
                    driver.fresh_output(path)
            existing = Path(tmp) / 'var/t568-quest-browser-existing'
            existing.mkdir(parents=True)
            with self.assertRaises(ValueError):
                driver.fresh_output(str(existing))

    def test_only_exact_armed_intents_no_write_via_generic_choice(self):
        expected = dict(epoch=568, npc_key='5:7', expected_resource=210, revision=2, choice=2)
        body = {**expected, 'request_id': UUID}
        self.assertEqual(driver.validate_post('/api/npc/select', body, expected), UUID)
        for patch_body in ({**body, 'extra': 1}, {**body, 'request_id': 'not-uuid'},
                           {**body, 'epoch': True}, {**body, 'choice': 3}):
            with self.assertRaises(ValueError):
                driver.validate_post('/api/npc/select', patch_body, expected)
        for choice in (0, 1, 6, 12, 99):
            intent = {**expected, 'choice': choice}
            with self.assertRaises(ValueError):
                driver.validate_post('/api/npc/select', {**intent, 'request_id': UUID}, intent)
        for path in ('/api/login', '/api/logout', '/api/move', '/api/resync', '/api/config'):
            with self.assertRaises(ValueError):
                driver.validate_post(path, body, expected)
        action = dict(epoch=568, npc_key='5:7', expected_resource=210, revision=6, action='accept',
                      expected={'quests': {}, 'gold': 4100, 'inventory': {'pocket': {}, 'equipment': {}}})
        self.assertEqual(driver.validate_post('/api/quests/action', {**action, 'request_id': UUID}, action), UUID)

    def test_route_holds_one_then_fulfills_without_forwarding(self):
        report = {'api_requests': []}
        api = driver.SyntheticAPI(report)
        expected = dict(epoch=568, npc_key='5:7', expected_resource=210)
        route = Route(Request('/api/npc/open', body={**expected, 'request_id': UUID}))
        with self.assertRaises(ValueError):
            api.handle(route)
        api.arm('/api/npc/open', expected, hold=True)
        api.handle(route)
        self.assertEqual(len(api.pending), 1)
        self.assertFalse(route.responses)
        self.assertFalse(report['api_requests'][0]['settled'])
        api.settle({'status': 'received'})
        self.assertEqual(route.responses, [{'status': 200, 'json': {'status': 'received'}}])
        self.assertTrue(report['api_requests'][0]['settled'])
        self.assertTrue(report['api_requests'][0]['synthetic'])
        self.assertFalse(report['api_requests'][0]['actual_network'])
        api.arm('/api/npc/open', expected)
        with self.assertRaises(ValueError):
            api.handle(route)

    def test_state_route_requires_explicit_arm_and_correct_method(self):
        api = driver.SyntheticAPI({'api_requests': []})
        api.arm('/api/state', response={'synthetic': True, 'epoch': 568})
        with self.assertRaises(ValueError):
            api.handle(Route(Request('/api/state')))
        with self.assertRaises(ValueError):
            api.handle(Route(Request('/api/config', 'GET')))
        route = Route(Request('/api/state', 'GET'))
        api.handle(route)
        self.assertEqual(route.responses[0]['json'], {'synthetic': True, 'epoch': 568})
        with self.assertRaises(ValueError):
            api.handle(route)
        self.assertEqual(len(api.report['api_requests']), 1)


if __name__ == '__main__':
    unittest.main()
