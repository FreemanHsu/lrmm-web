"""Shared live harness boundaries; all routes and pages are local fakes."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'browser'))
from live_owned_session import OwnedSession

class Page:
    def route(self, *_): pass
    def on(self, *_): pass
class Request:
    method = 'POST'
    url = 'http://127.0.0.1:18800/api/shop/buy'
    def __init__(self, body): self.post_data_json = body
class Route:
    def __init__(self, body): self.request = Request(body); self.sent = self.aborted = False
    def continue_(self): self.sent = True
    def abort(self): self.aborted = True

class OwnedSessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.x = OwnedSession(Page(), Path(self.tmp.name), {})
        self.body = {'epoch': 1, 'quantity': 2, 'request_id': 'a184fbca-6548-4c3f-81f5-77795df1b427'}
    def arm(self): self.x.armed = ('/api/shop/buy', {'epoch': 1, 'quantity': 2}, True)
    def test_exact_intent_reserved_before_dispatch_and_no_replay(self):
        self.arm(); r = Route(self.body); self.x.guard(r)
        self.assertTrue(r.sent); self.assertIsNone(self.x.armed)
        r = Route(self.body); self.x.guard(r); self.assertTrue(r.aborted)
        self.arm(); r = Route(self.body); self.x.guard(r); self.assertTrue(r.aborted)
        self.assertEqual(len(self.x.report['requests']), 1)
    def test_bad_quantity_extra_field_id_and_external_origin_blocked(self):
        for body in (dict(self.body, quantity=3), dict(self.body, arbitrary=1), dict(self.body, request_id='wrong')):
            self.arm(); r = Route(body); self.x.guard(r); self.assertTrue(r.aborted)
        self.arm(); r = Route(self.body); r.request.url = 'https://example.invalid/api/shop/buy'
        self.x.guard(r); self.assertTrue(r.aborted); self.assertFalse(self.x.report['requests'])
    def test_source_drift_blocks_business_but_owned_logout_still_available(self):
        with patch('live_owned_session.source_hashes', return_value={'changed': '1'}):
            self.arm(); r = Route(self.body); self.x.guard(r); self.assertTrue(r.aborted)
            self.x.armed = ('/api/logout', {}, False); r = Route({}); r.request.url = 'http://127.0.0.1:18800/api/logout'
            self.x.guard(r); self.assertTrue(r.sent)

if __name__ == '__main__': unittest.main()
