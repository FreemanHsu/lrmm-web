"""T302: explicit local archive/assets audit, not a default unit test.

Only local Git ls-tree/show and archived/public asset reads are used. Tracked
sources are compared with immutable blobs, so later task prose may evolve.
Reconstructed numeric rows below check retained normalized data; they are not
raw console output, a rerun of SELECT, or independent database authentication.
"""
import _paths
import copy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import unittest
from unittest.mock import patch

import check_pet_pocket_save as driver
import pet_pocket_save_model as model

ROOT = Path(__file__).resolve().parents[2]
COMMIT = '7743a40c2dd12e36939b4623da84264b72162491'
ARCHIVES = {
    'save': ('docs/evidence/t300-pet-pocket-save-01.json', '8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302'),
    'before': ('docs/evidence/t300-before-read-only-sql.json', '420a111caaf8d6222b425bd55448669269b3fddc4a5a82349ea9f6554f3ff9a7'),
    'after': ('docs/evidence/t300-after-read-only-sql.json', '6b84b1a1390cae5be0df9b2f8f628a71efb958509d102452c245ddd7d49b3d79'),
    'old': (driver.OLD_SQL, model.OLD_SQL_SHA256),
    'move': (driver.MOVE, model.MOVE_SHA256),
    'entry': (driver.REENTRY, driver.REENTRY_SHA),
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False)


def git(*args):
    assert args[0] in ('show', 'ls-tree')
    return subprocess.check_output(['git', *args], cwd=ROOT, timeout=20)


def stable(value):
    result = copy.deepcopy(value)
    del result['epoch'], result['player']['entity_id']
    for pet in result['pets'].values():
        del pet['generation']
    return result


class PocketSaveEvidenceReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = {k: (ROOT / p).read_bytes() for k, (p, _) in ARCHIVES.items()}
        cls.reports = {k: json.loads(v, object_pairs_hook=driver.transport.unique_pairs)
                       for k, v in cls.raw.items()}
        cls.save = cls.reports['save']

    def test_exact_archived_bytes_and_result_scope(self):
        for key, (_, digest) in ARCHIVES.items():
            self.assertEqual(sha(self.raw[key]), digest, key)
        r = self.save
        self.assertEqual(r['status'], 'selected_fields_observed')
        for key in ('inspection_complete', 'selected_fields_match', 'read_only', 'console_logged_out'):
            self.assertIs(r[key], True)
        self.assertEqual((r['uid'], r['slot'], r['serial']), (1, 1, '7716319698333339649'))
        self.assertIs(r['game_actions'], False)
        self.assertIs(r['lock_acquired'], False)  # exclusive ownership is root attestation
        self.assertIs(r['current_starter_snapshot_available'], False)
        self.assertEqual(r['retries'], 0)
        self.assertEqual(r['persistence'], 'partial_field_observation')
        self.assertEqual(r['comparison']['differences'], [])
        self.assertIs(r['comparison']['permanent_pet_identity_inferred'], False)
        self.assertIs(r['comparison']['historical_sources']['old_sql_is_new_observation'], False)
        self.assertEqual(len(r['comparison']['unknown']), 7)
        self.assertEqual(len(r['limits']), 5)

    def audit_sources(self, report, commit, total, tracked_count):
        sources = report['source_sha256_start']
        self.assertEqual(sources, report['source_sha256_end'])
        self.assertEqual(len(sources), total)
        self.assertEqual(sha(canonical(sources).encode()), report['source_digest'])
        tracked = set(git('ls-tree', '-r', '--name-only', commit).decode().splitlines())
        matched = {}
        for path, digest in sources.items():
            if path in tracked:
                raw = git('show', commit + ':' + path)
                matched[path] = sha(raw)
            else:
                self.assertTrue(path.startswith('web/'), path)
                raw = (ROOT / path).read_bytes()
            self.assertEqual(sha(raw), digest, path)
        self.assertEqual(len(matched), tracked_count)
        if 'tool_tracked_tree_sha256' in report:
            self.assertEqual(matched, report['tool_tracked_tree_sha256'])

    def test_all_302_sources_frozen_133_blobs_and_169_generated_assets(self):
        self.assertEqual(self.save['source_commit_attested'], COMMIT)
        self.audit_sources(self.save, COMMIT, 302, 133)

    def test_historical_sources_loaded_gateway_and_actual_static_body_hashes(self):
        for key, commit, total, count in (
                ('move', driver.MOVE_COMMIT, 282, 113),
                ('entry', driver.REENTRY_COMMIT, 285, 116)):
            r = self.reports[key]
            self.assertEqual(r['commit_start'], commit)
            self.assertEqual(r['commit_end'], commit)
            self.audit_sources(r, commit, total, count)
            self.assertEqual(len(r['loaded_gateway_sha256']), 64)
            for path, digest in r['loaded_gateway_sha256'].items():
                self.assertEqual(sha(git('show', driver.MOVE_COMMIT + ':' + path)), digest)
            self.assertEqual(r['assets'], r['actual_loaded_static_sha256'])
            self.assertEqual(len(r['assets']), 54)
            for url, digest in r['assets'].items():
                path = 'web/index.html' if url == '/' else 'web/' + url.lstrip('/')
                self.assertEqual(r['source_sha256_start'][path], digest)
                self.assertEqual(self.save['source_sha256_start'][path], digest)
        self.assertEqual(self.save['loaded_gateway_sha256'], self.reports['entry']['loaded_gateway_sha256'])

    def test_driver_archive_gate_with_real_git_and_no_live_capabilities(self):
        # Gate only: never main/inspect_save, credentials, offline GET or console.
        evidence = {ARCHIVES[k][0]: self.raw[k] for k in ('old', 'move', 'entry')}
        with patch.object(driver, 'offline_state', side_effect=AssertionError('HTTP forbidden')), \
             patch.object(driver, 'load_credentials', side_effect=AssertionError('credentials forbidden')), \
             patch.object(driver, 'run_console', side_effect=AssertionError('console forbidden')), \
             patch('socket.socket', side_effect=AssertionError('network forbidden')):
            current, report = driver.validate_evidence(evidence, self.save['source_sha256_start'],
                COMMIT, driver.expected_offline(18, 17), driver.MOVE_COMMIT,
                datetime.fromisoformat(self.save['observed_end_utc']))
        self.assertEqual(current, self.save['current_public'])
        self.assertEqual(report['reentry_context'], self.save['reentry_context'])

    def test_chronology_freshness_and_20_closed_samples(self):
        r, before, after = self.save, self.reports['before'], self.reports['after']
        values = [self.reports['old']['observed_end_utc'],
                  self.reports['move']['started_utc'], self.reports['move']['finished_utc'],
                  self.reports['entry']['started_utc'], self.reports['entry']['finished_utc'],
                  before['observed_utc'], r['observed_start_utc'], r['observed_end_utc'], after['observed_utc']]
        times = list(map(datetime.fromisoformat, values))
        self.assertEqual(times, sorted(times))
        # Diagnostic age and observed_utc were sampled separately (170 us apart).
        self.assertAlmostEqual((times[5] - times[4]).total_seconds(), before['reentry_age_seconds'], delta=.001)
        self.assertLess((times[7] - times[4]).total_seconds(), 1800)
        self.assertLess((times[7] - times[6]).total_seconds(), 180)
        expected = driver.expected_offline(18, 17)
        self.assertEqual(r['offline_samples'], [expected] * 20)
        self.assertEqual(before['offline'], expected)
        self.assertIs(after['state']['world'], None)
        for key in expected:
            if key == 'transport':
                self.assertEqual(after['state'][key]['last_close'], expected[key]['last_close'])
            else:
                self.assertEqual(after['state'][key], expected[key])
        self.assertEqual(after['state']['packet_counts'], self.reports['entry']['packet_counts_before_logout'])

    def test_actual_move_and_passive_request_packet_trace(self):
        move, entry = self.reports['move'], self.reports['entry']
        for report, expected in ((move, ['/api/login', '/api/characters/select', '/api/pets/move', '/api/logout']),
                                 (entry, ['/api/login', '/api/characters/select', '/api/logout'])):
            self.assertEqual([x['path'] for x in report['requests'] if x['method'] == 'POST'], expected)
            self.assertIs(report['actual_game_server'], True)
            self.assertIs(report['synthetic_events'], False)
            self.assertEqual(report['errors'], [])
            self.assertEqual(report['original_reward_operation_sha256'],
                             report['original_reward_operation_sha256_after'])
        self.assertIs(move['cancel_zero_post'], True)
        proof = move['confirmation_evidence']
        self.assertEqual(proof['receipt']['status'], 'confirmed')
        self.assertIs(proof['raw_wire_capture'], False)
        a, b = proof['packet_counts_before'], proof['packet_counts_after']
        self.assertEqual({k: b.get(k, 0) - a.get(k, 0) for k in a.keys() | b.keys()
                          if a.get(k, 0) != b.get(k, 0)},
                         {'zone:send:131': 1, 'zone:receive:145': 1, 'zone:receive:103': 1})
        self.assertEqual(entry['reentry_context']['packet_counts'].get('zone:send:131', 0), 0)
        self.assertEqual(entry['original_reward_operation_sha256'], self.save['original_reward_operation_sha256'])
        self.assertEqual(entry['journal_sha256_after'], self.save['journal_sha256_attested'])

    def test_nine_fixed_select_hashes_and_completion(self):
        self.assertEqual(self.save['query_sha256'], [sha(sql.encode()) for sql in driver.QUERIES])
        self.assertEqual([step for step, _, _ in driver.QUERY_PLAN],
            ['tables', 'schemas', 'counts_before', *['data_' + t for t in model.TABLES], 'counts_after'])
        self.assertEqual(self.save['queries_dispatched'], 9)
        self.assertEqual(self.save['maximum_queries'], 9)
        self.assertEqual(self.save['query_step'], 'counts_after')
        for sql in driver.QUERIES:
            self.assertTrue(sql.startswith('SELECT '))
            self.assertEqual(sql.count(';'), 1)
        # Runtime query definitions used by this audit must still be frozen bytes.
        for path in ('tools/check_starter_reward_save.py', 'tools/starter_reward_save_model.py',
                     'tools/check_pet_pocket_save.py', 'tools/pet_pocket_save_model.py'):
            self.assertEqual((ROOT / path).read_bytes(), git('show', COMMIT + ':' + path))

    def test_exact_selected_sql_delta_by_serial_and_item_address(self):
        old, current = (self.reports[k]['comparison']['stored'] for k in ('old', 'save'))
        def index(table, rows):
            return {(str(row['socket_type']) + ':' + str(row['socket_num']) if table == 'u_item'
                     else row['serial']): row for row in rows}
        changes = []
        for table in model.TABLES:
            a, b = index(table, old[table]), index(table, current[table])
            self.assertEqual(a.keys(), b.keys())
            for identity in a:
                self.assertEqual(a[identity].keys(), b[identity].keys())
                for field in a[identity]:
                    if a[identity][field] != b[identity][field]:
                        changes.append((table, identity, field, a[identity][field], b[identity][field]))
        self.assertEqual(sorted(changes), sorted([
            ('u_hero', '7716319698333339649', 'now_zone_x', 93, 107),
            ('u_hero', '7716319698333339649', 'now_zone_y', 111, 108),
            ('u_hench_1', '7716366045677772801', 'hench_order', 0, 19)]))
        self.assertEqual([len(current[t]) for t in model.TABLES], [1, 12, 6, 0, 0])

    def test_actual_120_bytes_and_independent_sql_mapping(self):
        move, entry = self.reports['move'], self.reports['entry']
        a, b = copy.deepcopy(move['before_public']), copy.deepcopy(move['after_public'])
        source, target = a['pets'].pop('1:0'), b['pets'].pop('1:19')
        self.assertEqual(a, b)
        self.assertEqual(bytes.fromhex(source['record_hex'])[:2], b'\x01\x00')
        self.assertEqual(bytes.fromhex(target['record_hex'])[:2], b'\x01\x13')
        self.assertEqual(source['record_hex'][4:], target['record_hex'][4:])
        self.assertEqual(stable(move['after_public']), stable(entry['reentry_public']))
        self.assertEqual(self.save['current_public'], entry['reentry_public'])
        sql = {f"{r['position']}:{r['hench_order']}": r for r in self.save['comparison']['stored']['u_hench_1']}
        for address, pet in self.save['current_public']['pets'].items():
            raw = bytes.fromhex(pet['record_hex'])
            self.assertEqual(len(raw), 120)
            self.assertEqual(sha(raw), pet['raw_hash'])
            self.assertEqual(pet['record_hex'], move['after_public']['pets'][address]['record_hex'])
            self.assertEqual(pet['origin']['record_hex'], pet['record_hex'])
            stats = list(struct.unpack_from('<14H', raw, 62))
            self.assertEqual(stats, pet['stats'])
            mapped = dict(position=raw[0], hench_order=raw[1], monster_type=int.from_bytes(raw[2:4], 'little'),
                sex=raw[29], state=raw[30], mixnum=int.from_bytes(raw[31:33], 'little'),
                baselevel=int.from_bytes(raw[35:37], 'little'), exp=str(int.from_bytes(raw[37:45], 'little')),
                hp=stats[10], mp=stats[11], growthtype=raw[90], enchant_grade=raw[91], item_slot_total=raw[101])
            for i in range(3):
                mapped['item_idx_' + str(i)] = int.from_bytes(raw[102+6*i:104+6*i], 'little')
                mapped['item_duration_' + str(i)] = int.from_bytes(raw[104+6*i:108+6*i], 'little')
            for field, value in mapped.items():
                self.assertEqual(value, sql[address][field], (address, field))
        self.assertEqual(sql['1:19']['serial'], '7716366045677772801')

    def test_retained_sql_revalidation_and_full_model_result(self):
        r = self.save
        # Reconstruct retained normalized numeric rows, not original wire rows.
        rows = {t: [[model.MARKERS[t]] + ([1] if t == 'u_hero' else []) +
                    [int(row[c]) for c in model.COLUMNS[t]] for row in r['comparison']['stored'][t]]
                for t in model.TABLES}
        self.assertEqual(r['counts_before'], r['counts_after'])
        self.assertEqual(model.validate_rows(r['metadata'], rows, r['counts_before'], r['counts_after']),
                         r['comparison']['stored'])
        actual = model.compare_pocket_save(r['current_public'], old_sql_report_bytes=self.raw['old'],
            move_report_bytes=self.raw['move'], table_rows=[dict(ordinal=1, name=t) for t in model.TABLES],
            metadata=r['metadata'], rows=rows, counts_before=r['counts_before'], counts_after=r['counts_after'])
        self.assertEqual(actual, r['comparison'])


if __name__ == '__main__':
    unittest.main()
