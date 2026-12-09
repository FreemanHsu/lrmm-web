"""Root-owned normal login/snapshot/optional resync/logout; no asset intentions.

Uses the shared exact-request guard, capture and normal close. Observation is
not an ACK, gameplay acceptance, or proof of persistence until root compares it.
"""
import argparse
import hashlib
import json
import subprocess
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, source_hashes
from test_pet_target_live import read_rows, ready

OWNED = {0:'arlen1707', 2:'1707120702'}
EXTRA = (__file__, 'tests/browser/test_pet_target_live.py')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true');parser.add_argument('--slot',type=int,choices=OWNED,required=True)
    parser.add_argument('--output',required=True);parser.add_argument('--gateway-pid',type=int,required=True)
    parser.add_argument('--resync',action='store_true');args=parser.parse_args()
    require(args.execute and args.gateway_pid>0,'Explicit root-owned execution required')
    out=(ROOT/args.output).resolve();require(out.parent==ROOT/'var' and not out.exists(),'Fresh direct var output required');out.mkdir()
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size
    report=dict(status='running',actual_game_server=True,synthetic_events=False,character_slot=args.slot,
                gateway_pid_attested=args.gateway_pid,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                limits=['No business action or new acknowledgement; compare actual state separately.'])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,report,extra_sources=EXTRA)
        try:
            x.page.goto(ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('!!window.worldPreview?.live')
            x.select_owned_character(args.slot,OWNED[args.slot]);s=x.wait(ready);x.snapshot('fresh_entry',s);x.shot('fresh-entry')
            if args.resync:
                epoch=s['epoch'];x.write('/api/resync',dict(epoch=epoch),lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
                s=x.wait(lambda s:ready(s) and s['epoch']>epoch,timeout=60);x.snapshot('recovered',s);x.shot('recovered')
            x.snapshot('final_assets');x.close();report['status']='observed_normal_entry_and_close'
        except Exception as error:
            report.update(status='failed',failure=dict(type=type(error).__name__,message=str(error)[:1200]if isinstance(error,AssertionError)else''))
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:
                if x.owned and report['requests'] and report['requests'][-1]['path']=='/api/logout':report['cleanup_error']='SentLogoutUnverifiedNoRetry'
                else:x.close()
            except Exception as error:report['cleanup_error']=type(error).__name__
            data=''.join(json.dumps(row,ensure_ascii=False)+'\n'for row in read_rows(raw,offset)).encode()
            (out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
            report['source_hashes_stable']=source_hashes(EXTRA)==x.source
            allowed={'/api/login','/api/characters/select','/api/resync','/api/logout'}
            report['zero_business_intents']=all(q['path']in allowed for q in report['requests'])
            x.save();browser.close()
    print(json.dumps({k:report.get(k)for k in ('status','failure','ended_offline','cleanup_error','zero_business_intents')}))
    return 0 if report['status']=='observed_normal_entry_and_close'and report.get('ended_offline')and report['source_hashes_stable']and not report.get('errors')and not report.get('cleanup_error')else 1

# T968 is explicitly opt-in; the original default/resync flow above is unchanged.
SPEED_END_POSTS = ('/api/login', '/api/characters/select', '/api/logout')
SPEED_END_EXTRA = EXTRA + ('tests/browser/test_self_effect_family_live.py',
    'tests/browser/owner_weaken_assets.py', 'tests/browser/test_fireball_live.py',
    'tests/browser/test_pet_heal_live.py', 'tests/unit/test_owner_speed_end_observer.py')


def speed_end_arguments(argv):
    parser = argparse.ArgumentParser(description='Root-only read-only owner28 natural45 end observation')
    parser.add_argument('--owner-speed-end', action='store_true')
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--slot', type=int, required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--gateway-pid', type=int, required=True)
    parser.add_argument('--resync', action='store_true')
    args = parser.parse_args(argv)
    require(args.owner_speed_end and args.execute and args.gateway_pid > 0,
            'Explicit root-owned speed-end execution required')
    require(args.slot == 0 and not args.resync, 'Speed-end requires slot0 without resync')
    out = (ROOT / args.output).resolve()
    require(out.parent == ROOT / 'var/t968' and not out.exists(), 'Fresh direct var/t968 output required')
    return args


def speed_end_http_budget(requests, *, final=False):
    paths = tuple(r['path'] for r in requests)
    require(len(paths) <= 3 and paths == SPEED_END_POSTS[:len(paths)]
            and (not final or paths == SPEED_END_POSTS), 'Unexpected speed-end HTTP order/count')


def speed_end_rows(raw, offset, epoch):
    # Never consider packets from before entry or from another connection.
    return [bytes.fromhex(r['data']) for r in read_rows(raw, offset) if r['epoch'] == epoch]


def speed_end_entry(state, rows):
    from test_self_effect_family_live import speed_scope, map_entry
    speed_scope(state)
    entries = [map_entry(p, 0) for p in rows if p and p[0] == 0x66]
    w = state['world']; owner = w['player']
    require(len(entries) == 1 and entries[0]['map'] == '003'
            and all(entries[0]['player'][k] == owner[k] for k in ('name', 'entity_id', 'type', 'cell'))
            and entries[0]['player']['effects'] == owner['effects'], 'Fresh actual owner66 differs')
    return dict(epoch=state['epoch'], raw66=[p.hex() for p in rows if p and p[0] == 0x66],
                active=dict(skill=28, effect=13) in w['skill_effects']['effects'])


def speed_end_proof(rows, actor):
    from test_self_effect_family_live import skill_effects
    proof = []
    for packet in rows:
        if not packet or packet[0] != 0x45: continue
        event = skill_effects(packet)
        if event['kind'] != 3 or event['entity'] != actor: continue
        require(event['action'] == 1 and event['effects'] == [dict(skill=28, effect=13)],
                'Unexpected current-owner45; no start/overwrite/other effect allowed')
        proof.append(packet.hex())
    return proof


def speed_end_state(initial, previous, state):
    from math import isfinite
    from test_self_effect_family_live import speed_scope, send_budget
    speed_scope(state)
    require(type(state['epoch']) is int and state['epoch'] == initial['epoch'], 'Speed-end epoch changed')
    require(all(type(s['bridge_ms']) in (int, float) and isfinite(s['bridge_ms']) for s in (initial, previous, state))
            and initial['bridge_ms'] <= previous['bridge_ms'] <= state['bridge_ms'], 'Observation clock regressed')
    w = state['world']; before = initial['world']
    require(all(w['player'][k] == before['player'][k] for k in ('entity_id', 'name', 'type', 'cell')),
            'Owner moved/rebound')
    require({m['slot']: (m['cell'], m.get('generation')) for m in state['latest']}
            == {m['slot']: (m['cell'], m.get('generation')) for m in initial['latest']}
            and {k: p['generation'] for k, p in w['pets'].items()}
            == {k: p['generation'] for k, p in before['pets'].items()}, 'Party moved/rebound')
    require(w['combat'] == before['combat'], 'Combat changed during read-only observation')
    require(w.get('skill_operation') == before.get('skill_operation'), 'Skill operation changed')
    send_budget({}, state, recovered=True)
    send_budget(previous['packet_counts'], state)


def speed_end_record(x, label, state, previous_label=None):
    # Save the complete state BEFORE any assertion; retain the asset projection
    # without normalizing vitals or claiming protected assets/persistence passed.
    if label == 'fresh_entry':
        x.snapshot(label, state)
    else:
        # Long idle observations must not rewrite every earlier full world on
        # each one-second poll. Each full preimage stays independently readable.
        import gzip
        data = gzip.compress(json.dumps(state, ensure_ascii=False, indent=2).encode(), mtime=0)
        name = label + '-state.json.gz'
        (x.out / name).write_bytes(data)
        x.report.setdefault('observations', []).append(dict(step=label, state_gzip=name,
            sha256=hashlib.sha256(data).hexdigest(), previous_step=previous_label))
        x.save()
    from test_self_effect_family_live import speed_scope
    speed_scope(state)
    from owner_weaken_assets import _assets
    record = dict(step=label, previous_step=previous_label, fresh_preimage='fresh_entry',
                  assets=_assets(state['world']), requires_root_review=['full_protected_assets', 'owner_and_pet_vitals'],
                  pet_hpmp_persistence='unverified')
    (x.out / (label + '-assets.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')


def observe_speed_end(x, raw, offset, initial, *, clock=None):
    import time
    from copy import deepcopy
    clock = clock or time.monotonic
    start = clock(); previous = deepcopy(initial); label = 'fresh_entry'; index = 0
    while True:
        # One read-only observation per second. No local effect expiry/retry.
        remaining = 600 - (clock() - start)
        if remaining <= 0: return 'unobserved'
        x.page.wait_for_timeout(min(1000, remaining * 1000))
        state = x.state(); index += 1; current_label = 'observe_%03d' % index
        speed_end_record(x, current_label, state, label)
        require(not x.report['errors'], 'Browser/request guard failed')
        require(source_hashes(SPEED_END_EXTRA) == x.source, 'Source changed during observation')
        speed_end_http_budget(x.report['requests'])
        speed_end_state(initial, previous, state)
        rows = speed_end_rows(raw, offset, initial['epoch'])
        proof = speed_end_proof(rows, initial['world']['player']['entity_id'])
        effects = state['world']['skill_effects']
        active = dict(skill=28, effect=13) in effects['effects']
        require(active or proof, 'Effect disappeared without current raw45 end')
        expected = [r for r in initial['world']['skill_effects']['effects'] if active or r['effect'] != 13]
        require(effects['effects'] == expected, 'Unreviewed owner effect change')
        presentation = x.page.evaluate('() => ({available:!!window.ownerSpeedPresentation, current:!!window.ownerSpeedPresentation?.current})')
        x.report.setdefault('presentation_checks', []).append(dict(step=current_label, **presentation))
        require(presentation == dict(available=True, current=False), 'Unexpected/missing normal speed presentation')
        if proof and not active:
            require(13 in effects['known_absent'], 'Current full effect slot13 end missing')
            x.report['end_proof'] = dict(epoch=state['epoch'], entity=effects['entity'], raw45=proof, step=current_label)
            x.save(); return 'observed_natural_end'
        previous = deepcopy(state); label = current_label
        if clock() - start >= 600: return 'unobserved'


def speed_end_main(argv):
    args = speed_end_arguments(argv)
    out = (ROOT / args.output).resolve(); out.mkdir(parents=True)
    raw = ROOT / 'var/transition-packets.ndjson'
    require(raw.exists(), 'Non-authentication capture required')
    offset = raw.stat().st_size
    report = dict(status='running', actual_game_server=True, synthetic_events=False, character_slot=0,
        gateway_pid_attested=args.gateway_pid, capture_offset=offset, max_wait_seconds=600,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        limits=['Natural45 end does not establish exact480000ms: fresh remaining duration is unknown.',
                'Full protected assets and all owner/pet vitals require root review; pet HPMP persistence unverified.'])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        x = OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}), out, report, extra_sources=SPEED_END_EXTRA)
        try:
            x.page.goto(ORIGIN+'/', wait_until='domcontentloaded')
            x.page.wait_for_function('!!window.worldPreview?.live')
            x.select_owned_character(0, OWNED[0])
            # Existing normal selection is reused; readiness reads are one second apart.
            for attempt in range(41):
                s = x.state()
                if ready(s): break
                require(attempt < 40, 'Fresh complete entry timeout')
                x.page.wait_for_timeout(1000)
            speed_end_record(x, 'fresh_entry', s)
            speed_end_state(s, s, s)
            speed_end_http_budget(report['requests'])
            require(source_hashes(SPEED_END_EXTRA) == x.source and not report['errors'], 'Entry source/guard changed')
            report['entry_proof'] = speed_end_entry(s, speed_end_rows(raw, offset, s['epoch']))
            presentation = x.page.evaluate('() => ({available:!!window.ownerSpeedPresentation, current:!!window.ownerSpeedPresentation?.current})')
            report['presentation_checks'] = [dict(step='fresh_entry', **presentation)]
            require(presentation == dict(available=True, current=False), 'Entry replayed/missing speed presentation')
            x.shot('fresh-entry')
            report['status'] = (observe_speed_end(x, raw, offset, s) if report['entry_proof']['active'] else 'not_observable')
            x.shot('final-observation')
            x.close()
            speed_end_http_budget(report['requests'], final=True)
        except Exception as error:
            report.update(status='failed', failure=dict(type=type(error).__name__,
                message=str(error)[:1200] if isinstance(error, AssertionError) else ''))
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try:
                if x.owned and report['requests'] and report['requests'][-1]['path'] == '/api/logout':
                    report['cleanup_error'] = 'SentLogoutUnverifiedNoRetry'
                else: x.close()
            except Exception as error: report['cleanup_error'] = type(error).__name__
            try:
                require(raw.exists() and raw.stat().st_size >= offset, 'Capture missing/truncated')
                with raw.open('rb') as f: f.seek(offset); data = f.read()
                (out/'packets.ndjson').write_bytes(data)
                report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            except Exception as error: report['capture_error'] = type(error).__name__
            report['source_hashes_stable'] = source_hashes(SPEED_END_EXTRA) == x.source
            report['zero_business_intents'] = all(r['path'] in SPEED_END_POSTS for r in report['requests'])
            x.save(); browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error','zero_business_intents')}))
    return 0 if (report['status'] in ('observed_natural_end','not_observable','unobserved')
        and report.get('ended_offline') and report['source_hashes_stable'] and not report.get('errors')
        and not report.get('cleanup_error') and not report.get('capture_error')) else 1


if __name__=='__main__':
    import sys
    raise SystemExit(speed_end_main(sys.argv[1:]) if '--owner-speed-end' in sys.argv else main())
