"""Offline T557 boundary checks; no Chrome, gateway, credentials, or network."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t557', ROOT/'tests/browser/test_service_npc_live.py')
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)


def state():
    r = d.read(ROOT/d.REPORT)
    s = deepcopy(next(x['state'] for x in r['steps'] if x['step'] == 'before_normal_close'))
    s['epoch'] = 157; s['retry'] = 0
    s['packet_counts'] = {'zone:send:100': 1, 'zone:send:105': 1, 'zone:receive:102': 1,
                          'zone:receive:103': 6, 'zone:receive:104': 1}
    return s


def run(out):
    a = argparse.Namespace(before_epoch=156, source_commit='a'*40, loaded_gateway_commit='a'*40,
        gateway_pid=123, root_lease_sha256='b'*64, offline_state_sha256=d.PINS[d.OFFLINE])
    return d.Run(a, {}, d.historical(), Path(out))


class DriverTests(unittest.TestCase):
    def test_actual_archive_is_not_fresh_gateway_and_new66_binds_cell(self):
        archived = d.read(ROOT/d.OFFLINE); d.offline(archived, 156, close=155, retry=1)
        with self.assertRaises(AssertionError): d.offline(archived, 156)
        fresh = deepcopy(archived); fresh['retry'] = 0; fresh['transport']['last_close'] = None
        d.offline(fresh, 156)
        s = state(); s['world']['player'].update(entity_id=44, cell=[88, 92])
        s['latest'][0].update(cell=[88, 92], target=[88, 92])
        baseline = d.assets(d.historical(), s, 157, initial=True); d.assets(baseline, s, 157)
        s['world']['player']['cell'] = [89, 92]
        with self.assertRaises(AssertionError): d.assets(baseline, s, 157)

    def test_full_assets_and_fresh_packet_barrier(self):
        s = state(); baseline = d.assets(d.historical(), s, 157, initial=True); d.audit(s, complete=True)
        changes = [lambda v: v['world']['inventory']['pocket']['12'].update(count=2),
            lambda v: v['world']['pets']['1:5'].update(record_hex='00'*120),
            lambda v: v['world']['player'].update(gold=4101),
            lambda v: v['world']['player'].update(free_points=23),
            lambda v: v['world']['inventory']['equipment'].update({'0': {}})]
        for mutate in changes:
            bad = deepcopy(s); mutate(bad)
            with self.assertRaises(AssertionError): d.assets(baseline, bad, 157)
        for key in ('zone:send:114', 'zone:send:155', 'zone:send:157', 'zone:send:247'):
            bad = deepcopy(s); bad['packet_counts'][key] = 1
            with self.assertRaises(AssertionError): d.audit(bad, complete=True)
        bad = deepcopy(s); bad['packet_counts']['zone:receive:102'] = 2
        with self.assertRaises(AssertionError): d.audit(bad, complete=True)

    def test_budget_retries_and_forbidden_actions_leave_cleanup_available(self):
        for bad_path in (d.LOGIN, '/api/move', '/api/npc/open', '/api/fault', '/api/shop/buy'):
            b = d.Budget(); b.claim(d.LOGIN, {'select_character': True}, {'select_character': True})
            with self.assertRaises(AssertionError): b.claim(bad_path, {}, {})
            b.claim(d.LOGOUT, {}, {})
            with self.assertRaises(AssertionError): b.claim(d.LOGOUT, {}, {})
        b = d.Budget()
        with self.assertRaises(AssertionError): b.claim(d.LOGOUT, {}, {})
        b = d.Budget(); b.claim(d.LOGIN, {}, {})
        with self.assertRaises(AssertionError): b.claim(d.SELECT, {'slot': 0}, {'slot': 2})
        b.claim(d.LOGOUT, {}, {})

    def test_guard_aborts_accidental_click_without_sending_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(tmp); r.budget.claim(d.LOGIN, {}, {}); r.owned = True
            for method, path in [('POST', '/api/move'), ('POST', '/api/npc/open'), ('GET', '/api/debug')]:
                route = Mock(); route.request = Mock(url=d.ORIGIN+path, method=method)
                r.guard(route); route.abort.assert_called_once(); route.continue_.assert_not_called()
            # Page errors, failed save and changed frozen source must not block logout.
            r.armed = d.LOGOUT; r.save = Mock(side_effect=OSError('disk')); r.frozen = Mock(side_effect=AssertionError('source'))
            route = Mock(); route.request = Mock(url=d.ORIGIN+d.LOGOUT, method='POST', post_data_json={})
            r.guard(route); route.continue_.assert_called_once(); route.abort.assert_not_called(); r.frozen.assert_not_called()
            self.assertEqual(r.budget.counts[d.LOGOUT], 1)

    def test_scaled_bounded_drag_and_center_no_click(self):
        v = dict(rect=dict(x=100, y=100, width=640, height=410), canvas=dict(width=1280, height=820), screen=dict(x=2000, y=-500))
        p = d.drag_plan(v)
        self.assertGreater(sum(x*x for x in p['canvas_delta']), 36)
        self.assertAlmostEqual((p['end'][0]-p['start'][0])*2, p['canvas_delta'][0])
        self.assertLessEqual(abs(p['canvas_delta'][0]), 1280*.35)
        v['screen'] = dict(x=640, y=410); self.assertIsNone(d.drag_plan(v))
        v['rect']['width'] = 0
        with self.assertRaises(AssertionError): d.drag_plan(v)
        v['rect']['width'] = float('nan')
        with self.assertRaises(AssertionError): d.drag_plan(v)

    def test_failed_drag_never_releases_pointer_as_click(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(tmp); r.page = Mock(); r.inspect = lambda s: s; r.state = lambda: state()
            v = dict(rect=dict(x=0, y=0, width=1280, height=820), canvas=dict(width=1280, height=820),
                screen=dict(x=0, y=0), camera=dict(x=0, y=0))
            r.view = lambda resource: v; r.page.evaluate.return_value = v
            with self.assertRaises(AssertionError): r.frame(84, 'test')
            r.page.mouse.down.assert_called_once(); r.page.mouse.up.assert_not_called()
            self.assertIsNone(r.armed)

    def test_cleanup_after_failed_login_read_and_save_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(tmp); r.owned = True; r.budget.claim(d.LOGIN, {}, {}); r.budget.poisoned = True
            r.state = Mock(side_effect=RuntimeError('read failure')); r.save = Mock(side_effect=OSError('disk')); r.page = Mock()
            final = d.read(ROOT/d.OFFLINE); final['epoch'] = 158; final['retry'] = 0
            r.wait = Mock(return_value=final)
            r.cleanup(); r.page.evaluate.assert_called_once_with('() => worldPreview.live.disconnect()')
            self.assertTrue(r.report['ended_offline']); self.assertFalse(r.owned)
            r.owned = True; r.budget.counts[d.LOGOUT] = 1; r.page.reset_mock(); r.cleanup()
            r.page.evaluate.assert_not_called()  # Reserved logout never resent.

    def test_preflight_is_offline_and_uses_current_head_not_pinned_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            lease_path = Path(tmp)/'lease.json'; current = d.head()
            lease = dict(owner='root', status='active', character='1707120702', slot=2,
                source_commit=current, loaded_gateway_commit=current, gateway_pid=123, before_offline_epoch=156,
                offline_state_sha256=d.PINS[d.OFFLINE], account_ref='configured test account (not emitted)',
                purpose='T557 offline unit fixture', expected_end='bounded fixture only')
            lease_path.write_text(json.dumps(lease))
            a = argparse.Namespace(source_commit=current, loaded_gateway_commit=current, source_digest=d.digest(d.hashes()),
                before_epoch=156, gateway_pid=123, exclusive_root_lease=True, offline_state=str(ROOT/d.OFFLINE),
                offline_state_sha256=d.PINS[d.OFFLINE], root_lease=str(lease_path), root_lease_sha256=d.sha(lease_path))
            with patch('socket.socket', side_effect=AssertionError('No network')):
                _, reference = d.preflight(a)
            self.assertEqual(reference['player']['gold'], 4100)
            a.loaded_gateway_commit = '0'*40
            with self.assertRaises(AssertionError): d.preflight(a)


if __name__ == '__main__': unittest.main()
