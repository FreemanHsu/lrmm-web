"""T142 opt-in passive owner-pet Chrome acceptance; inert on import.

Only root holding the exclusive game lease may run main. No game action other
than two normal logins/logouts. No SQL, credentials, synthetic events or faults.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = 'http://127.0.0.1:18800'
READ_API = {'/api/config', '/api/state', '/api/events'}
SESSION_API = {'/api/login', '/api/logout'}
ITEM_FIELDS = ('slot', 'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')
PET_FIELDS = ('storage', 'slot', 'resource', 'name', 'budget', 'sex', 'variant', 'record91',
              'stats', 'hp', 'max_hp', 'synergy', 'equipment_slots', 'equipment_items',
              'equipment_durations', 'status', 'generation', 'projection_revision',
              'provenance', 'stats_current')
MOTION_FIELDS = ('slot', 'generation', 'motion_revision', 'cell', 'target', 'position_valid',
                 'position_source', 'position_requires_resync')


class HarnessFailure(AssertionError):
    """Only fixed, harness-authored diagnostics may be persisted."""


def require(value, message):
    if not value:
        raise HarnessFailure(message)


def safe_error(error):
    # Never include arbitrary exception/HTTP/body/URL text in evidence or stdout.
    return {'type': type(error).__name__, **({'message': str(error)} if type(error) is HarnessFailure else {})}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def hashes():
    paths = set(ROOT.glob('gateway/*.py')) | set(ROOT.glob('web/*.js')) | {
        ROOT / 'web/index.html', Path(__file__).resolve()}
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def fresh_output(value):
    out, var = (ROOT / value).resolve(), (ROOT / 'var').resolve()
    require(out != var and out.is_relative_to(var) and not out.exists(),
            'Output must be a fresh child of repository var')
    return out


def static_paths():
    web = (ROOT / 'web').resolve()
    return {'/', '/favicon.ico'} | {'/' + p.relative_to(web).as_posix() for p in web.rglob('*')
                   if p.is_file() and p.resolve().is_relative_to(web)
                   and p.suffix in {'.html', '.js', '.css', '.json', '.png', '.jpg', '.webp', '.ico'}}


def permitted_request(method, url, static, stage, owned, body=None):
    """Strict URL/method/body gate. POST evidence records PATH ONLY, never body."""
    try:
        parsed = urlsplit(url)
        if parsed.scheme != 'http' or parsed.netloc != '127.0.0.1:18800' or parsed.query or parsed.fragment:
            return False
        path = parsed.path
        if method == 'GET':
            return path in READ_API or path in static and not path.startswith('/api')
        if method != 'POST' or type(body) is not dict or body != {}:
            return False
        return (path == '/api/login' and stage in ('login_first', 'login_second') and not owned or
                path == '/api/logout' and stage in ('logout_first', 'logout_final', 'cleanup') and owned)
    except (ValueError, TypeError):
        return False


def is_offline(state):
    return (state.get('mode') == 'standalone' and state.get('phase') == 'offline'
            and state.get('connected') is False and state.get('ready') is False
            and type(state.get('epoch')) is int)


def audit_packets(counts, online=False):
    require(type(counts) is dict, 'Packet counters missing')
    zone = {}
    for key, count in counts.items():
        require(type(key) is str and type(count) is int and count >= 0, 'Invalid packet counter')
        if key.startswith('zone:'):
            require(re.fullmatch(r'zone:(send|receive):(None|\d+)', key), 'Invalid zone counter key')
            zone[key] = count
            if key.startswith('zone:send:'):
                require(not count or key.rsplit(':', 1)[1] in {'None', '100', '105'},
                        'Unexpected zone send: passive entry/heartbeat only')
    if online:
        require(zone.get('zone:send:100') == 1 and zone.get('zone:send:105') == 1,
                'Exactly one entry64 and ready69 required in this session')
    return zone


def public_state(state):
    """Whitelist non-authentication fields; never persist /api/config or raw state."""
    row = {key: state.get(key) for key in ('mode', 'phase', 'epoch', 'ready', 'connected', 'retry')}
    row['packet_counts'] = {key: value for key, value in state.get('packet_counts', {}).items()
                            if re.fullmatch(r'zone:(send|receive):(None|\d+)', key)}
    world = state.get('world')
    if world:
        row.update(pet_roster_revision=world.get('pet_roster_revision'),
                   pets_snapshot_complete=world.get('pets_snapshot_complete'),
                   skills_snapshot_complete=world.get('skills_snapshot_complete'),
                   gold=world['player']['gold'], map=world['map'], cell=world['player']['cell'],
                   pets={}, inventory={})
        for key, pet in world['pets'].items():
            value = {field: copy.deepcopy(pet[field]) for field in PET_FIELDS if field in pet}
            origin = pet.get('origin', {})
            value['origin'] = {field: origin.get(field) for field in ('storage', 'slot', 'raw_hash')}
            # Validate received origin bytes, but do not persist opaque record bytes.
            raw = bytes.fromhex(origin.get('record_hex', ''))
            require(len(raw) == 120 and hashlib.sha256(raw).hexdigest() == origin.get('raw_hash')
                    and list(raw[:2]) == [origin.get('storage'), origin.get('slot')]
                    and int.from_bytes(raw[2:4], 'little') == pet['resource'], 'Invalid pet origin')
            require(type(origin.get('storage')) is int and origin['storage'] in (0, 1)
                    and type(origin.get('slot')) is int
                    and 0 <= origin['slot'] < (3 if origin['storage'] == 0 else 20), 'Invalid origin address')
            row['pets'][key] = value
        for section in ('pocket', 'equipment'):
            row['inventory'][section] = {
                key: {field: copy.deepcopy(item[field]) for field in ITEM_FIELDS}
                for key, item in world['inventory'][section].items()}
        row['latest'] = [{key: copy.deepcopy(actor[key]) for key in MOTION_FIELDS if key in actor}
                         for actor in state['latest']]
        row['asset_sha256'] = digest(stable_assets(row))
    return row


def stable_assets(row):
    pets = copy.deepcopy(row['pets'])
    for pet in pets.values():
        for key in ('origin', 'generation', 'projection_revision', 'provenance', 'stats_current',
                    'hp', 'equipment_durations', 'status'):
            pet.pop(key, None)
        pet['stats'] = [v for i, v in enumerate(pet['stats']) if i not in (10, 11)]
    inventory = copy.deepcopy(row['inventory'])
    for records in inventory.values():
        for item in records.values():
            item.pop('duration')
    return {'pets': pets, 'inventory': inventory, 'gold': row['gold']}


def validate_online(row, expected_epoch):
    require(row['mode'] == 'standalone' and row['phase'] == 'online' and row['ready'] is True
            and row['connected'] is True and row['epoch'] == expected_epoch, 'Unexpected session/epoch')
    require(row['pets_snapshot_complete'] is True and row['skills_snapshot_complete'] is True,
            'Incomplete entry snapshot')
    require(type(row['pet_roster_revision']) is int and row['pet_roster_revision'] >= 8
            and len(row['pets']) == 8, 'Expected eight lifecycle pets')
    generations, active = set(), {}
    for key, pet in row['pets'].items():
        require(type(pet['storage']) is int and pet['storage'] in (0, 1)
                and type(pet['slot']) is int and 0 <= pet['slot'] < (3 if pet['storage'] == 0 else 20)
                and key == f"{pet['storage']}:{pet['slot']}", 'Invalid pet address')
        require(type(pet['generation']) is int and pet['generation'] > 0
                and pet['generation'] not in generations, 'Invalid lifecycle generation')
        generations.add(pet['generation'])
        require(type(pet['projection_revision']) is int and pet['projection_revision'] >= 0
                and type(pet['stats_current']) is bool
                and pet['provenance'] in ('packet', 'conversion', 'stats', 'stat_delta', 'state'), 'Invalid projection')
        if pet['storage'] == 0:
            active[pet['slot'] + 1] = pet['generation']
    actual = {}
    for motion in row['latest']:
        require(type(motion['slot']) is int and motion['slot'] not in actual, 'Duplicate motion slot')
        actual[motion['slot']] = motion['generation']
    require(actual == {0: 0, **active}, 'Latest must exactly match actual active slots/generations')
    audit_packets(row['packet_counts'], online=True)


def validate_presentation(row, view):
    require(view['epoch'] == row['epoch'] and view['ready'] is True
            and view['revision'] == row['pet_roster_revision'], 'Page lifecycle baseline differs')
    expected = {str(m['slot']): m['generation'] for m in row['latest']}
    for name in ('motion', 'sim'):
        actors = view[name]
        require(len(actors) == len(expected) and
                {str(a['slot']): a['generation'] for a in actors} == expected,
                'Page actor slots/generations differ')
    require(view['pets'] == {key: {'generation': pet['generation'], 'resource': pet['resource']}
                             for key, pet in row['pets'].items()}, 'Page roster differs')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError('Redirect prohibited')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--allow-login-readonly', action='store_true')
    parser.add_argument('--loaded-source-digest')
    parser.add_argument('--output')
    parser.add_argument('--print-source-digest', action='store_true')
    args = parser.parse_args(argv)
    source = hashes()
    if args.print_source_digest:
        if args.exclusive_root_lease or args.allow_login_readonly or args.loaded_source_digest or args.output:
            parser.error('Digest mode is offline and cannot be combined with execution flags')
        print(digest(source))
        return 0
    if not (args.exclusive_root_lease and args.allow_login_readonly and args.output
            and args.loaded_source_digest == digest(source)):
        parser.error('Explicit lease, passive-login permission, fresh output and loaded-source digest required')
    out = fresh_output(args.output)
    out.mkdir(parents=True, exist_ok=False)
    report = dict(tool='T142', status='running', actual_game_server=True, synthetic_events=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), source_sha256_start=source,
                  source_digest=digest(source), exclusive_root_lease_attested=True,
                  loaded_source_attested_by_root=True, ended_offline=False, steps=[], requests=[],
                  responses=[], screenshots=[], errors=[], session_audits=[],
                  limits=['Disk hashes do not prove which source the gateway loaded; root attests this.',
                          'Normal relogin compares public slots/resources/counts/gold, not SQL or serials.',
                          'HP/MP, status, item/equipment durations and origin hashes are observed separately; '
                          'natural changes are not interpreted as an intentional management operation.',
                          'No movement, attacks, pet management, economic request or fault injection.',
                          'SSE GET/200 and real hydration are checked; no dynamic pet mutation is induced.'])
    stage, owned, epoch, retry = 'preflight', False, None, None
    baseline = None
    browser = page = playwright = None
    static = static_paths()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    def state():
        # First network action is exactly this read-only, nonredirecting loopback GET.
        with opener.open(ORIGIN + '/api/state', timeout=5) as response:
            return json.load(response)

    def record(label, online=False):
        current = state()
        row = public_state(current)
        row['step'] = label
        row['observed_utc'] = datetime.now(timezone.utc).isoformat()
        report['steps'].append(row)
        save()  # Preserve actual assets/counters before assertions can fail.
        if online:
            validate_online(row, epoch)
            require(row['retry'] == retry, 'Unexpected authentication retry')
            if baseline is not None:
                require(stable_assets(row) == baseline, 'Protected public assets changed at checkpoint')
        return row

    def ready():
        page.wait_for_function('worldPreview.live.ready && gameplay.world?.pets_snapshot_complete && '
                               'gameplay.world?.skills_snapshot_complete', timeout=45000)

    def presentation(row, label):
        view = page.evaluate('''() => ({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,
          revision:worldPreview.live.ownerRevision,
          motion:[...worldPreview.live.motion.values()].map(a=>({slot:a.slot,generation:a.generation})),
          sim:[worldPreview.sim.player,...worldPreview.sim.pets].map(a=>({slot:a.serverSlot,generation:a.generation})),
          pets:Object.fromEntries(Object.entries(gameplay.world.pets).map(([k,p])=>[k,{generation:p.generation,resource:p.resource}]))})''')
        report.setdefault('presentations', []).append({'step': label, **view})
        validate_presentation(row, view)
        details = []
        for key, pet in sorted(row['pets'].items()):
            if pet['storage'] != 1:
                continue
            button = page.locator(f'#pet-pocket-grid button[data-slot="{pet["slot"]}"]')
            button.click()  # Read-only local UI; never a game intent.
            observed = page.evaluate('''() => {const p=gameplay.world.pets[gameplay.selectedPet];
              return {key:gameplay.selectedPet,resource:p.resource,hp:p.hp,max_hp:p.max_hp,
              text:document.querySelector('#pet-detail').textContent}}''')
            require(observed['key'] == key and observed['resource'] == pet['resource']
                    and f"HP {observed['hp']}/{observed['max_hp']}" in observed['text'], 'Pet detail DOM mismatch')
            details.append(observed)
        require(details, 'No real pocket detail available')
        report.setdefault('details', []).append({'step': label, 'pets': details})
        name = label + '-pet-panel.png'
        page.locator('#pet-detail').locator('..').screenshot(path=str(out / name))
        report['screenshots'].append(name)  # Crop to public pets only; no config/status/auth.
        save()

    def normal_logout(label):
        nonlocal stage, owned
        before = record('before_' + label, online=True)
        stage = label
        page.evaluate("document.getElementById('live-disconnect').onclick()")
        ended = record(label)
        require(is_offline(ended), 'Normal logout did not confirm offline')
        audit_packets(ended['packet_counts'], online=True)
        require(ended['packet_counts'] == before['packet_counts'] or
                all(ended['packet_counts'].get(k, 0) >= v for k, v in before['packet_counts'].items()),
                'Packet audit lost counters at logout')
        report['session_audits'].append({'epoch': epoch, 'packet_counts': ended['packet_counts'],
                                        'unexpected_game_sends': 0})
        owned = False
        report['ended_offline'] = True
        return ended

    try:
        report['commit_start'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        before = record('offline_before')
        require(is_offline(before), 'Existing session: refuse takeover')
        report['ended_offline'] = True
        retry = before['retry']
        epoch = before['epoch'] + 1
        from playwright.sync_api import sync_playwright
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(
            executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
            headless=True, args=['--disable-background-networking'])
        context = browser.new_context(viewport={'width': 1440, 'height': 1100}, service_workers='block')
        report['browser'] = {'version': browser.version, 'channel': 'actual Chrome executable'}

        def guard(route):
            nonlocal owned
            request = route.request
            try:
                body = request.post_data_json if request.method == 'POST' else None
                valid = permitted_request(request.method, request.url, static, stage, owned, body)
                path = urlsplit(request.url).path
                if valid and request.method == 'POST':
                    if path == '/api/login':
                        # Recheck immediately before forwarding each login, not merely before Chrome starts.
                        current = state()
                        valid = is_offline(current) and current['epoch'] + 1 == epoch and hashes() == source
                        valid = valid and not any(r['stage'] == stage and r['path'] == path for r in report['requests'])
                    if valid:
                        if path == '/api/login':
                            owned = True  # Cleanup even when HTTP/entry fails after dispatch.
                            report['ended_offline'] = False
                        report['requests'].append({'method': 'POST', 'path': path, 'stage': stage})
                        save()
                elif valid and path in READ_API:
                    report['requests'].append({'method': 'GET', 'path': path, 'stage': stage})
                if valid:
                    route.continue_()
                    return
            except Exception:
                pass
            report['errors'].append({'source': 'blocked_request', 'stage': stage})
            route.abort()

        def response(received):
            path = urlsplit(received.url).path
            if path in READ_API | SESSION_API:
                report['responses'].append({'path': path, 'status': received.status, 'stage': stage})
            if received.status >= 400 and path != '/favicon.ico':
                report['errors'].append({'source': 'http_status', 'status': received.status, 'stage': stage})

        context.route('**/*', guard)
        context.route_web_socket('**/*', lambda ws: (report['errors'].append({'source': 'blocked_websocket'}), ws.close()))
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda error: report['errors'].append({'source': 'pageerror', **safe_error(error)}))
        page.on('response', response)
        page.goto(ORIGIN + '/')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay')
        stage = 'login_first'
        page.locator('#live-connect').click()
        ready()
        first = record('first_live', online=True)
        baseline = stable_assets(first)
        presentation(first, 'first_live')
        stage = 'reload_refresh'
        page.reload()
        page.wait_for_function('!!window.worldPreview && !!window.gameplay')
        # A fresh page lacks the CSRF token needed for its eventual normal logout.
        # Obtain it via normal config GET, retain only in live memory, NEVER log it.
        page.evaluate('''async()=>{const live=worldPreview.live,config=await live.get('/api/config');
          live.token=config.token;live.mode=config.mode;live.refresh()}''')
        ready()
        restored = record('reload_refresh_same_epoch', online=True)
        require(stable_assets(restored) == stable_assets(first), 'Reload public assets changed')
        require({k: p['generation'] for k, p in restored['pets'].items()} ==
                {k: p['generation'] for k, p in first['pets'].items()}, 'Reload changed lifecycle generations')
        presentation(restored, 'reload_refresh')
        offline = normal_logout('logout_first')
        epoch = offline['epoch'] + 1
        stage = 'login_second'
        page.locator('#live-connect').click()
        ready()
        second = record('second_live', online=True)
        require(stable_assets(second) == stable_assets(first), 'Relogin changed protected public assets')
        require(second['map'] == first['map'] and second['cell'] == first['cell'], 'Passive player location changed')
        presentation(second, 'second_live')
        normal_logout('logout_final')
        posts = [r['path'] for r in report['requests'] if r['method'] == 'POST']
        require(posts == ['/api/login', '/api/logout', '/api/login', '/api/logout'], 'Unexpected login/logout sequence')
        for expected_stage in ('login_first', 'reload_refresh', 'login_second'):
            require(any(r['stage'] == expected_stage and r['path'] == '/api/events' and r['method'] == 'GET'
                        for r in report['requests']) and
                    any(r['stage'] == expected_stage and r['path'] == '/api/events' and r['status'] == 200
                        for r in report['responses']), 'Actual page SSE GET/200 missing')
        require(not report['errors'], 'Browser/request errors recorded')
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error=safe_error(error))
    finally:
        if owned:
            stage = 'cleanup'
            try:
                record('failure_before_cleanup')
            except Exception as error:
                report['cleanup_snapshot_error'] = safe_error(error)
            try:
                # Independent of browser availability; only after THIS script forwarded login.
                # Fixed loopback, proxies/redirects disabled; no retry of login/game operations.
                with opener.open(ORIGIN + '/api/config', timeout=5) as response_:
                    token = json.load(response_)['token']
                request = urllib.request.Request(ORIGIN + '/api/logout', data=b'{}', method='POST',
                    headers={'Content-Type': 'application/json', 'X-Bridge-Token': token})
                report['requests'].append({'method': 'POST', 'path': '/api/logout', 'stage': stage})
                save()
                with opener.open(request, timeout=15) as response_:
                    response_.read()
                token = request = None
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    if is_offline(state()):
                        owned = False
                        report['ended_offline'] = True
                        break
                    time.sleep(.1)
                record('failure_after_cleanup')
                require(not owned, 'Cleanup offline proof missing')
            except Exception as error:
                report['cleanup_error'] = safe_error(error)
        for obj, method in ((browser, 'close'), (playwright, 'stop')):
            if obj:
                try:
                    getattr(obj, method)()
                except Exception as error:
                    report['errors'].append({'source': 'browser_cleanup', **safe_error(error)})
        try:
            report['source_sha256_end'] = hashes()
            report['commit_end'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
            report['source_hashes_stable'] = source == report['source_sha256_end'] and report['commit_start'] == report['commit_end']
        except Exception as error:
            report['source_hashes_stable'] = False
            report['source_collection_error'] = safe_error(error)
        if not report['source_hashes_stable'] or not report['ended_offline'] or report['errors']:
            report['status'] = 'failed'
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        save()
        print(json.dumps({key: report.get(key) for key in
                          ('status', 'failed_stage', 'error', 'ended_offline', 'source_hashes_stable')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
