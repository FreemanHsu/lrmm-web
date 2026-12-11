"""T968 narrow offline checks; archived states never authorize live execution."""
import _paths
import ast
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(_paths.ROOT / 'tests/browser'))
import observe_owned_session as d


def fixture():
    folder = _paths.ROOT / 'docs/evidence/t964-speed-observe01'
    report = json.loads(gzip.decompress((folder / 'report.json.gz').read_bytes()))
    state = deepcopy(next(r['state'] for r in report['steps'] if r['step'] == 'fresh_entry'))
    rows = d.speed_end_rows(folder / 'packets.ndjson', 0, state['epoch'])
    return state, rows


def end_packet(state, *, kind=3, actor=None, action=1, skill=28, effect=13):
    if actor is None: actor = state['world']['player']['entity_id']
    return struct.pack('<BBHBBBB', 0x45, kind, actor, action, 1, skill, effect)


def ended(state):
    s = deepcopy(state); s['bridge_ms'] += 1000
    s['world']['player']['effects'] = []
    s['world']['skill_effects'].update(effects=[], known_absent=[13])
    return s


class FakePage:
    def __init__(self): self.waits = []; self.presentation = dict(available=True, current=False)
    def wait_for_timeout(self, ms): self.waits.append(ms)
    def evaluate(self, expression): return self.presentation


class FakeSession:
    def __init__(self, state, out):
        self.value = state; self.page = FakePage(); self.out = Path(out); self.source = {'source': 'unchanged'}
        self.report = dict(errors=[], steps=[], requests=[dict(path=p) for p in d.SPEED_END_POSTS[:2]])
    def state(self): return deepcopy(self.value)
    def snapshot(self, label, state):
        self.report['steps'].append(dict(step=label, state=deepcopy(state))); return state
    def save(self): pass


