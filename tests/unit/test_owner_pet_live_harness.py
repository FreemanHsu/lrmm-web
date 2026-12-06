"""T142 pure harness checks: no browser, socket, HTTP, SQL or credentials."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'browser/test_owner_pet_live.py'


def load():
    spec = importlib.util.spec_from_file_location('owner_pet_live_pure', SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load()


def fixture():
    pets = {}
    # Sparse real-slot shape: active0 and active2 (motion1 and3), plus six pocket.
    for generation, (storage, slot) in enumerate([(0, 0), (0, 2)] + [(1, i) for i in range(6)], 1):
        raw = bytes([storage, slot]) + (400 + generation).to_bytes(2, 'little') + bytes(116)
        pets[f'{storage}:{slot}'] = dict(storage=storage, slot=slot, resource=400 + generation,
            name='synthetic', budget=5, sex=0, variant=0, record91=0, stats=[20] * 14,
            hp=20, max_hp=20, synergy=0, equipment_slots=3, equipment_items=[0, 0, 0],
            equipment_durations=[0, 0, 0], generation=generation, projection_revision=0,
            provenance='packet', stats_current=True,
            origin=dict(storage=storage, slot=slot, record_hex=raw.hex(), raw_hash=hashlib.sha256(raw).hexdigest()),
            token='must-not-leak', ticket='must-not-leak')
    item = dict(slot=9, item=806, count=1, option=0, option_level=0, duration=12, synergy=0, synergy_level=0,
                serial='must-not-leak')
    return dict(mode='standalone', phase='online', ready=True, connected=True, epoch=19, retry=0,
        token='must-not-leak', characters=[{'password': 'must-not-leak'}],
        packet_counts={'zone:send:100': 1, 'zone:send:105': 1, 'zone:send:None': 3, 'zone:receive:103': 8},
        world=dict(pet_roster_revision=8, pets_snapshot_complete=True, skills_snapshot_complete=True,
            pets=pets, player={'gold': 123456, 'cell': [21, 37]}, map='test-map',
            inventory={'pocket': {'9': item}, 'equipment': {}}),
        latest=[{'slot': s, 'generation': g, 'motion_revision': 0, 'cell': [21, 37], 'target': [21, 37]}
                for s, g in ((0, 0), (1, 1), (3, 2))])


class OwnerPetLiveHarnessTests(unittest.TestCase):
    def test_import_is_inert(self):
        with patch('socket.socket', side_effect=AssertionError('socket forbidden')), \
             patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
             patch('subprocess.check_output', side_effect=AssertionError('process forbidden')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('source read forbidden')), \
             patch.dict(sys.modules, {'playwright.sync_api': None}):
            imported = load()
        self.assertEqual(imported.ORIGIN, probe.ORIGIN)

    def test_cli_missing_optins_never_reaches_network(self):
        for args in ([], ['--exclusive-root-lease'], ['--allow-login-readonly'],
                     ['--exclusive-root-lease', '--allow-login-readonly', '--output', 'var/no-run']):
            with self.subTest(args=args), patch.object(probe, 'hashes', return_value={}), \
                 patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
                 patch('sys.stderr', new_callable=io.StringIO), self.assertRaises(SystemExit) as result:
                probe.main(args)
            self.assertEqual(result.exception.code, 2)

    def test_digest_mode_offline(self):
        with patch.object(probe, 'hashes', return_value={'source': 'sha'}), \
             patch('urllib.request.build_opener', side_effect=AssertionError('HTTP forbidden')), \
             patch('sys.stdout', new_callable=io.StringIO) as output:
            self.assertEqual(probe.main(['--print-source-digest']), 0)
        self.assertEqual(output.getvalue().strip(), probe.digest({'source': 'sha'}))

    def test_fresh_output_rejects_escape_existing_and_var_itself(self):
        for path in ('var', '.', '../outside', '/tmp/t142-must-not-write'):
            with self.subTest(path=path), self.assertRaises(AssertionError):
                probe.fresh_output(path)

    def test_network_gate_exact_origin_routes_stages_and_empty_bodies(self):
        allow = lambda method, path, stage='login_first', owned=False, body=None: probe.permitted_request(
            method, probe.ORIGIN + path, {'/', '/index.html', '/world-player.js'}, stage, owned, body)
        for path in ('/', '/world-player.js', '/api/config', '/api/state', '/api/events'):
            self.assertTrue(allow('GET', path))
        self.assertTrue(allow('POST', '/api/login', body={}))
        self.assertTrue(allow('POST', '/api/logout', 'cleanup', True, {}))
        for path in ('/api/move', '/api/attack', '/api/stop', '/api/pet/summon', '/api/inventory/transfer',
                     '/api/fault', '/api/delay', '/api/state?token=x', '/api/events#x', '/unknown', '/%61pi/state'):
            self.assertFalse(allow('GET', path))
            self.assertFalse(allow('POST', path, body={}))
        for method, stage, owned, body in [('POST', 'reload_refresh', False, {}),
                ('POST', 'login_first', True, {}), ('POST', 'login_first', False, {'token': 'secret'}),
                ('POST', 'login_first', False, []), ('PUT', 'login_first', False, {})]:
            self.assertFalse(allow(method, '/api/login', stage, owned, body))
        self.assertFalse(allow('POST', '/api/logout', 'cleanup', False, {}))
        for origin in ('https://127.0.0.1:18800', 'http://localhost:18800', 'http://127.0.0.1:18801',
                       'http://user@127.0.0.1:18800', 'http://example.org', 'ws://127.0.0.1:18800'):
            self.assertFalse(probe.permitted_request('GET', origin + '/api/state', set(), 'preflight', False))

    def test_offline_precondition_strict(self):
        state = dict(mode='standalone', phase='offline', connected=False, ready=False, epoch=0)
        self.assertTrue(probe.is_offline(state))
        for key, value in [('mode', 'legacy'), ('phase', 'online'), ('connected', True), ('ready', True),
                           ('connected', 0), ('ready', 0), ('epoch', True)]:
            self.assertFalse(probe.is_offline({**state, key: value}))

    def test_packet_audit_rejects_every_other_zone_send(self):
        baseline = fixture()['packet_counts']
        self.assertEqual(probe.audit_packets(baseline, online=True), baseline)
        for opcode in range(256):
            if opcode in (100, 105):
                continue
            with self.subTest(opcode=opcode), self.assertRaises(AssertionError):
                probe.audit_packets({**baseline, f'zone:send:{opcode}': 1}, online=True)
        for key, value in [('zone:send:105', 2), ('zone:send:100', 0), ('zone:send:None', True)]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                probe.audit_packets({**baseline, key: value}, online=True)

    def test_public_projection_validates_origin_and_omits_auth_opaque_serials(self):
        state = fixture()
        before = copy.deepcopy(state)
        row = probe.public_state(state)
        probe.validate_online(row, 19)
        self.assertEqual(state, before)
        serialized = json.dumps(row)
        for secret in ('must-not-leak', 'record_hex', 'characters', 'token', 'ticket', 'serial'):
            self.assertNotIn(secret, serialized)
        for change in ({'raw_hash': '0' * 64}, {'record_hex': '00'}, {'slot': 1}, {'storage': 1}):
            altered = fixture()
            altered['world']['pets']['0:0']['origin'].update(change)
            with self.subTest(change=change), self.assertRaises(AssertionError):
                probe.public_state(altered)

    def test_online_generation_sparse_motion_and_completeness_guards(self):
        row = probe.public_state(fixture())
        for mutate in [lambda r: r.update(epoch=20), lambda r: r.update(pet_roster_revision=True),
                       lambda r: r.update(pets_snapshot_complete=False),
                       lambda r: r['pets'].pop('1:5'),
                       lambda r: r['pets']['1:0'].update(generation=1),
                       lambda r: r['latest'][2].update(slot=2),
                       lambda r: r['latest'][2].update(generation=99),
                       lambda r: r['latest'].append(copy.deepcopy(r['latest'][1]))]:
            altered = copy.deepcopy(row)
            mutate(altered)
            with self.assertRaises(AssertionError):
                probe.validate_online(altered, 19)

    def test_actual_bd_stat_delta_provenance_is_accepted(self):
        row = probe.public_state(fixture())
        row['pets']['0:0'].update(provenance='stat_delta', projection_revision=1)
        probe.validate_online(row, 19)
        row['pets']['0:0']['provenance'] = 'stat'
        with self.assertRaises(AssertionError):
            probe.validate_online(row, 19)

    def test_stable_assets_allow_natural_ticks_but_protect_slots_resources_counts_gold(self):
        row = probe.public_state(fixture())
        altered = copy.deepcopy(row)
        altered['pets']['0:0']['stats'][10:12] = [5, 8]
        altered['pets']['0:0'].update(generation=100, hp=5, status=1, equipment_durations=[1, 2, 3])
        altered['inventory']['pocket']['9']['duration'] = 11
        self.assertEqual(probe.stable_assets(row), probe.stable_assets(altered))
        for mutate in [lambda r: r.update(gold=0), lambda r: r['pets']['0:0'].update(resource=999),
                       lambda r: r['pets']['0:0']['stats'].__setitem__(0, 99),
                       lambda r: r['inventory']['pocket']['9'].update(count=2),
                       lambda r: r['inventory']['pocket']['9'].update(slot=10),
                       lambda r: r['pets'].pop('1:5')]:
            changed = copy.deepcopy(row)
            mutate(changed)
            self.assertNotEqual(probe.stable_assets(row), probe.stable_assets(changed))

    def test_presentation_matches_actual_slots_not_compacted_indices(self):
        row = probe.public_state(fixture())
        view = dict(epoch=19, ready=True, revision=8,
            pets={k: {'resource': p['resource'], 'generation': p['generation']} for k, p in row['pets'].items()},
            motion=[{'slot': m['slot'], 'generation': m['generation']} for m in row['latest']])
        view['sim'] = copy.deepcopy(view['motion'])
        probe.validate_presentation(row, view)
        view['sim'][2]['slot'] = 2
        with self.assertRaises(AssertionError):
            probe.validate_presentation(row, view)

    def test_exception_redaction_and_redirect_rejection(self):
        for error in (RuntimeError('token secret'), AssertionError('token secret')):
            self.assertNotIn('secret', json.dumps(probe.safe_error(error)))
        self.assertEqual(probe.safe_error(probe.HarnessFailure('Fixed harness reason'))['message'], 'Fixed harness reason')
        with self.assertRaises(RuntimeError):
            probe.NoRedirect().redirect_request(None, None, 302, '', {}, 'http://external.invalid')


if __name__ == '__main__':
    unittest.main()
