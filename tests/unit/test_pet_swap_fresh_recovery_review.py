"""T316 independent offline audit of the frozen T314 checkout.

Only public archived evidence reads are real. All Git/subprocess calls are mocked
or forbidden. No runtime, network, browser, credentials or shared cache is used.
The checkout path is deliberately real: it is never relabelled as the main tree.
"""
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch


MAIN = Path(__file__).resolve().parents[2]
CHECKOUT = Path(os.environ.get('LRMM_T316_REVIEW_CHECKOUT', str(MAIN))).resolve()
SOURCE = CHECKOUT / 'tests/browser/test_pet_pocket_swap_reentry_live.py'
SPEC = importlib.util.spec_from_file_location('t316_independent_review_target', SOURCE)
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)
BRIDGE_VALIDATOR = p.pinned_retry_bridge
RAW = {name: (CHECKOUT / name).read_bytes() for name in p.BRIDGE_PINS}
REPORTS = {name: json.loads(raw) for name, raw in RAW.items()}
PRIOR = json.loads((CHECKOUT / p.PRIOR).read_bytes())
OLD_HASH = REPORTS[p.FAILURE]['protected_full_public_row_sha256']


class Reply:
    status = 200

    def __init__(self, url, body):
        self.url, self.body = url, body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def geturl(self):
        return self.url

    def read(self, limit):
        return self.body[:limit]


class SyntheticTransport:
    """In-memory HTTP-shaped boundary; never delegates to urllib or sockets."""
    def __init__(self):
        self.current = copy.deepcopy(REPORTS[p.CANCEL]['before'])
        self.after_config = None
        self.after_post = copy.deepcopy(REPORTS[p.CANCEL]['after'])
        self.raise_post = False
        self.calls = []
        self.run = None

    def open(self, request, timeout):
        if isinstance(request, str):
            self.calls.append(('GET', request))
            if self.after_config is not None:
                self.current = copy.deepcopy(self.after_config)
            return Reply(request, b'{"token":"synthetic-only-token"}')
        # Check the actual implementation persisted intent and claimed budget
        # before it crossed the uncertain dispatch boundary.
        assert 'close' in self.run.budget.used
        assert self.run.saved[-1]['requests'][-1]['body'] == json.loads(request.data)
        assert request.full_url == p.ORIGIN + '/api/characters/cancel'
        self.calls.append(('POST', request.full_url, json.loads(request.data)))
        if self.raise_post:
            raise TimeoutError('synthetic uncertain dispatch')
        self.current = copy.deepcopy(self.after_post)
        return Reply(request.full_url, b'{}')

    @property
    def posts(self):
        return [row for row in self.calls if row[0] == 'POST']


def fresh_state(epoch):
    return dict(mode='standalone', phase='offline', epoch=epoch, retry=0,
        connected=False, ready=False, world=None, map=None, characters=[],
        character_selection=None, creation_operation=None, creation_previous=None,
        creation_unavailable=False, creation_last_result=copy.deepcopy(p.reentry.CREATION_WATERMARK),
        packet_counts={}, latest=[], pending=None, transition=None, transitions=[],
        dialog=None, dropped_old_updates=0,
        starter_reward=dict(storage_fault=False, operations=[]),
        transport=dict(last_close=None, manager_login_result=None, zone_port=None,
                       zone_connections=0, handoffs=[]))