class OwnerSpeedEndObserverTests(unittest.TestCase):
    def setUp(self): self.s, self.rows = fixture()

    def test_explicit_slot_mode_and_output(self):
        args = ['--owner-speed-end', '--execute', '--slot', '0', '--gateway-pid', '123', '--output', 'var/t968/offline-unused']
        self.assertEqual(d.speed_end_arguments(args).slot, 0)
        for bad in (args + ['--resync'], args[:3] + ['2'] + args[4:], args[1:],
                    [a for a in args if a != '--execute'], args[:-1] + ['var/other'],
                    args[:5] + ['0'] + args[6:]):
            with self.assertRaises(AssertionError): d.speed_end_arguments(bad)

    def test_fresh_complete_actual66_active_or_not_observable(self):
        proof = d.speed_end_entry(self.s, self.rows); self.assertTrue(proof['active'])
        absent = ended(self.s)
        raw66 = next(p for p in self.rows if p[0] == 0x66)
        rows = [raw66[:-3] + b'\x00']
        self.assertFalse(d.speed_end_entry(absent, rows)['active'])
        for rows in ([], [raw66, raw66], rows):
            with self.assertRaises(AssertionError): d.speed_end_entry(self.s, rows)
        for edit in (lambda s:s['world']['skill_effects'].update(complete=False),
                     lambda s:s['world']['skill_effects'].update(epoch=s['epoch']-1),
                     lambda s:s['world']['skills'].pop(), lambda s:s['world']['pets'].pop('0:1')):
            bad = deepcopy(self.s); edit(bad)
            with self.assertRaises(AssertionError): d.speed_end_entry(bad, self.rows)

    def test_exact_current_owner45(self):
        actor = self.s['world']['player']['entity_id']
        packet = end_packet(self.s)
        self.assertEqual(d.speed_end_proof([packet], actor), [packet.hex()])
        for kw in (dict(actor=actor+1), dict(kind=1)):
            self.assertEqual(d.speed_end_proof([end_packet(self.s, **kw)], actor), [])
        for kw in (dict(action=0), dict(action=2), dict(skill=9), dict(skill=10), dict(effect=12)):
            with self.assertRaises(AssertionError): d.speed_end_proof([end_packet(self.s, **kw)], actor)

    def test_capture_offset_epoch_and_receive_only(self):
        with TemporaryDirectory() as tmp:
            raw = Path(tmp) / 'raw.ndjson'; packet = end_packet(self.s).hex()
            old = json.dumps(dict(epoch=self.s['epoch'], data=packet)) + '\n'
            rows = [dict(epoch=self.s['epoch']-1, data=packet),
                    dict(epoch=self.s['epoch'], data=packet, direction='send'),
                    dict(epoch=self.s['epoch'], data=packet, role='auth')]
            raw.write_text(old + ''.join(json.dumps(r)+'\n' for r in rows))
            self.assertEqual(d.speed_end_rows(raw, len(old.encode()), self.s['epoch']), [])
            with raw.open('a') as f: f.write(old)
            self.assertEqual(d.speed_end_rows(raw, len(old.encode()), self.s['epoch']), [bytes.fromhex(packet)])
            with self.assertRaises(AssertionError): d.speed_end_rows(raw, raw.stat().st_size+1, self.s['epoch'])

    def test_same_epoch_party_source_and_zero_zone_send_budget(self):
        d.speed_end_state(self.s, self.s, self.s)
        d.speed_end_state(self.s, self.s, ended(self.s))
        edits = [lambda s:s.update(epoch=s['epoch']+1),
                 lambda s:s['latest'][0].update(attack=True),
                 lambda s:s['latest'][0].update(generation=99),
                 lambda s:s['world']['player'].update(cell=[0,0]),
                 lambda s:s['world']['combat'].update(target='3:22'),
                 lambda s:s['world']['skill_operation'].update(epoch=s['epoch']),
                 lambda s:s['world']['pets']['0:1'].update(generation=99)]
        edits += [lambda s, op=op:s['packet_counts'].update({f'zone:send:{op}':1}) for op in (152,117,72,132,69)]
        for edit in edits:
            bad = deepcopy(self.s); edit(bad)
            with self.assertRaises(AssertionError): d.speed_end_state(self.s, self.s, bad)
        before = deepcopy(self.s); before['packet_counts']['zone:send:None'] = 20
        with self.assertRaises(AssertionError): d.speed_end_state(before, before, self.s)

    def test_only_three_normal_posts(self):
        req = [dict(path=p) for p in d.SPEED_END_POSTS]
        for n in range(4): d.speed_end_http_budget(req[:n])
        d.speed_end_http_budget(req, final=True)
        for path in ('/api/resync','/api/skill/self-effect','/api/move','/api/attack'):
            with self.assertRaises(AssertionError): d.speed_end_http_budget(req[:2]+[dict(path=path)])
        with self.assertRaises(AssertionError): d.speed_end_http_budget(req+req[-1:])
        with self.assertRaises(AssertionError): d.speed_end_http_budget(req[:2], final=True)

    def loop(self, state, packets, *, times=(0,0,1), source=None, presentation=None):
        with TemporaryDirectory() as tmp:
            raw = Path(tmp)/'raw.ndjson'
            raw.write_text(''.join(json.dumps(dict(epoch=self.s['epoch'],data=p.hex()))+'\n' for p in packets))
            x = FakeSession(state, tmp)
            if presentation is not None: x.page.presentation = presentation
            with patch.object(d, 'source_hashes', return_value=source or x.source):
                result = d.observe_speed_end(x, raw, 0, self.s, clock=iter(times).__next__)
            self.assertTrue(all(0 < ms <= 1000 for ms in x.page.waits))
            x.saved_states=[]
            for entry in x.report.get('observations',[]):
                raw=(x.out/entry['state_gzip']).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),entry['sha256'])
                x.saved_states.append(json.loads(gzip.decompress(raw)))
            return result, x

    def test_end_needs_raw45_and_complete_current_absence(self):
        result, x = self.loop(ended(self.s), [end_packet(self.s)])
        self.assertEqual(result, 'observed_natural_end')
        self.assertEqual(x.report['end_proof']['epoch'], self.s['epoch'])
        self.assertEqual(x.saved_states[0],ended(self.s))
        self.assertEqual(len(x.report['steps']),0)
        with self.assertRaises(AssertionError): self.loop(ended(self.s), [])
        bad = ended(self.s); bad['world']['skill_effects']['known_absent'] = []
        with self.assertRaises(AssertionError): self.loop(bad, [end_packet(self.s)])
        result, _ = self.loop(self.s, [end_packet(self.s)], times=(0,0,600))
        self.assertEqual(result, 'unobserved')  # raw arrived before the state read: no local clearing

    def test_timeout_does_not_mutate_or_cast(self):
        original = deepcopy(self.s)
        result, x = self.loop(self.s, [], times=(0,0,600))
        self.assertEqual(result, 'unobserved'); self.assertEqual(self.s, original)
        self.assertEqual([r['path'] for r in x.report['requests']], list(d.SPEED_END_POSTS[:2]))
        self.assertEqual(x.page.waits, [1000])

    def test_source_or_replayed_presentation_stops_with_preimage(self):
        with self.assertRaises(AssertionError): self.loop(self.s, [], source={'source':'changed'})
        with self.assertRaises(AssertionError): self.loop(self.s, [], presentation=dict(available=True,current=True))
        with TemporaryDirectory() as tmp:
            x = FakeSession(self.s, tmp); original = deepcopy(self.s)
            d.speed_end_record(x, 'observation', self.s, 'fresh_entry')
            record = json.loads((Path(tmp)/'observation-assets.json').read_text())
            self.assertEqual(record['pet_hpmp_persistence'], 'unverified')
            self.assertIn('owner_and_pet_vitals', record['requires_root_review'])
            self.assertEqual(self.s, original)

    def test_default_and_resync_main_ast_unchanged(self):
        old = ast.parse(subprocess.check_output(['git','show','0ab15d0a1fd397ff57100599a15e64addb4aff88:tests/browser/observe_owned_session.py'],cwd=d.ROOT,text=True))
        new = ast.parse(Path(d.__file__).read_text())
        old_main = next(n for n in old.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        new_main = next(n for n in new.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        self.assertEqual(ast.dump(old_main), ast.dump(new_main))
        flow = ast.get_source_segment(Path(d.__file__).read_text(), next(n for n in new.body if isinstance(n,ast.FunctionDef) and n.name=='speed_end_main'))
        self.assertNotIn('/api/resync',flow); self.assertNotIn('/api/skill/self-effect',flow)
        self.assertIn("else 'not_observable'",flow)


if __name__ == '__main__': unittest.main()
