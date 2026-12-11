"""Actual T1768 metadata replay and explicitly synthetic rejection cases."""
from copy import deepcopy
import gzip
import importlib.util
import json
from pathlib import Path
import unittest
from owned_auth_cancel import cancel_boundary

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'docs/evidence/t1768-owned-auth-cancel'


def read(relative):
    path = EVIDENCE / relative
    if not path.exists():
        path = path.with_name(path.name + '.gz')
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == '.gz' else data)


class OwnedAuthCancelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        report = read('report.json')
        cancel = read('t1768/owned-auth-cancel02.json')
        # Initial snapshot is frozen in the original report, not today's runtime.
        cls.report = report
        cls.cancel = cancel
        cls.initial = next(s['state'] for s in report['steps'] if s['state']['phase'] == 'offline')
        cls.args = (cls.initial, cancel['before'], report['requests'], cancel['auth_events'])

    def test_actual_five_attempts_allow_only_current_cancel(self):
        frozen = deepcopy(self.args)
        proof = cancel_boundary(*self.args)
        self.assertEqual(proof['context']['epoch'], 980)
        self.assertEqual(proof['manager_rejections'], 2)
        self.assertEqual(proof['authentication_timeouts'], 2)
        self.assertTrue(proof['cleanup_only'])
        self.assertFalse(proof['character_selection_authorized'])
        self.assertFalse(proof['earlier_close_observations_complete'])
        self.assertEqual(self.args, frozen)

    def test_original_selection_still_rejects(self):
        path = ROOT / 'docs/evidence/t1033-subset-actual03/execution-script.py'
        spec = importlib.util.spec_from_file_location('original_selection', path)
        original = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(original)
        with self.assertRaisesRegex(AssertionError, 'exceeds bound'):
            original.auth_boundary(*self.args)
        with self.assertRaisesRegex(AssertionError, 'exceeds bound'):
            original.auth_boundary(*self.args, cleanup=True)

    def test_world_ownership_selection_and_retry_mutations_rejected(self):
        for field, value in [('epoch', 981), ('retry', 3), ('retry', True),
                             ('world', {}), ('pending', {}), ('connected', False),
                             ('ready', True), ('latest', [{}]), ('phase', 'online')]:
            args = deepcopy(self.args)
            args[1][field] = value
            with self.subTest(field=field), self.assertRaises(AssertionError):
                cancel_boundary(*args)
        for field, value in [('zone_connections', 1), ('zone_port', 33167),
                             ('handoffs', [{}]), ('manager_login_result', 0), ('last_close', None)]:
            args = deepcopy(self.args); args[1]['transport'][field] = value
            with self.subTest(field=field), self.assertRaises(AssertionError):
                cancel_boundary(*args)
        args = deepcopy(self.args); args[1]['character_selection']['selection_id'] += 1
        with self.assertRaises(AssertionError): cancel_boundary(*args)

    def test_any_business_or_non_authentication_evidence_rejected(self):
        for mutation in ('extra_http', 'selection_http', 'zone', 'manager6', 'missing_protocol',
                         'duplicate_protocol', 'missing_boundary', 'event_order', 'wrong_phase',
                         'wrong_result', 'wrong_count', 'unexpected_event', 'future_clock', 'old_epoch'):
            initial, current, requests, rows = deepcopy(self.args)
            protocol = next(q for q in rows if q['type'] == 'protocol')
            if mutation == 'extra_http': requests.append(deepcopy(requests[0]))
            elif mutation == 'selection_http': requests[0]['path'] = '/api/characters/select'
            elif mutation == 'zone': protocol['role'] = 'zone'
            elif mutation == 'manager6': protocol.update(role='manager', opcode=6)
            elif mutation == 'missing_protocol': rows.remove(protocol)
            elif mutation == 'duplicate_protocol': rows.insert(rows.index(protocol), deepcopy(protocol))
            elif mutation == 'missing_boundary': rows.pop()
            elif mutation == 'event_order': rows.reverse()
            elif mutation == 'wrong_phase': next(q for q in rows if q['type']=='phase')['phase']='online'
            elif mutation == 'wrong_result': next(q for q in rows if q['type']=='login_status')['result']=1
            elif mutation == 'wrong_count': current['packet_counts']['manager:send:6']=1
            elif mutation == 'unexpected_event': rows[0]['type']='world'
            elif mutation == 'future_clock': rows[-1]['bridge_ms']=current['bridge_ms']+1
            elif mutation == 'old_epoch': rows[0]['epoch']=initial['epoch']
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                cancel_boundary(initial, current, requests, rows)

    def test_initial_boundary_must_be_owned_offline(self):
        args = deepcopy(self.args); args[0]['phase']='selecting'
        with self.assertRaises(AssertionError): cancel_boundary(*args)


if __name__ == '__main__':
    unittest.main()
