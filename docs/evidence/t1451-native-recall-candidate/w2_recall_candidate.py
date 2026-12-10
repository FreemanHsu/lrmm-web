"""T1451 review candidate only: existing W2 composition under an explicit root shell.
No evidence files are generated here. Root must freeze real seven-file references
and review this source before invoking either explicit mode. Import has no actions.
"""
from pathlib import Path
from types import SimpleNamespace
from functools import partial
import datetime as dt
import hashlib
import importlib.util
import json
import subprocess
import sys

ROOT = Path('/Users/jun/Repos/lrmm-web')
SELF = 'var/t1451/w2_recall_candidate.py'
REFERENCE = ROOT / 'var/t1451/w2-evidence-reference.json'
COMPOSITION = 'var/t1441/recall_composition.py'
COMPOSITION_SHA = 'e95d64eb1647aae13ffcb91fd6c041a06b439f8a348651e0d15a37cda371384b'
PURPOSE = 'T1451 real new W1/A/B approved W2: three normal recalls, no other business'
KEYS = {'w1_report', 'w1_raw', 'w1_release', 'native_journal', 'native_plan', 'native_closure', 'native_release'}
BUDGET = dict(max_logins=1, max_business=3, max_seconds=180, max_moves=0, max_resync=0, max_economics=0)
OFFLINE_KEYS = ('mode', 'phase', 'epoch', 'entry_generation', 'retry', 'world', 'pending', 'transport', 'ready', 'connected', 'latest')


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def reference_shape(value):
    require(type(value) is dict and set(value) == {'owner', 'purpose', 'paths', 'pins'}, 'Exact root reference schema')
    require(value['owner'] == 'root' and value['purpose'] == PURPOSE, 'Explicit root W2 reference')
    require(type(value['paths']) is dict and set(value['paths']) == KEYS and type(value['pins']) is dict and set(value['pins']) == KEYS, 'Seven real evidence paths/pins')
    require(all(type(p) is str and Path(p).is_absolute() for p in value['paths'].values()), 'Absolute original evidence paths')
    require(all(type(h) is str and len(h) == 64 and all(c in '0123456789abcdef' for c in h) for h in value['pins'].values()), 'Exact SHA256 pins')
    return value


def lease_end(now, whole):
    require(now.utcoffset() == whole.utcoffset() == dt.timedelta(0) and now < whole, 'Unexpired UTC W1 window')
    return min(now + dt.timedelta(seconds=180), whole)


