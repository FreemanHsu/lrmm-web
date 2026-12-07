"""T548 offline-only tests: no credentials, registry, Git or console access."""
import _paths
import ast
import copy
from contextlib import ExitStack
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_ordinary_purchase_configuration as d


def row():
    return [3704, 2, 10000, 999] + [0] * 18


def offline(epoch=147):
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
        epoch=epoch, retry=1, world=None, pending=None, character_selection=None,
        transport=dict(last_close=dict(epoch=epoch-1, complete=True, roles=['login', 'manager', 'zone']),
                       manager_login_result=None, zone_port=None, zone_connections=0, handoffs=[]))


class ConfigurationTests(unittest.TestCase):
    def test_exact_single_query_and_explicit_remote_plan(self):
        self.assertEqual(d.QUERY, 'SELECT ' + ','.join('COALESCE(' + k + ',-1)' for k in d.FIELDS)
                         + ' FROM S_Data.s_item WHERE idx=3704 LIMIT 2;')
        self.assertEqual(len(d.FIELDS), 22)
        tree = ast.parse(d.REMOTE.replace('PAYLOAD', '{}', 1))
        plan = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == 'PLAN' for t in n.targets))
        self.assertEqual(ast.literal_eval(plan), (('item3704', d.QUERY),))
        with patch.object(d.shared, 'ConsoleStream') as stream:
            d.console_stream({})
            stream.assert_called_once_with({}, remote=d.REMOTE)

    def test_complete_numeric_row_and_unknown_values_preserved_without_approval(self):
        value = row()
        for field, number in [('restrict_type', 2), ('roll_spell_idx', 401), ('type', 60), ('maxCnt', 71)]:
            value[d.FIELDS.index(field)] = number
        result = d.parse_rows([value])
        self.assertEqual(result['values'], value)
        self.assertEqual(result['item']['restrict_type'], 2)
        self.assertIn('nonzero_roll_spell_idx', result['review_reasons'])
        self.assertNotIn('nonzero_restrict_type', result['review_reasons'])
        self.assertFalse(result['provider_approved'])
        self.assertFalse(result['live_catalog_verified'])

    def test_missing_duplicate_null_wrong_identity_and_column_width(self):
        cases = [[], [row(), row()], [row()[:-1]], [row()+[0]]]
        for i, value in [(0, 806), (1, True), (2, None), (3, -1), (4, 1.0), (4, '0')]:
            bad = row(); bad[i] = value; cases.append([bad])
        for rows in cases:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                d.parse_rows(rows)

    def test_all_numeric_bounds(self):
        for field, maximum in d.FIELD_MAX.items():
            for value in (-1, maximum+1):
                bad = row(); bad[d.FIELDS.index(field)] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    d.parse_rows([bad])

    def test_offline_accepts_145_or_147_and_requires_previous_normal_close(self):
        for epoch in (145, 147):
            self.assertEqual(d.validate_offline(offline(epoch), epoch), offline(epoch))
        cases = []
        for key, value in [('epoch', True), ('epoch', 145), ('world', {}), ('ready', True), ('pending', {}), ('retry', False)]:
            state = offline(); state[key] = value; cases.append(state)
        for key, value in [('zone_connections', False), ('zone_connections', 1), ('handoffs', [{}]),
                           ('last_close', dict(epoch=144, complete=True, roles=['login', 'manager', 'zone']))]:
            state = offline(); state['transport'][key] = value; cases.append(state)
        for state in cases:
            with self.assertRaises(ValueError): d.validate_offline(state, 147)

    def test_full_json_bytes_are_pinned_and_duplicates_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / 'offline.json'
            raw = json.dumps(offline()).encode(); path.write_bytes(raw)
            args = SimpleNamespace(offline_state=path, offline_state_sha256=d.sha(raw), offline_epoch=147)
            self.assertEqual(d.read_offline(args), d.sha(raw))
            path.write_bytes(raw+b'\n')
            with self.assertRaises(ValueError): d.read_offline(args)
            path.write_text('{"epoch":147,"epoch":147}')
            with self.assertRaises(ValueError): d.read_json(path, 1024)

    def test_registry_ready_matching_epoch_and_shape(self):
        value = dict(schema='lrmm-starter-reward-registry-v1', revision=1,
                     epoch_high_water=147, epoch_state='ready', legacy_digest=None, characters={})
        with patch.object(d, 'read_json', return_value=(value, 'a'*64)):
            self.assertEqual(d.persistent_epoch(147)['sha256'], 'a'*64)
            for key, replacement in [('epoch_high_water', 145), ('epoch_high_water', True), ('epoch_state', 'advancing')]:
                bad = dict(value, **{key: replacement})
                with patch.object(d, 'read_json', return_value=(bad, 'a'*64)), self.assertRaises(ValueError):
                    d.persistent_epoch(147)


