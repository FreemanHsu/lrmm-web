"""Shared live harness boundaries; all routes and pages are local fakes."""
import sys
import base64
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'browser'))
from live_owned_session import OwnedSession, navigation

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

class NavigationTests(unittest.TestCase):
    def state(self, blocked=False):
        flags = bytearray(256*256)
        if blocked: flags[133*256+100] = 7
        return dict(epoch=1, pending=None, bridge_ms=1000,
                    world=dict(map='057', map_collision=dict(status='active', epoch=1, map='057', width=256, height=256, flags_b64=base64.b64encode(flags).decode())),
                    latest=[dict(cell=[133,100], target=[133,100], budget=4, received_ms=500, deadline=1, position_valid=True)])
    def test_current_position_outside_historical_rectangle_is_bounded(self):
        result = navigation(self.state(), {'cell':[100,104]})
        self.assertEqual(result['planning_cell'], [133,100])
        self.assertLessEqual(len(result['path']),17)
        self.assertLess(result['target'][0],133)
        self.assertEqual(navigation(self.state(), {'cell':[100,104]}, pacing=True)['remaining_ms'],0)
    def test_blocked_start_does_not_invent_a_route(self):
        with self.assertRaises(subprocess.CalledProcessError): navigation(self.state(True), {'cell':[100,104]})

if __name__ == '__main__': unittest.main()