def main():
    require(sys.argv[1:] in (['--prepare'], ['--execute']), 'Explicit root mode only')
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(ROOT / 'tests/browser'), str(ROOT / 'gateway')]
    def load(name, path):
        spec = importlib.util.spec_from_file_location(name, ROOT / path)
        value = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(value)
        return value
    def digest(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    # Refuse absent future evidence before any attestation/browser/authentication.
    require(REFERENCE.is_file() and not REFERENCE.is_symlink() and 0 < REFERENCE.stat().st_size <= 16384, 'Actual root-pinned W1/A/B reference required')
    ref = reference_shape(json.loads(REFERENCE.read_text()))
    reference_sha = digest(REFERENCE)
    require(digest(ROOT / COMPOSITION) == COMPOSITION_SHA, 'Reviewed composition changed')
    composition = load('t1451_reviewed_composition', COMPOSITION)
    # This is the existing root module, never its main/prepare/execute function.
    base = load('t1451_existing_pet_envelope', 'var/t1411_web.py')
    from live_owned_session import source_hashes, ORIGIN
    proof = composition.evidence(ref['paths'], ref['pins'], now=base.cross.clock())
    cfg = SimpleNamespace(mode='recall_pets', start_slot=0, business=3, self_path=SELF,
        runtime=ROOT / 'var/t1451/w2-runtime01.json', lease=ROOT / 'var/t1451/w2-lease01-active.json',
        released=ROOT / 'var/t1451/w2-lease01.json', out=ROOT / 'var/t1451/w2-actual01')
    base.m.metadata = partial(load('t1451_metadata', base.META).metadata, max_bytes=16 * 1024 * 1024)
    # Do not mutate base.SELF/build/run_steps; compose clones their exact globals.
    def sources():
        extra = tuple(str(p.relative_to(ROOT)) for p in (ROOT / 'tests/browser').glob('*.py')) + (
            SELF, COMPOSITION, 'var/t1411_web.py', 'var/t1436/continuation.py', 'var/t1436/pins.json',
            str(REFERENCE.relative_to(ROOT)), base.ENVELOPE, base.META, base.loading.ENVELOPE,
            'var/t1082_observe_slot2.py', base.m.AUTH, base.m.FILTER, 'var/t1201_cross_entry.py',
            'var/t1413/asset_guard.py', 'var/t1416/stationarity_scope.py',
            'var/t1417/partial_assets_budget_bridge.py', 'var/t1414/analyze-budget.py',
            'var/t1414/duration-source.py', 'var/t1414/duration-source.json',
            'docs/tasks/T1438-native-three-active-continuation.md',
            *base.read(ROOT / 'var/t1436/pins.json'),
            *(str(p.relative_to(ROOT)) for p in proof['files'].values()))
        return tuple(sorted(set(extra))), source_hashes(extra)
    def attest(runtime):
        state = base.attest(runtime)
        prior = proof['report']['terminal_state']
        require(prior['phase'] == 'offline' and all(base.equal(state[k], prior[k]) for k in OFFLINE_KEYS), 'Real released W1 offline must remain unchanged')
        return state
    extra, source = sources()
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    if sys.argv[1:] == ['--prepare']:
        require(not any(p.exists() for p in (cfg.out, cfg.runtime, cfg.lease, cfg.released)), 'Unused root W2 phase only')
        runtime = base.read(base.DEPLOY)
        offline = attest(runtime)
        require(subprocess.call(['git', 'diff', '--quiet', runtime['source_commit'], head, '--', 'gateway', 'web'], cwd=ROOT) == 0, 'Loaded product changed')
        # Recheck real clock/evidence after read-only live attestation, not before only.
        proof = composition.evidence(ref['paths'], ref['pins'], now=base.cross.clock())
        now = dt.datetime.now(dt.timezone.utc)
        expires = lease_end(now, composition.h.utc(proof['boundary']['expires_at_utc']))
        require(digest(REFERENCE) == reference_sha and sources()[1] == source, 'Sources changed during prepare')
        runtime.update(offline_state=offline, attested_at_utc=now.isoformat(), driver_source_sha256=source,
            execution_source_commit=head, deployment_sha256=digest(base.DEPLOY),
            w2_reference_sha256=reference_sha, w2_evidence_pins=ref['pins'])
        base.put(cfg.runtime, runtime)
        base.put(cfg.lease, dict(owner='root', status='active', character='arlen1707', slot=0,
            phase='native_comparison', mode=cfg.mode, purpose=PURPOSE, **BUDGET,
            source_commit=head, wrapper_sha256=digest(ROOT / SELF), script_sha256=digest(ROOT / base.ENVELOPE),
            runtime_sha256=digest(cfg.runtime), issued_at_utc=now.isoformat(), expires_at_utc=expires.isoformat(),
            gateway_pid=runtime['gateway_pid'], before_offline_epoch=offline['epoch'], before_last_close=offline['transport']['last_close'],
            reference_sha256=reference_sha, evidence_pins=ref['pins'], expected_end='Three confirmed ordinary recalls then normal owned close; root audit required'))
        print(json.dumps(dict(status='prepared', game_POSTs=0, offline_epoch=offline['epoch'])))
        return 0
    runtime, lease = base.read(cfg.runtime), base.read(cfg.lease)
    now = dt.datetime.now(dt.timezone.utc)
    require(not cfg.out.exists() and not cfg.released.exists() and lease['owner'] == 'root' and lease['status'] == 'active'
        and type(lease['slot']) is int and lease['slot'] == 0 and lease['character'] == 'arlen1707'
        and lease['mode'] == cfg.mode and lease['phase'] == 'native_comparison' and lease['purpose'] == PURPOSE, 'Exact unused root W2 lease')
    require(all(type(lease[k]) is int and lease[k] == v for k, v in BUDGET.items())
        and type(lease['gateway_pid']) is int and type(runtime['gateway_pid']) is int and lease['gateway_pid'] == runtime['gateway_pid'], 'Exact W2 budget/process')
    require(lease['source_commit'] == runtime['execution_source_commit'] == head and runtime['driver_source_sha256'] == source
        and lease['wrapper_sha256'] == digest(ROOT / SELF) and lease['script_sha256'] == digest(ROOT / base.ENVELOPE)
        and lease['runtime_sha256'] == digest(cfg.runtime) and runtime['deployment_sha256'] == digest(base.DEPLOY), 'Frozen source/runtime/deployment')
    require(runtime['w2_reference_sha256'] == lease['reference_sha256'] == reference_sha
        and base.equal(runtime['w2_evidence_pins'], ref['pins']) and base.equal(lease['evidence_pins'], ref['pins']), 'Exact W1/A/B root reference')
    issued, expires = composition.h.utc(lease['issued_at_utc']), composition.h.utc(lease['expires_at_utc'])
    require(lease['issued_at_utc'] == runtime['attested_at_utc'] and 0 <= (now - issued).total_seconds() < 120
        and now < expires == lease_end(issued, composition.h.utc(proof['boundary']['expires_at_utc'])), 'Fresh finite W2 lease inside W1 900 seconds')
    offline = attest(runtime)
    require(all(base.equal(offline[k], runtime['offline_state'][k]) for k in OFFLINE_KEYS)
        and type(lease['before_offline_epoch']) is int and lease['before_offline_epoch'] == offline['epoch']
        and base.equal(lease['before_last_close'], offline['transport']['last_close']), 'Frozen offline binding')
    runtime_sha, lease_sha = digest(cfg.runtime), digest(cfg.lease)
    def source_guard():
        require(digest(REFERENCE) == reference_sha and digest(cfg.runtime) == runtime_sha and digest(cfg.lease) == lease_sha
            and digest(base.DEPLOY) == runtime['deployment_sha256'] and sources()[1] == source, 'Source/reference/runtime/active lease changed')
    bundle = composition.compose(base, runtime, lease, cfg, paths=ref['paths'], pins=ref['pins'], clock=base.cross.clock, source_guard=source_guard)
    raw = ROOT / 'var/transition-packets.ndjson'
    offset = base.m.complete_offset(raw)
    cfg.out.mkdir()
    clock = base.cross.clock()
    report = dict(tool='T1451', status='running', mode=cfg.mode, raw_offset=offset, actual_game_server=True,
        synthetic_events=False, clock_start=clock, observed_start_utc=clock['utc'], source_commit=head,
        gateway_pid_attested=runtime['gateway_pid'], ended_offline=False, normal_close_verified=False,
        reference_sha256=reference_sha, evidence_pins=ref['pins'])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        x = None
        try:
            x = bundle.Session(browser.new_page(viewport={'width': 1440, 'height': 1100}), cfg.out, report, extra_sources=extra)
            x.page.goto(ORIGIN, wait_until='domcontentloaded')
            x.page.wait_for_function('!!window.petUI')
            x.select_owned_character(0, 'arlen1707')
            bundle.run(x)
            report['status'] = 'observed_three_recalls_requires_root_review'
        except Exception as error:
            report.update(status='failed', failure=dict(type=type(error).__name__, message=str(error)[:500] if isinstance(error, AssertionError) else ''))
            if x is not None:
                try:
                    x.snapshot('root_failed_current')
                except Exception:
                    pass
        finally:
            try:
                if x is not None:
                    try:
                        x.close()
                    except Exception as error:
                        report.update(status='failed_cleanup', cleanup_error=dict(type=type(error).__name__, message=str(error)[:500] if isinstance(error, AssertionError) else ''))
                report['clock_end'] = base.cross.clock()
                report['observed_end_utc'] = report['clock_end']['utc']
                report['root_action_required'] = not report.get('normal_close_verified')
                def save():
                    (cfg.out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
                save()
                try:
                    end = base.m.complete_offset(raw)
                    require(offset <= end and end - offset <= 8 * 1024 * 1024, 'Bounded raw capture')
                    with raw.open('rb') as stream:
                        stream.seek(offset)
                        data = stream.read(end - offset)
                    (cfg.out / 'packets.ndjson').write_bytes(data)
                    report['raw_sha256'] = hashlib.sha256(data).hexdigest()
                except Exception as error:
                    report['raw_archive_error'] = type(error).__name__
                    if report['status'] == 'observed_three_recalls_requires_root_review':
                        report['status'] = 'failed_archive'
                try:
                    source_guard()
                    report['source_hashes_stable'] = True
                except Exception as error:
                    report['source_hashes_stable'] = False
                    report['source_audit_error'] = type(error).__name__
                try:
                    composition.h.pair(proof['w1']['clock_start'], report['clock_end'], 900)
                    composition.h.pair(report['clock_start'], report['clock_end'], 180)
                    require([q['path'] for q in report['requests']] == ['/api/login', '/api/characters/select', *(['/api/pets/recall'] * 3), '/api/logout']
                        and all(type(q.get('http_status')) is int and q['http_status'] == 200 for q in report['requests'])
                        and not report.get('errors'), 'Exact completed three-recall request chain')
                    report['completion_bounds_verified'] = True
                except Exception as error:
                    report['completion_bounds_verified'] = False
                    report['completion_check_error'] = type(error).__name__
                    if report['status'] == 'observed_three_recalls_requires_root_review':
                        report['status'] = 'failed_completion_bounds'
                save()
            finally:
                browser.close()
    print(json.dumps({k: report.get(k) for k in ('status', 'failure', 'normal_close_verified', 'ended_offline', 'source_hashes_stable')}))
    return 0 if report['status'] == 'observed_three_recalls_requires_root_review' and report['normal_close_verified'] and report['source_hashes_stable'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