class IndependentRecoveryReview(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'urllib.request.urlopen',
                     'urllib.request.OpenerDirector.open'):
            self.stack.enter_context(patch(name, side_effect=AssertionError('real IO forbidden')))
        self.stack.enter_context(patch.object(p.creation, 'read_regular',
            side_effect=AssertionError('runtime/cache reads forbidden')))
        self.stack.enter_context(patch.object(p.menu.urllib.request, 'build_opener', return_value=Mock()))
        self.stack.enter_context(patch.object(p.helper, 'static_paths', return_value={'/'}))
        self.stack.enter_context(patch.object(p, 'unchanged'))
        self.stack.enter_context(patch('subprocess.Popen',
                                      side_effect=AssertionError('all real subprocesses forbidden')))

    def run_fixture(self, *, fresh=False, epoch=29, attested=True):
        opts = dict(prior=PRIOR)
        if fresh:
            opts.update(fresh_after_retry_close=True, root_fresh_process_attested=attested)
        with patch.object(p, 'pinned_retry_bridge', side_effect=lambda: BRIDGE_VALIDATOR(RAW)):
            run = p.Run(MAIN / 'var/t316/synthetic-not-written', {}, 'a'*40, OLD_HASH,
                        epoch if fresh else 20, None if fresh else 19, 0 if fresh else 1,
                        'b'*40, {}, **opts)
        run.saved = []
        run.save = lambda: run.saved.append(copy.deepcopy(run.report))
        run.record = Mock()
        return run

    def retry_fixture(self):
        run = self.run_fixture()
        run.epoch, run.owned, run.stage = 21, True, 'cleanup'
        run.identity = run.close_observation = run.baseline = None
        run.budget.used = {'/api/login'}
        run.report.update(status='failed', ended_offline=False,
                          requests=[dict(method='POST', path='/api/login')])
        transport = SyntheticTransport()
        transport.run = run
        run.opener = p.base.BoundedOpener(transport)
        run.state = lambda: copy.deepcopy(transport.current)
        return run, transport

    def assert_refused(self, run, transport):
        with self.assertRaises(Exception):
            run.cleanup()
        self.assertEqual(transport.posts, [])
        self.assertNotIn('close', run.budget.used)

    def test_real_root_and_three_archived_pins_are_not_relabelled(self):
        self.assertEqual(p.ROOT, CHECKOUT)
        reports = p.pinned_retry_bridge(RAW)
        self.assertEqual(reports[p.CANCEL]['status'], 'failed')
        self.assertEqual(reports[p.CLOSURE]['state']['retry'], 3)
        for name, raw in RAW.items():
            self.assertEqual(hashlib.sha256(raw).hexdigest(), p.BRIDGE_PINS[name])
            altered = dict(RAW)
            altered[name] = raw + b'\n'
            with self.subTest(name=name), self.assertRaises(Exception):
                p.pinned_retry_bridge(altered)

    def test_bridge_semantics_reject_even_consistently_relinked_synthetic_hashes(self):
        # Repin all three synthetic documents in dependency order, so a semantic
        # refusal cannot accidentally pass because an unrelated link hash broke.
        changes = [
            (p.FAILURE, lambda r: r.update(status='observed')),
            (p.FAILURE, lambda r: r.update(failed_stage='select')),
            (p.FAILURE, lambda r: r.update(ended_offline=True)),
            (p.FAILURE, lambda r: r['requests'].append(dict(method='POST', path='/api/characters/select'))),
            (p.CANCEL, lambda r: r.update(post_dispatched=False)),
            (p.CANCEL, lambda r: r.update(root_exclusive_lease=False)),
            (p.CANCEL, lambda r: r['before_dispatch']['characters'][0].update(status_time=1)),
            (p.CANCEL, lambda r: r['after']['transport']['last_close'].update(complete=False)),
            (p.CLOSURE, lambda r: r.update(post_count=1)),
            (p.CLOSURE, lambda r: r.update(original_operation_sha256='0'*64)),
            (p.CLOSURE, lambda r: r['state'].update(world={})),
        ]
        for name, change in changes:
            reports = copy.deepcopy(REPORTS)
            change(reports[name])
            raws, pins = {}, {}
            for key in (p.FAILURE, p.CANCEL, p.CLOSURE):
                if key == p.CANCEL:
                    reports[key]['failure_sha256'] = pins[p.FAILURE]
                if key == p.CLOSURE:
                    reports[key]['original_close_report_sha256'] = pins[p.CANCEL]
                raws[key] = json.dumps(reports[key], sort_keys=True).encode()
                pins[key] = hashlib.sha256(raws[key]).hexdigest()
            with self.subTest(name=name), patch.object(p, 'BRIDGE_PINS', pins), self.assertRaises(Exception):
                p.pinned_retry_bridge(raws)

    def test_historical_current_envelope_cannot_override_frozen_blob_bytes(self):
        blob = b'synthetic immutable history blob'
        source = {name: hashlib.sha256(blob).hexdigest() for name in p.OWN}
        source[p.OWN[0]] = '0'*64
        reports = {p.FAILURE: dict(source_sha256_start=source,
            source_sha256_end=copy.deepcopy(source), source_digest=p.digest(source),
            commit_start=p.FAILURE_COMMIT, commit_end=p.FAILURE_COMMIT,
            tool_tracked_tree_sha256=copy.deepcopy(source))}
        def synthetic_git(argv, **kwargs):
            self.assertEqual(Path(kwargs['cwd']).resolve(), CHECKOUT)
            if argv == ['git', 'ls-tree', '-r', '--name-only', p.FAILURE_COMMIT]:
                return '\n'.join(p.OWN)
            self.assertIn(argv, [['git', 'show', p.FAILURE_COMMIT+':'+name] for name in p.OWN])
            return blob
        with patch.object(p.observe.subprocess, 'check_output', side_effect=synthetic_git), \
                self.assertRaisesRegex(AssertionError, 'Frozen failed T308 blob differs'):
            p.historical_retry_sources(reports)

    def test_fresh_cli_loaded_source_failure_precedes_output_browser_or_run(self):
        args = ['--exclusive-root-lease', '--allow-passive-reentry',
                '--fresh-after-retry-close', '--root-fresh-process-attested',
                '--expected-offline-epoch', '29', '--expected-zone-connections', '0',
                '--source-commit', 'a'*40, '--source-digest', p.digest({}),
                '--loaded-gateway-commit', 'not-a-frozen-commit',
                '--output', 'var/t308/pet-pocket-swap-reentry-T316-NOT-CREATED']
        with contextlib.ExitStack() as stack:
            for obj, name, value in [(p, 'hashes', {}), (p.selection, 'commit', 'a'*40),
                                     (p.move, 'ui_sources', None), (p, 'tool_tree_sources', {})]:
                stack.enter_context(patch.object(obj, name, return_value=value))
            run = stack.enter_context(patch.object(p, 'Run'))
            output = stack.enter_context(patch.object(p, 'fresh_output'))
            with self.assertRaisesRegex(AssertionError, 'Loaded gateway commit required'):
                p.main(args)
            run.assert_not_called()
            output.assert_not_called()

    def test_fresh_explicit_attestation_epoch_and_no_invented_close(self):
        for epoch in (26, 41, 1001):
            run = self.run_fixture(fresh=True, epoch=epoch)
            run.journal = Mock(return_value=({'synthetic': 'immutable operation'}, 'hash'))
            proof, close = run.offline_preflight(fresh_state(epoch))
            self.assertIsNone(close)
            self.assertFalse(proof['prior_close_observed'])
            self.assertEqual(proof['epoch'], epoch)
            self.assertTrue(run.report['loaded_gateway_is_root_attestation'])
            self.assertEqual(run.report['start_mode'], 'fresh_after_retry_close')
            run.journal.assert_called_once_with(epoch)
        for epoch in (25, 0, True):
            with self.subTest(epoch=epoch), self.assertRaises(Exception):
                self.run_fixture(fresh=True, epoch=epoch)
        with self.assertRaises(Exception):
            self.run_fixture(fresh=True, attested=False)

    def test_fresh_rejects_every_nonempty_connection_field_before_journal(self):
        changes = [('retry', 3), ('retry', False), ('world', {}), ('map', '057'),
                   ('characters', [{}]), ('character_selection', {}), ('latest', [{}]),
                   ('pending', {}), ('transition', {}), ('transitions', [{}]),
                   ('dialog', {}), ('dropped_old_updates', 1), ('creation_operation', {}),
                   ('creation_previous', {}), ('creation_unavailable', True),
                   ('packet_counts', {'zone:receive:102': 0}), ('epoch', 30)]
        for key, value in changes:
            run = self.run_fixture(fresh=True)
            run.journal = Mock()
            state = fresh_state(29)
            state[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(Exception):
                run.offline_preflight(state)
            run.journal.assert_not_called()
        for key, value in [('last_close', REPORTS[p.CLOSURE]['state']['transport']['last_close']),
                           ('zone_connections', 1), ('zone_connections', False),
                           ('zone_port', 12000), ('handoffs', [{}]), ('manager_login_result', 1)]:
            run = self.run_fixture(fresh=True)
            run.journal = Mock()
            state = fresh_state(29)
            state['transport'][key] = value
            with self.subTest(transport=key), self.assertRaises(Exception):
                run.offline_preflight(state)
            run.journal.assert_not_called()

    def test_normal_mode_does_not_accept_retry_close_or_fresh_boot(self):
        run = self.run_fixture()
        for state in (REPORTS[p.CLOSURE]['state'], fresh_state(20)):
            with self.assertRaises(Exception):
                run.offline_preflight(state)

    def test_retry_all_full_character_fields_protected_before_and_after_config(self):
        for after_config in (False, True):
            for slot in (0, 1):
                for field in REPORTS[p.CANCEL]['before']['characters'][slot]:
                    run, transport = self.retry_fixture()
                    state = copy.deepcopy(transport.current)
                    state['characters'][slot][field] = {'unexpected': 'type and value'}
                    state['character_selection']['characters'] = copy.deepcopy(state['characters'])
                    if after_config:
                        transport.after_config = state
                    else:
                        transport.current = state
                    with self.subTest(after_config=after_config, slot=slot, field=field):
                        self.assert_refused(run, transport)

    def test_retry_rejects_zone_unknown_and_select_packets_even_zero(self):
        for opcode in ('zone:send:100', 'zone:receive:102', 'manager:send:6',
                       'manager:send:5', 'manager:receive:3', 'login:send:99'):
            for count in (0, 1):
                run, transport = self.retry_fixture()
                transport.current['packet_counts'][opcode] = count
                with self.subTest(opcode=opcode, count=count):
                    self.assert_refused(run, transport)
                self.assertEqual(transport.calls, [])

    def test_retry_rejects_noninteger_missing_and_unbounded_counters(self):
        for count in (-1, 0, True, 1.0, 2, None):
            run, transport = self.retry_fixture()
            transport.current['packet_counts']['manager:send:2'] = count
            with self.subTest(count=count):
                self.assert_refused(run, transport)
        run, transport = self.retry_fixture()
        del transport.current['packet_counts']['manager:receive:7']
        self.assert_refused(run, transport)

    def test_retry_chain_bounds_and_strict_integer_epochs(self):
        for initial in (21, 30, 99):
            for retry in range(1, 6):
                state = copy.deepcopy(REPORTS[p.CANCEL]['before'])
                state.update(epoch=initial+retry, retry=retry)
                state['character_selection']['epoch'] = initial+retry
                state['transport']['last_close']['epoch'] = initial+retry-1
                self.assertEqual(p.retry_chain(state, initial, OLD_HASH)['epoch'], initial+retry)
        for value in (0, 6, -1, True, 3.0, None):
            run, transport = self.retry_fixture()
            transport.current['retry'] = value
            with self.subTest(retry=value):
                self.assert_refused(run, transport)

    def test_retry_full_close_evidence_rechecked_after_config(self):
        changes = [('epoch', 22), ('complete', False), ('complete', 1),
                   ('roles', ['manager', 'login']), ('roles', ['login', 'manager', 'zone']),
                   ('roles', ['manager']), ('extra', 'unknown')]
        for key, value in changes:
            run, transport = self.retry_fixture()
            transport.after_config = copy.deepcopy(transport.current)
            transport.after_config['transport']['last_close'][key] = value
            with self.subTest(key=key, value=value):
                self.assert_refused(run, transport)
            self.assertEqual(len(transport.calls), 1)

    def test_retry_post_config_epoch_retry_and_selection_changes_never_dispatch(self):
        for field in ('epoch', 'retry', 'selection_id', 'status'):
            run, transport = self.retry_fixture()
            state = copy.deepcopy(transport.current)
            if field == 'epoch':
                state['epoch'] += 1
            elif field == 'retry':
                state['retry'] -= 1
            elif field == 'selection_id':
                state['character_selection'][field] += 1
            else:
                state['character_selection'][field] = 'submitted'
            transport.after_config = state
            with self.subTest(field=field):
                self.assert_refused(run, transport)

    def test_retry_never_adopts_captured_selection_or_nonlogin_budget(self):
        for field, value in [('owned', False), ('identity', {'epoch': 21, 'selection_id': 1}),
                             ('baseline', {}), ('close_observation', (21, 21, 0))]:
            run, transport = self.retry_fixture()
            setattr(run, field, value)
            with self.subTest(field=field):
                self.assert_refused(run, transport)
        for path in ('/api/characters/select', '/api/pets/move', '/api/npc/starter-reward'):
            run, transport = self.retry_fixture()
            run.report['requests'].append(dict(method='POST', path=path))
            self.assert_refused(run, transport)

    def test_once_cancel_persists_budget_and_does_not_claim_reentry_success(self):
        run, transport = self.retry_fixture()
        run.cleanup()
        self.assertEqual(transport.posts, [('POST', p.ORIGIN+'/api/characters/cancel',
                                          dict(epoch=24, selection_id=7))])
        self.assertEqual(run.report['status'], 'failed')
        self.assertTrue(run.report['ended_offline'])
        self.assertEqual(run.report['retry_cleanup_close']['retry'], 3)
        self.assertEqual(run.closed_epoch, 25)
        self.assertFalse(run.owned)
        self.assertNotIn('synthetic-only-token', json.dumps(run.report))
        with self.assertRaises(Exception):
            run.cleanup()
        self.assertEqual(len(transport.posts), 1)

    def test_uncertain_dispatch_not_resent_and_later_close_observed_only(self):
        run, transport = self.retry_fixture()
        transport.raise_post = True
        with self.assertRaises(TimeoutError):
            run.cleanup()
        self.assertIn('close', run.budget.used)
        with self.assertRaises(Exception):
            run.cleanup()
        self.assertEqual(len(transport.posts), 1)
        transport.current = copy.deepcopy(REPORTS[p.CANCEL]['after'])
        calls_before = len(transport.calls)
        run.cleanup()
        self.assertEqual(len(transport.calls), calls_before)
        self.assertEqual(run.report['status'], 'failed')
        self.assertTrue(run.report['ended_offline'])

    def test_report_save_failure_before_dispatch_consumes_close_without_post(self):
        run, transport = self.retry_fixture()
        original = run.save
        def fail_after_claim():
            original()
            if 'close' in run.budget.used:
                raise OSError('synthetic evidence write failed')
        run.save = fail_after_claim
        with self.assertRaises(OSError):
            run.cleanup()
        self.assertEqual(transport.posts, [])
        self.assertIn('close', run.budget.used)
        with self.assertRaises(Exception):
            run.cleanup()
        self.assertEqual(transport.posts, [])

    def test_offline_at_first_read_or_after_config_uses_no_cancel(self):
        for after_config in (False, True):
            run, transport = self.retry_fixture()
            if after_config:
                transport.after_config = copy.deepcopy(REPORTS[p.CANCEL]['after'])
            else:
                transport.current = copy.deepcopy(REPORTS[p.CANCEL]['after'])
            run.cleanup()
            self.assertEqual(transport.posts, [])
            self.assertEqual(len(transport.calls), int(after_config))
            self.assertEqual(run.report['status'], 'failed')
            self.assertTrue(run.report['ended_offline'])

    def test_wrong_post_response_close_is_not_marked_complete_or_retried(self):
        for key, value in [('retry', 2), ('epoch', 26), ('world', {}), ('character_selection', {})]:
            run, transport = self.retry_fixture()
            transport.after_post[key] = value
            with self.subTest(key=key), self.assertRaises(Exception):
                run.cleanup()
            self.assertFalse(run.report['ended_offline'])
            self.assertTrue(run.owned)
            self.assertEqual(len(transport.posts), 1)
            with self.assertRaises(Exception):
                run.cleanup()
            self.assertEqual(len(transport.posts), 1)


if __name__ == '__main__':
    unittest.main()