class DriverTests(unittest.TestCase):
    def invoke(self, *, rows=None, logout_failure=False, drift_at=None, offline_failure=False):
        result = dict(status='running', queries_dispatched=0, console_logged_out=True,
                      inspection_complete=False, observation_provisional=True)
        args = SimpleNamespace(source_commit='b'*40, offline_epoch=147, setup_doc=Path('/unused'))
        sent, saved = [], []
        messages = [dict(kind='ready', index=0), dict(kind='rows', index=0, frame='complete', rows=[row()] if rows is None else rows)]
        final = dict(kind='final', read_only=True, console_logged_out=True, completed=1, stopped=False, diagnostic=None)
        messages.append(final)
        class Stream:
            def __init__(self, credentials): pass
            def send(self, value): sent.append(value)
            def receive(self):
                if logout_failure and len(messages) == 1:
                    messages.clear()
                    raise d.transport.transport_failure('ssh_failed')
                if messages: return messages.pop(0)
                raise d.transport.transport_failure('ssh_failed')
            def finish(self): pass
            def close(self): pass
        count = 0
        def registry(epoch):
            nonlocal count
            count += 1
            return dict(epoch_high_water=147, epoch_state='ready', sha256=('z' if drift_at == count else 'a')*64)
        with ExitStack() as stack:
            stack.enter_context(patch.object(d, 'source_fingerprints', return_value={}))
            stack.enter_context(patch.object(d, 'verify_source_commit'))
            stack.enter_context(patch.object(d, 'read_offline', side_effect=ValueError('offline') if offline_failure else lambda _: 'c'*64))
            stack.enter_context(patch.object(d, 'persistent_epoch', side_effect=registry))
            creds = stack.enter_context(patch.object(d.prior, 'load_credentials', return_value={}))
            console = stack.enter_context(patch.object(d, 'console_stream', side_effect=Stream))
            error = None
            try:
                d.inspect_configuration(result, args, {}, lambda: saved.append(copy.deepcopy(result)))
            except Exception as exc:
                error = exc
            return result, sent, saved, error, creds.call_count, console.call_count

    def test_one_query_normal_logout_and_provisional_checkpoint(self):
        r, sent, saved, error, creds, sessions = self.invoke()
        self.assertIsNone(error)
        self.assertEqual(sent, ['CONTINUE 0\n', 'CONTINUE 0\n'])
        self.assertEqual((creds, sessions, r['queries_dispatched']), (1, 1, 1))
        self.assertTrue(r['inspection_complete']); self.assertFalse(r['observation_provisional'])
        self.assertFalse(r['configuration']['provider_approved'])
        self.assertTrue(any('observation' in s and s['observation_provisional'] for s in saved))

    def test_bad_rows_preserve_observation_and_dispatch(self):
        value = row(); value[6] = None
        r, sent, _, error, _, _ = self.invoke(rows=[value])
        self.assertIsInstance(error, ValueError)
        self.assertEqual(r['observation']['rows'], [value])
        self.assertEqual(r['queries_dispatched'], 1)
        self.assertTrue(r['dispatch_may_have_executed'])
        self.assertEqual(sent, ['CONTINUE 0\n', 'STOP\n'])
        self.assertFalse(r['inspection_complete'])

    def test_logout_failure_never_completes_and_keeps_query_result(self):
        r, _, _, error, _, _ = self.invoke(logout_failure=True)
        self.assertIsNotNone(error)
        self.assertIn('configuration', r)
        self.assertFalse(r['console_logged_out']); self.assertTrue(r['root_action_required'])
        self.assertFalse(r['inspection_complete']); self.assertTrue(r['observation_provisional'])
        self.assertEqual(r['queries_dispatched'], 1)

    def test_offline_failure_blocks_credentials_and_console(self):
        r, sent, _, error, creds, sessions = self.invoke(offline_failure=True)
        self.assertIsNotNone(error); self.assertEqual((sent, creds, sessions), ([], 0, 0))
        self.assertEqual(r['queries_dispatched'], 0)

    def test_registry_byte_drift_blocks_dispatch_or_final_completion(self):
        for when in (2, 3):
            r, sent, _, error, _, _ = self.invoke(drift_at=when)
            self.assertIsNotNone(error); self.assertFalse(r['inspection_complete'])
            self.assertEqual(r['queries_dispatched'], 0 if when == 2 else 1)
            if when == 2: self.assertNotIn('CONTINUE 0\n', sent)

    def test_preflight_and_digest_never_credentials_registry_or_transport(self):
        sources = {}; digest = d.prior.source_digest(sources)
        args = ['--preflight-only', '--read-only', '--exclusive-root-lease', '--gateway-stopped',
                '--execute-fixed-query', '--source-commit', 'b'*40, '--source-digest', digest,
                '--offline-state-sha256', 'c'*64, '--offline-epoch', '147',
                '--offline-state', '/unused/offline.json', '--setup-doc', '/unused/setup',
                '--output', str(d.ROOT/'var/t548-synthetic/report.json')]
        with ExitStack() as stack:
            stack.enter_context(patch('sys.stdout', new_callable=io.StringIO))
            stack.enter_context(patch.object(d, 'source_fingerprints', return_value=sources))
            stack.enter_context(patch.object(d, 'verify_source_commit'))
            read = stack.enter_context(patch.object(d, 'read_offline'))
            registry = stack.enter_context(patch.object(d, 'persistent_epoch'))
            creds = stack.enter_context(patch.object(d.prior, 'load_credentials'))
            console = stack.enter_context(patch.object(d, 'run_console'))
            self.assertEqual(d.main(['--print-source-digest']), 0)
            read.assert_not_called()
            self.assertEqual(d.main(args), 0)
            read.assert_called_once()
            self.assertEqual(d.main(['--query', 'SELECT 1']), 1)
            registry.assert_not_called(); creds.assert_not_called(); console.assert_not_called()


if __name__ == '__main__':
    unittest.main()
