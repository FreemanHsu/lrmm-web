"""Pure T576 driver checks: no browser, service, network or shared cache."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / 'browser/test_ordinary_pickup_browser.py'


def load():
    spec = importlib.util.spec_from_file_location('t576_driver', PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


driver = load()
UUID = '12345678-1234-1234-1234-123456789abc'
EXPECTED = dict(epoch=576, expected=dict(id=4, kind=0, item=354, count=1, cell=[10, 10], generation=3))


class Route:
    def __init__(self, path='/api/pickup', method='POST', body=None):
        self.request = type('Request', (), dict(url='http://127.0.0.1:34567' + path, method=method, post_data_json=body))()
        self.responses = []

    def fulfill(self, **kwargs):
        self.responses.append(kwargs)


class OrdinaryPickupDriverTests(unittest.TestCase):
    def test_import_and_source_preflight_do_not_open_network_or_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = Path(tmp).resolve()
            (web / 'index.html').write_bytes(b'reviewed synthetic fixture')
            report = {'source_sha256': {}}
            with patch('socket.socket', side_effect=AssertionError('no network')), \
                 patch('subprocess.Popen', side_effect=AssertionError('no spawned process')), \
                 patch.dict(sys.modules, {'playwright.sync_api': None}):
                module = load()
                with patch.object(module.subprocess, 'check_output', side_effect=['a' * 40, 'web/index.html\n', b'reviewed synthetic fixture']):
                    module.preflight(web, 'reviewed', report)
                (web / 'index.html').write_bytes(b'changed')
                with patch.object(module.subprocess, 'check_output', side_effect=['a' * 40, 'web/index.html\n', b'reviewed synthetic fixture']):
                    with self.assertRaisesRegex(AssertionError, 'production source differs'):
                        module.preflight(web, 'reviewed', {'source_sha256': {}})
            self.assertEqual(report['production_baseline'], 'a' * 40)
            self.assertEqual(len(report['tracked_web_sha256']), 1)

    def test_routes_never_leak_api_and_have_finite_budgets(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = Path(tmp).resolve()
            (web / 'index.html').write_text('fixture')
            # A symlink to an existing outside directory must not escape root.
            (web / 'escape').symlink_to(web.parent, target_is_directory=True)
            origin = 'http://127.0.0.1:34567'
            self.assertEqual(driver.route_target(web, origin, 'GET', origin + '/', 0, 0), web / 'index.html')
            for path in ('/api/state', '/api/config', '/api/login', '/api/pickup', '/apiUnexpected'):
                self.assertIsNone(driver.route_target(web, origin, 'POST', origin + path, 0, 0))
                self.assertIsNone(driver.static_path(web, origin, 'GET', origin + path))
            for url in (origin + '/%2e%2e/secret', origin + '/%5csecret', origin + '/escape', origin + '/?x=1',
                        'http://127.0.0.1:18800/', 'https://127.0.0.1:34567/', 'http://example.invalid/'):
                with self.assertRaises(ValueError):
                    driver.route_target(web, origin, 'GET', url, 0, 0)
            for elapsed, count in ((driver.MAX_SECONDS, 0), (0, driver.MAX_REQUESTS)):
                with self.assertRaisesRegex(ValueError, 'finite run limit'):
                    driver.route_target(web, origin, 'GET', origin + '/', elapsed, count)
        api = driver.SyntheticAPI({'api_requests': []})
        for path in ('/api/config', '/api/login', '/api/resync', '/api/core/pickup'):
            with self.assertRaises(ValueError):
                api.arm(path)
        for _ in range(driver.MAX_API_REQUESTS):
            api.arm('/api/state', response={'synthetic': True})
            api.handle(Route('/api/state', 'GET'))
        api.arm('/api/state')
        with self.assertRaisesRegex(ValueError, 'budget'):
            api.handle(Route('/api/state', 'GET'))

    def test_exact_full_expected_and_no_duplicate_or_unarmed_post(self):
        body = {**EXPECTED, 'request_id': UUID}
        self.assertEqual(driver.validate_post('/api/pickup', body, EXPECTED), UUID)
        for bad in ({**body, 'drop_id': 4}, {**body, 'request_id': 'old'}, {**body, 'epoch': True},
                    {**body, 'expected': {**body['expected'], 'generation': 4}}):
            with self.assertRaises(ValueError):
                driver.validate_post('/api/pickup', bad, EXPECTED)
        api = driver.SyntheticAPI({'api_requests': []})
        route = Route(body=body)
        with self.assertRaises(ValueError):
            api.handle(route)
        api.arm('/api/pickup', EXPECTED, hold=True)
        api.handle(route)
        self.assertFalse(route.responses)
        api.settle({'kind': 'pickup_item', 'status': 'rejected'})
        self.assertTrue(api.report['api_requests'][0]['settled'])
        self.assertFalse(api.report['api_requests'][0]['actual_network'])
        api.arm('/api/pickup', EXPECTED)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            api.handle(route)
        with self.assertRaises(ValueError):
            api.handle(Route('/api/pickup?extra=1', body=body))

    def test_fresh_output_and_unique_screenshots(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(driver, 'ROOT', Path(tmp).resolve()):
            out = driver.fresh_output('var/t576-ordinary-pickup-browser-01')
            out.mkdir(parents=True)
            with self.assertRaises(ValueError):
                driver.fresh_output(str(out))
            for bad in ('var/other', '../t576-ordinary-pickup-browser-x', 'var/t576-ordinary-pickup-browser-x/nested'):
                with self.assertRaises(ValueError):
                    driver.fresh_output(bad)
            report = {'screenshots': []}
            target = driver.screenshot_path(out, report, '01-first.png')
            target.write_bytes(b'first evidence')
            with self.assertRaises(ValueError):
                driver.screenshot_path(out, report, '01-first.png')
            report['screenshots'].append('02-next.png')
            for name in ('02-next.png', '../escape.png'):
                with self.assertRaises(ValueError):
                    driver.screenshot_path(out, report, name)
            self.assertEqual(target.read_bytes(), b'first evidence')

    def test_history_envelope_matches_production_outer_shape(self):
        operation = dict(kind='pickup_item', request_id=UUID, status='unconfirmed', drop=EXPECTED['expected'])
        envelope = driver.history_envelope(operation, 581)
        self.assertEqual(set(envelope), {'original_epoch', 'prior_session', 'operation'})
        self.assertEqual(envelope['original_epoch'], 581)
        self.assertIs(envelope['prior_session'], True)
        self.assertEqual(envelope['operation'], operation)
        self.assertNotIn('prior_session', envelope['operation'])


if __name__ == '__main__':
    unittest.main()
