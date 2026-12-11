"""Replay two archived real transactions through the reusable growth modules.

The complete entry anchor is trusted from the separately audited archive here;
these tests cover the subsequent original asset/motion/HTTP/SSE integration.
They perform no login, browser, network, or new server operation.
"""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import gzip
import hashlib
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tests/browser'), str(ROOT / 'gateway')]
from fireball_growth_assets import GrowthAssets
from fireball_growth_motion_ledger import MotionLedger


def read_case(directory):
    folder = ROOT / 'docs/evidence' / directory
    pins = json.loads((folder / 'PINS.json').read_text())
    def read(name):
        data = (folder / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == pins[name]
        return gzip.decompress(data) if name.endswith('.gz') else data
    report = json.loads(read('report.json.gz'))
    rows = [json.loads(line) for line in read('packets.ndjson.gz').splitlines()]
    event_name = ('growth-safe-events.json.gz' if (folder / 'growth-safe-events.json.gz').exists()
                  else 'growth-safe-events.json')
    events = json.loads(read(event_name))
    return report, rows, events


def replay(directory, prepared, *, map_id="003", wounded023_growth=False, cycle_index=None):
    report, rows, events = read_case(directory)
    state = lambda name: deepcopy(next(x['state'] for x in report['steps'] if x['step'] == name))
    if cycle_index is None:
        operations = report['growth_once']
        initial = state('growth_once_fresh_candidate_unvalidated')
    else:
        assert cycle_index == 0 and len(report['growth_cycles']) == 1
        operations = report['growth_cycles'][0]
        initial = state('growth_cycle_0_fresh_candidate_unvalidated')
    motion = MotionLedger(initial, rows, events, prepared_active=prepared, map_id=map_id)
    def anchor(s, rs):
        assert s == initial and rs == rows
        return {'archived_entry_anchor': True, 'entry_verified_separately': True}
    assets = GrowthAssets(initial, rows, events, entry_check=anchor,
                          motion_check=motion.check, prepared_active=prepared, map_id=map_id,
                          wounded023_growth=wounded023_growth)
    proofs = [assets.check('fresh', initial, initial, None, rows, events)]
    for kind in (('recall',) if prepared else ('summon', 'attack', 'recall')):
        op = operations[kind]
        before, body, after = op['before'], op['body'], op['after']
        arm = {k: v for k, v in body.items() if k != 'request_id'}
        proofs.append(assets.check('before_' + kind, before, before, arm, rows, events))
        for item in report['business_prewrite_checks']:
            if item['kind'] == kind:
                proofs.append(assets.prewrite(kind, item['before'], item['body'], rows, events))
        dispatch = next(x for x in report['dispatch_business'] if x['kind'] == kind)
        path = '/api/attack' if kind == 'attack' else '/api/pets/' + kind
        request = next(x for x in report['requests'] if x['path'] == path)
        assert request['body'] == dispatch['body'] == body
        motion.register(kind, dispatch['before'], body, op['reply'], http_status=request['http_status'])
        proofs.append(assets.check('attack_observation' if kind == 'attack' else kind,
                                   before, after, body, rows, events))
        if kind == 'attack':
            proofs.append(assets.settle(before, after, body, rows, events))
    final = state('growth_before_close')
    proofs.append(assets.check('complete', initial, final, None, rows, events))
    return SimpleNamespace(report=report, rows=rows, events=events, initial=initial,
                           final=final, assets=assets, motion=motion, proofs=proofs)


class ActualGrowthReplayTests(unittest.TestCase):
    def test_prepared_recall_without_fabricated_summon(self):
        case = replay('t1641-normal-active-recall', True)
        self.assertIsNone(case.assets.summon)
        self.assertEqual(set(case.motion._registered), {'recall'})
        self.assertEqual(case.final['world']['pets']['1:1']['experience'], '73469')
        self.assertTrue(all(p['full_assets_verified'] and p['motion']['full_motion_verified'] for p in case.proofs))

    def test_real_damage_growth_and_normal_recall(self):
        case = replay('t1647-first-slot2-growth', False)
        self.assertEqual(set(case.motion._registered), {'summon', 'attack', 'recall'})
        self.assertEqual(case.final['world']['player']['experience'], '65739')
        self.assertEqual(case.final['world']['player']['gold'], 7987624)
        self.assertEqual(case.final['world']['pets']['1:1']['experience'], '73569')
        self.assertTrue(case.assets.settled)
        self.assertTrue(all(p['full_assets_verified'] and p['motion']['full_motion_verified'] for p in case.proofs))
        corrupted = deepcopy(case.final)
        corrupted['world']['inventory']['pocket']['0']['duration'] -= 1
        with self.assertRaises(AssertionError):
            case.assets.check('complete', case.initial, corrupted, None, case.rows, case.events)


if __name__ == '__main__':
    unittest.main()
