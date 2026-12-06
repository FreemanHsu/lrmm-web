"""T186 root-only single real creation, then manual read-only Manager02 login.

INERT ON IMPORT. No06/Zone, SQL, automatic resend or journal mutation. Only root
may execute after reviewing this tool and a fresh T167 slot-empty observation.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import time
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
PREPARE = Path(__file__).with_name('test_character_creation_prepare_live.py')
_spec = importlib.util.spec_from_file_location('t186_prepare', PREPARE)
prepare = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prepare)
selection, helper = prepare.selection, prepare.helper
require, digest, safe_error = helper.require, helper.digest, helper.safe_error
ORIGIN, TARGET = selection.ORIGIN, selection.TARGET
NEW = dict(slot=1, name='1707120701', type=0, level=1)
ATTRIBUTES = dict(str=6, dex=5, aim=5, luck=5)
READ_API = {'/api/config', '/api/state', '/api/events'}
POST_API = {'/api/login', '/api/characters/templates', '/api/characters/create', '/api/characters/cancel', '/api/logout'}
JOURNAL = ROOT / 'var/character-creation-journal.json'
JOURNAL_FIELDS = {'epoch', 'selection_id', 'request_id', 'slot', 'type', 'head', 'name', 'status', 'listed', 'phase', 'sent', 'active'}
TABLES = (('u_hero', 'id_idx', 'hero_order'), ('u_guildmember', 'HeroIdx', 'HeroOrder'),
          ('u_item', 'id_idx', 'hero_order'), ('u_hench_1', 'id_idx', 'hero_order'),
          ('u_hero_quest', 'id_idx', 'hero_order'), ('u_HeroSkill', 'heroIndex', 'heroSocketNum'))
PREFLIGHT_FIELDS = {'tool', 'status', 'read_only', 'uid', 'slot', 'slot_empty', 'creation_authorized',
    'exclusive_root_lease_attested', 'lock_acquired', 'source_sha256_start', 'source_digest',
    'historical_character_list', 'table_query', 'schema_query', 'queries', 'limits', 'console_logged_out',
    'observed_start_utc', 'observed_end_utc', 'inspection_stage', 'offline_before', 'schema_step',
    'base_tables', 'offline_before_columns', 'schema', 'offline_before_counts', 'offline_after', 'counts', 'source_sha256_end'}


def hashes():
    # Every imported helper and runtime API source is included, never config/var.
    paths = set(ROOT.glob('gateway/*.py')) | set(ROOT.glob('web/*.js')) | set(ROOT.glob('web/*.css')) | {
        ROOT / 'web/index.html', Path(__file__).resolve(), PREPARE, prepare.SELECTION_HELPER,
        selection.HELPER, ROOT / 'tools/check_creation_slot.py', ROOT / 'tools/check_inventory_save.py'}
    for directory in ('character-creation', 'character-name-policy'):
        paths.update(p for p in (ROOT / 'web' / directory).rglob('*') if p.is_file())
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Source or HEAD changed')


def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'Duplicate JSON key')
        out[key] = value
    return out


def read_regular(path, maximum, missing=False):
    """Read without following any symlink; no lock or file creation side effects."""
    path = Path(os.path.abspath(path))
    directory = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parent.parts[1:]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = nxt
        try:
            fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        except FileNotFoundError:
            if missing:
                return None
            raise
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= maximum,
                    'Expected bounded independent regular file')
            raw = stream.read(maximum + 1)
        require(len(raw) <= maximum, 'File size bound exceeded')
        return raw
    finally:
        os.close(directory)


def journal_absent():
    require(read_regular(JOURNAL, 4096, missing=True) is None,
            'First creation requires absent journal; never delete or retry')


def creation_body(body, identity):
    if type(body) is not dict or set(body) != {'epoch', 'selection_id', 'slot', 'type', 'head', 'attributes', 'name', 'request_id'}:
        return False
    if not selection.cancel_body(identity):
        return False
    expected = dict(identity, slot=1, type=0, head=8569, attributes=ATTRIBUTES, name=NEW['name'])
    return (all(body.get(k) == v and type(body.get(k)) is type(v) for k, v in expected.items())
            and type(body['attributes']) is dict and set(body['attributes']) == set(ATTRIBUTES)
            and all(type(v) is int for v in body['attributes'].values())
            and type(body['request_id']) is str
            and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}', body['request_id'], re.I) is not None)


def permitted_request(method, url, static, stage, owned, body=None, identity=None):
    try:
        parsed = urlsplit(url)
        if parsed.scheme != 'http' or parsed.netloc != '127.0.0.1:18800' or '?' in url or '#' in url:
            return False
        path = parsed.path
        if method == 'GET':
            return path in READ_API or path in static and not path.startswith('/api')
        if method != 'POST' or type(body) is not dict:
            return False
        if path == '/api/login':
            return stage in ('login_first', 'login_second') and not owned and set(body) == {'select_character'} and body['select_character'] is True
        if not owned:
            return False
        if path == '/api/characters/templates':
            return stage == 'templates' and selection.cancel_body(body) and body == identity
        if path == '/api/characters/create':
            return stage == 'create' and creation_body(body, identity)
        if path == '/api/characters/cancel':
            return stage in ('cancel_first', 'cancel_second', 'cleanup') and selection.cancel_body(body) and body == identity
        return path == '/api/logout' and stage == 'cleanup' and body == {}
    except (ValueError, TypeError):
        return False


class Once:
    """Consume before dispatch, including network failure. Never retry uncertain POST."""
    def __init__(self):
        self.used = set()

    def claim(self, round_number, path):
        require(round_number in (1, 2) and path in POST_API, 'Unknown POST budget')
        require(not (round_number == 2 and path in ('/api/characters/templates', '/api/characters/create')),
                'Second round is read-only character listing')
        key = (round_number, 'close' if path in ('/api/logout', '/api/characters/cancel') else path)
        require(key not in self.used, 'Repeated POST prohibited, including uncertain delivery')
        self.used.add(key)


def validate_preflight(value, source, now, offline_epoch):
    require(type(value) is dict and set(value) == PREFLIGHT_FIELDS, 'Unexpected T167 report schema')
    require(value['tool'] == 'T167' and value['status'] == 'slot_empty' and value['read_only'] is True
            and type(value['uid']) is int and value['uid'] == 1 and type(value['slot']) is int and value['slot'] == 1
            and value['slot_empty'] is True and value['creation_authorized'] is False
            and value['exclusive_root_lease_attested'] is True and value['lock_acquired'] is False
            and value['console_logged_out'] is True and value['inspection_stage'] == 'complete'
            and value['schema_step'] == 'owner_columns', 'T167 did not complete fixed read-only empty-slot inspection')
    start, end = (datetime.fromisoformat(value[k]) for k in ('observed_start_utc', 'observed_end_utc'))
    require(start.tzinfo is not None and end.tzinfo is not None and 0 <= (now-end).total_seconds() <= 900
            and 0 <= (now-start).total_seconds() <= 900 and start <= end, 'T167 observation is stale or future-dated')
    expected_offline = dict(mode='standalone', phase='offline', connected=False, ready=False, epoch=offline_epoch)
    for key in ('offline_before', 'offline_before_columns', 'offline_before_counts', 'offline_after'):
        require(type(value[key]) is dict and set(value[key]) == set(expected_offline)
                and value[key] == expected_offline and type(value[key]['epoch']) is int,
                'T167 offline epoch differs; report has no retry evidence')
    counts = value['counts']
    require(type(counts) is dict and set(counts) == {t[0] for t in TABLES}
            and all(type(v) is int and v == 0 for v in counts.values()), 'Six exact zero counts required')
    require(type(value['base_tables']) is list and value['base_tables'] == sorted(counts), 'Six BASE TABLE identities required')
    rows = value['schema']
    require(type(rows) is list and len(rows) == 12, 'Twelve owner integer columns required')
    expected = {(table, col) for table, owner, slot in TABLES for col in (owner, slot)}
    seen, positions = set(), set()
    for row in rows:
        require(type(row) is dict and set(row) == {'table', 'column', 'type', 'ordinal'}, 'Unknown schema field')
        key, position = (row['table'], row['column']), (row['table'], row['ordinal'])
        require(key in expected and key not in seen and position not in positions
                and row['type'] in ('tinyint', 'smallint', 'mediumint', 'int', 'bigint')
                and type(row['ordinal']) is int and row['ordinal'] > 0, 'Invalid owner schema')
        seen.add(key)
        positions.add(position)
    queries = [f'SELECT {701+i},COUNT(*) FROM gamedata.{table} WHERE {owner}=1 AND {slot}=1;' for i, (table, owner, slot) in enumerate(TABLES)]
    table_query = ("SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_NAME) FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME IN (" + ','.join(f"'{t[0]}'" for t in TABLES) + ') LIMIT 7;')
    schema_query = ("SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',TABLE_NAME,'__',COLUMN_NAME,'__',DATA_TYPE) FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' AND (" + ' OR '.join(f"(BINARY TABLE_NAME='{table}' AND BINARY COLUMN_NAME IN ('{owner}','{slot}'))" for table, owner, slot in TABLES) + ') LIMIT 13;')
    require(value['queries'] == queries and value['table_query'] == table_query and value['schema_query'] == schema_query,
            'Only original bounded T167 query schema accepted')
    fingerprints = value['source_sha256_start']
    require(type(fingerprints) is dict and fingerprints == value['source_sha256_end']
            and value['source_digest'] == digest(fingerprints), 'T167 source stability missing')
    subset = {k: v for k, v in source.items() if k.startswith('gateway/') or k.startswith('web/') and (k.endswith('.js') or k == 'web/index.html')
              or k in ('tools/check_creation_slot.py', 'tools/check_inventory_save.py')}
    require(all(fingerprints.get(k) == v for k, v in subset.items()), 'T167 gateway/web/helper source differs')
    require(set(fingerprints) == set(subset) | {'docs/evidence/t158-character-selection-live-01/report.json'}
            and fingerprints['docs/evidence/t158-character-selection-live-01/report.json'] == '532bc3e7b9dc9f7988dff63dba37b002f3d76463b4ed3ce131bbc592267c9336',
            'Unexpected T167 fingerprint schema')
    require(value['historical_character_list'] == {'report':'docs/evidence/t158-character-selection-live-01/report.json',
            'sha256':'532bc3e7b9dc9f7988dff63dba37b002f3d76463b4ed3ce131bbc592267c9336',
            'historical_occupied_slots':[0], 'current_evidence':False}, 'Unexpected historical-reference schema')
    require(type(value['limits']) is list and len(value['limits']) == 6 and all(type(v) is str for v in value['limits']), 'Unexpected limits schema')
    return {'observed_start_utc': value['observed_start_utc'], 'observed_end_utc': value['observed_end_utc'],
            'offline_epoch': offline_epoch, 'counts': dict(counts), 'current_retry_source': 'T186 first GET and every round: strict zero; T167 has no retry field'}


def audit_packets(state, prepared=False, created=False):
    counts = selection.counters(state)
    for key, count in counts.items():
        if key.startswith('zone:'):
            require(count == 0, 'Zone traffic prohibited in both rounds')
        if key.startswith('manager:') and count:
            direction, opcode = key.split(':')[1:]
            require(opcode in ({'0', '2', '3', '5'} if direction == 'send' else {'0', '2', '3', '5', '7', '9'}), 'Unexpected Manager opcode')
    for direction in ('send', 'receive'):
        for opcode, expected in ((0, 1), (2, 2 if created else 1), (3, int(prepared)), (4, 0), (5, int(created)), (6, 0)):
            require(counts.get(f'manager:{direction}:{opcode}', 0) == expected, 'Manager opcode count differs')
    require(counts.get('manager:receive:7', 0) == 1 and counts.get('manager:receive:9', 0) <= 64,
            'Authentication07 or bounded09 count differs')
    return counts


def validate_lobby(state, epoch, original=None, prepared=False, created=False, relogin=False):
    require(selection.owned_context(state, epoch, 0) and state.get('phase') == 'selecting'
            and state.get('connected') is True and state.get('ready') is False
            and state.get('world') is None and state.get('latest') == [], 'Owned zero-retry lobby required; no World')
    lobby = state.get('character_selection')
    require(type(lobby) is dict and lobby.get('epoch') == epoch and lobby.get('status') == 'waiting'
            and type(lobby.get('selection_id')) is int and lobby['selection_id'] > 0, 'Current selection identity missing')
    rows = lobby.get('characters')
    require(type(rows) is list and len(rows) == (2 if created or relogin else 1), 'Unexpected occupied slots')
    require(all(type(row) is dict for row in rows), 'Invalid character row')
    projected = [{k: row.get(k) for k in ('slot', 'name', 'type', 'level')} for row in rows]
    require(projected == ([TARGET, NEW] if created or relogin else [TARGET])
            and all(type(row.get(k)) is int for row in rows for k in ('slot', 'type', 'level')),
            'Only protected slot0 and fixed slot1 permitted')
    require(set(rows[0]) == {'slot', 'name', 'type', 'level', 'stats', 'status', 'status_time', 'pets'}, 'Complete public old02 row required')
    require(original is None or digest(rows[0]) == digest(original), 'Protected full old02 public row changed')
    transport = state.get('transport', {})
    require(type(transport.get('manager_login_result')) is int and transport['manager_login_result'] in (1, 2)
            and type(transport.get('zone_connections')) is int and transport['zone_connections'] == 0, 'Authentication or zero-Zone evidence missing')
    audit_packets(state, prepared=prepared, created=created)
    if prepared and not created:
        prepare.templates(lobby.get('creation_templates'))
    else:
        require(lobby.get('creation_templates') is None, 'Unexpected cached templates in fresh lobby')
    if not created and not relogin:
        require(lobby.get('creation_operation') is None and lobby.get('creation_last_result') is None, 'First lobby already contains a creation intention')
    require(lobby.get('creation_previous') is None and lobby.get('creation_unavailable') is False, 'Creation unavailable or previous unknown')
    return {'epoch': epoch, 'selection_id': lobby['selection_id']}


def operation(value, request):
    require(type(value) is dict and set(value) == JOURNAL_FIELDS, 'Creation operation must use twelve-field whitelist')
    for key in ('epoch', 'selection_id', 'request_id', 'slot', 'type', 'head', 'name'):
        require(value[key] == request[key] and type(value[key]) is type(request[key]), 'Creation operation identity differs')
    require(value['status'] == 'created_unverified' and value['listed'] is True and value['sent'] is True
            and value['phase'] == 'completed' and type(value['active']) is bool, 'Creation not confirmed and listed; never retry')
    return {key: value[key] for key in sorted(JOURNAL_FIELDS)}


def verify_journal(request):
    raw = read_regular(JOURNAL, 4096)
    value = operation(json.loads(raw, object_pairs_hook=unique_pairs), request)
    return {'path': 'var/character-creation-journal.json', 'sha256': hashlib.sha256(raw).hexdigest(), 'record': value}


def safe_state(state):
    # Validate nothing by retaining raw values: reports contain only bounded fields.
    row = {k: state.get(k) for k in ('mode', 'phase', 'epoch', 'retry', 'connected', 'ready')}
    row['packet_counts'] = selection.counters(state)
    lobby = state.get('character_selection')
    row['selection_id'] = lobby.get('selection_id') if type(lobby) is dict else None
    row['world_empty'] = state.get('world') is None
    row['latest_count'] = len(state.get('latest', []))
    row['characters'] = []
    if type(lobby) is dict and type(lobby.get('characters')) is list:
        for item in lobby['characters']:
            if type(item) is dict and {k: item.get(k) for k in TARGET} in (TARGET, NEW):
                row['characters'].append({k: item[k] for k in TARGET})
    return row


def validate_closed(state, epoch):
    require(helper.is_offline(state) and state['epoch'] == epoch + 1 and type(state.get('retry')) is int and state['retry'] == 0,
            'Close did not produce expected zero-retry offline epoch')
    close = state.get('transport', {}).get('last_close')
    require(type(close) is dict and close.get('epoch') == epoch and close.get('complete') is True
            and type(close.get('roles')) is list and sorted(close['roles']) == ['login', 'manager'],
            'Matching complete login+Manager close required')
    return {k: close[k] for k in ('epoch', 'complete', 'roles')}


def cleanup_owned(opener, read_state, epoch, budget, round_number, record):
    current = read_state()
    if helper.is_offline(current):
        return validate_closed(current, epoch)
    require(selection.owned_context(current, epoch, 0), 'Cleanup withheld: unknown ownership')
    lobby = current.get('character_selection')
    identity = {k: lobby.get(k) for k in ('epoch', 'selection_id')} if type(lobby) is dict else None
    if selection.cancel_body(identity) and identity['epoch'] == epoch and lobby.get('status') == 'waiting':
        path, body = '/api/characters/cancel', identity
    else:
        path, body = '/api/logout', {}
    budget.claim(round_number, path)
    with opener.open(ORIGIN + '/api/config', timeout=5) as response:
        token = json.load(response)['token']
    latest = read_state()
    require(selection.owned_context(latest, epoch, 0), 'Cleanup withheld: context changed before dispatch')
    if identity is not None and path.endswith('/cancel'):
        require(all((latest.get('character_selection') or {}).get(k) == v for k, v in identity.items()), 'Cleanup selection changed')
    request = urllib.request.Request(ORIGIN + path, data=json.dumps(body).encode(), method='POST',
                                    headers={'Content-Type': 'application/json', 'X-Bridge-Token': token})
    record(path)
    with opener.open(request, timeout=15) as response:
        require(response.status == 200, 'Cleanup response failed')
        response.read(4096)
    return validate_closed(read_state(), epoch)


def parser():
    result = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    result.add_argument('--exclusive-root-lease', action='store_true')
    result.add_argument('--allow-single-test-character', action='store_true')
    result.add_argument('--loaded-source-digest')
    result.add_argument('--slot-preflight', type=Path)
    result.add_argument('--output')
    result.add_argument('--print-source-digest', action='store_true')
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    if args.print_source_digest:
        if any((args.exclusive_root_lease, args.allow_single_test_character, args.loaded_source_digest, args.slot_preflight, args.output)):
            parser().error('Offline digest cannot execute')
        print(digest(hashes()))
        return 0
    if not all((args.exclusive_root_lease, args.allow_single_test_character, args.loaded_source_digest, args.slot_preflight, args.output)):
        parser().error('Root lease, fixed-character permission, loaded source digest, fresh T167 and fresh output required')
    source = hashes()
    require(args.loaded_source_digest == digest(source), 'Loaded source attestation differs')
    head = selection.commit()
    out = helper.fresh_output(args.output)
    require(not any(p.is_symlink() for p in (ROOT / args.output, *(ROOT / args.output).parents)), 'Output symlink refused')
    preflight_path = Path(os.path.abspath(args.slot_preflight))
    require(preflight_path.is_relative_to(ROOT / 'var') and preflight_path.suffix == '.json'
            and preflight_path != JOURNAL, 'Fresh T167 JSON must be supplied under repository var')
    raw_preflight = read_regular(preflight_path, 256000)
    preflight = json.loads(raw_preflight, object_pairs_hook=unique_pairs)
    journal_absent()
    out.mkdir(parents=True, exist_ok=False)
    report = dict(tool='T186', status='running', actual_game_server=True, synthetic_events=False,
        started_utc=datetime.now(timezone.utc).isoformat(), source_sha256_start=source, commit_start=head,
        exclusive_root_lease_attested=True, loaded_source_attested_by_root=True, fixed_target=NEW,
        slot_preflight_sha256=hashlib.sha256(raw_preflight).hexdigest(), steps=[], requests=[], responses=[],
        screenshots=[], errors=[], sse=[], closes=[], ended_offline=False,
        limits=['Manager05=0 is inferred from frozen parser created_unverified state; raw packets are not retained.',
                'Listed and read-only relogin02 are not SQL save, first Zone entry or initial asset verification.',
                'No06/Zone in either round. Root lease and loaded code are attestations, not acquired locks.',
                'T167 has no retry field; T186 independently requires retry0 throughout.',
                'Unknown outcome never permits resend, second login or journal deletion.'])
    stage, owned, epoch, round_number, identity = 'preflight', False, None, 1, None
    original, request_body, refreshed_id = None, None, None
    budget, static = Once(), helper.static_paths()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), helper.NoRedirect())
    browser = playwright = page = None

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')

    def state():
        with opener.open(ORIGIN + '/api/state', timeout=5) as response:
            require(response.status == 200 and response.geturl() == ORIGIN + '/api/state', 'State HTTP differs')
            raw = response.read(4*1024*1024+1)
        require(len(raw) <= 4*1024*1024, 'State size bound exceeded')
        return json.loads(raw, object_pairs_hook=unique_pairs)

    def record(label, current):
        report['steps'].append(dict(step=label, observed_utc=datetime.now(timezone.utc).isoformat(), **safe_state(current)))
        save()

    def wait_for(predicate):
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            require(not report['errors'], 'Browser/guard failure; stop without retry')
            current = state()
            require(type(current.get('retry')) is int and current['retry'] == 0, 'Retry prohibited')
            require(current.get('epoch') in ((epoch-1, epoch) if stage.startswith('login') else (epoch,)), 'Epoch changed while waiting')
            require(current.get('phase') not in ('failed', 'reconnecting'), 'Session failed; no relogin')
            for key, count in selection.counters(current).items():
                require(not count or not key.startswith('zone:') and key not in ('manager:send:4','manager:receive:4','manager:send:6','manager:receive:6'), 'Forbidden04/06/Zone while waiting')
            op = (current.get('character_selection') or {}).get('creation_operation')
            require(not op or op.get('status') not in ('unconfirmed', 'name_taken', 'slot_occupied', 'cancelled'), 'Creation rejected or unknown; no relogin')
            if predicate(current):
                return current
            page.wait_for_timeout(100)
        raise helper.HarnessFailure('Timed out; outcome unknown, never retry')

    def screenshot(label, selector):
        require(page.evaluate('''()=>{const s=characterSelectionUI.selection,c=characterCreationUI;return s&&s.characters.every(r=>(r.slot===0&&r.name==='arlen1707')||(r.slot===1&&r.name==='1707120701'))&&['','1707120701'].includes(c.nameInput.value)}'''), 'Screenshot contains an unexpected name')
        path = out / (label + '.png')
        page.locator(selector).screenshot(path=str(path))
        report['screenshots'].append(dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))

    try:
        before = state()
        require(helper.is_offline(before) and type(before.get('retry')) is int and before['retry'] == 0, 'First GET must be offline/retry0')
        report['slot_preflight'] = validate_preflight(preflight, source, datetime.now(timezone.utc), before['epoch'])
        record('offline_before', before)
        epoch, report['ended_offline'] = before['epoch'] + 1, True
        from playwright.sync_api import sync_playwright
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True, args=['--disable-background-networking'])
        context = browser.new_context(viewport={'width':1440, 'height':1100}, service_workers='block')
        report['browser'] = {'version':browser.version, 'channel':'actual Chrome executable'}

        def guard(route):
            nonlocal owned, request_body
            req = route.request
            try:
                body = req.post_data_json if req.method == 'POST' else None
                require(permitted_request(req.method, req.url, static, stage, owned, body, identity), 'Request outside exact allowlist')
                path = urlsplit(req.url).path
                if req.method == 'POST':
                    require(not report['errors'], 'Earlier failure prohibits further POST')
                    unchanged(source, head)
                    current = state()
                    if path == '/api/login':
                        require(helper.is_offline(current) and current['epoch'] + 1 == epoch and current.get('retry') == 0, 'Login identity changed')
                    else:
                        require(selection.owned_context(current, epoch, 0), 'POST ownership changed')
                    if path in ('/api/characters/templates', '/api/characters/create'):
                        require(validate_lobby(current, epoch, original, prepared=path.endswith('/create')) == identity, 'Create/template selection changed')
                    if path.endswith('/create'):
                        validate_preflight(preflight, source, datetime.now(timezone.utc), before['epoch'])
                        journal_absent()
                    if path.endswith('/cancel'):
                        require(all((current.get('character_selection') or {}).get(k) == v for k,v in identity.items()), 'Close identity changed')
                    budget.claim(round_number, path)
                    if path == '/api/login':
                        owned, report['ended_offline'] = True, False
                    if path.endswith('/create'):
                        request_body = copy.deepcopy(body)
                        report['requested'] = copy.deepcopy(body)
                    report['requests'].append(dict(method='POST', path=path, round=round_number, stage=stage))
                    save()
                elif path in READ_API:
                    report['requests'].append(dict(method='GET', path=path, round=round_number, stage=stage))
                route.continue_()
            except BaseException as error:
                report['errors'].append(dict(source='request_guard', **safe_error(error)))
                route.abort()

        def response(received):
            path = urlsplit(received.url).path
            if path in READ_API | POST_API:
                report['responses'].append(dict(path=path, status=received.status, round=round_number))
            if received.status >= 400 and path != '/favicon.ico' and not (path == '/api/characters/create' and received.status == 409):
                report['errors'].append(dict(source='http_status', status=received.status))

        def sse(event):
            # Passive CDP observation of actual EventSource delivery, no injection.
            try:
                require(len(event.get('data', '')) <= 4*1024*1024, 'SSE size bound exceeded')
                value = json.loads(event['data'])
                if value.get('type') != 'character_selection' or value.get('epoch') != epoch:
                    return
                lobby = value.get('selection')
                if type(lobby) is not dict:
                    return
                op = lobby.get('creation_operation') or lobby.get('creation_last_result')
                require(not op or op.get('status') not in ('unconfirmed','name_taken','slot_occupied','cancelled'), 'SSE creation rejected or unknown; stop')
                if request_body is not None and type(op) is dict and op.get('status') == 'created_unverified' and op.get('listed') is True:
                    operation(op, request_body)
                    entry = {'round':round_number, 'epoch':epoch, 'selection_id':lobby.get('selection_id'), 'request_id':request_body['request_id'], 'listed':True}
                    if entry not in report['sse']:
                        require(len(report['sse']) < 16, 'SSE evidence bound exceeded')
                        report['sse'].append(entry)
            except BaseException as error:
                report['errors'].append(dict(source='sse_observer', **safe_error(error)))

        context.route('**/*', guard)
        context.route_web_socket('**/*', lambda ws: (report['errors'].append({'source':'blocked_websocket'}), ws.close()))
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda error: report['errors'].append(dict(source='pageerror', **safe_error(error))))
        page.on('response', response)
        cdp = context.new_cdp_session(page)
        cdp.send('Network.enable')
        cdp.on('Network.eventSourceMessageReceived', sse)
        page.goto(ORIGIN + '/')
        page.wait_for_function('!!window.characterSelectionUI && !!window.characterCreationUI')
        for round_number in (1, 2):
            stage = 'login_first' if round_number == 1 else 'login_second'
            page.locator('#character-login').click()  # Explicit manual-selection UI on both rounds.
            current = wait_for(lambda s:s.get('phase') == 'selecting' and s.get('character_selection') is not None)
            identity = validate_lobby(current, epoch, original, relogin=round_number == 2)
            if round_number == 1:
                original = copy.deepcopy(current['character_selection']['characters'][0])
                report['protected_full_public_row_sha256'] = digest(original)
            page.wait_for_function('([e,id])=>characterSelectionUI.epoch===e&&characterSelectionUI.selection?.selection_id===id&&characterSelectionUI.visible', arg=[epoch,identity['selection_id']])
            record('first_waiting' if round_number == 1 else 'second_readonly_waiting', current)
            screenshot('01-before-create' if round_number == 1 else '04-relogin-listed', '#character-selection .character-selection-panel')
            if round_number == 1:
                stage = 'templates'
                panel = page.locator('#character-creation')
                panel.locator('input[type="radio"][value="1"]').check()
                with page.expect_response(lambda r:urlsplit(r.url).path == '/api/characters/templates') as reply:
                    panel.get_by_role('button', name='准备创建角色', exact=True).click()
                require(reply.value.status == 200, 'Templates HTTP failed')
                current = wait_for(lambda s:((s.get('character_selection') or {}).get('creation_templates') or {}).get('status') == 'ready')
                require(validate_lobby(current, epoch, original, prepared=True) == identity, '03 context changed')
                record('actual03_ready', current)
                page.wait_for_function('characterCreationUI.draft!==null && !characterCreationUI.templateFlight')
                panel.get_by_label('角色类型', exact=True).select_option('0')
                panel.get_by_label('外观候选', exact=True).select_option('8569')
                for label in ('增加力量','增加敏捷','增加准确','增加幸运','增加力量'):
                    panel.get_by_role('button', name=label, exact=True).click()
                panel.get_by_label('角色名称', exact=True).fill(NEW['name'])
                require(page.evaluate('''()=>{const u=characterCreationUI;return typeof u.onCreate==='function'&&u.draft.remaining===0&&u.draft.type===0&&u.draft.head===8569&&JSON.stringify(u.draft.attributes)==='{"str":6,"dex":5,"aim":5,"luck":5}'&&!u.submitButton.disabled}'''), 'Normal DOM draft not ready')
                screenshot('02-fixed-draft', '#character-creation .character-creation-panel')
                stage = 'create'
                old_identity = dict(identity)
                panel.get_by_role('button', name='提交创建请求', exact=True).click()
                current = wait_for(lambda s:((s.get('character_selection') or {}).get('selection_id') or 0) > old_identity['selection_id'])
                identity = validate_lobby(current, epoch, original, prepared=True, created=True)
                refreshed_id = identity['selection_id']
                operation((current.get('character_selection') or {}).get('creation_last_result'), request_body)
                page.wait_for_function('([e,id])=>characterSelectionUI.epoch===e&&characterSelectionUI.selection?.selection_id===id&&characterCreationUI.selection?.selection_id===id&&!characterCreationUI.createFlight&&!characterCreationUI.operation', arg=[epoch,refreshed_id])
                require(any(e['round']==1 and e['selection_id']==refreshed_id for e in report['sse']), 'Actual SSE new selection and listed result missing')
                wait_for(lambda s:any(r['path']=='/api/characters/create' for r in report['responses']))
                create_replies = [r for r in report['responses'] if r['path']=='/api/characters/create']
                require(len(create_replies)==1 and create_replies[0]['status'] in (200,409), 'Creation HTTP failed or repeated; no retry')
                code = create_replies[0]['status']
                report['creation_http'] = {'status':code, 'old_context_409_expected':code==409, 'sse_new_selection_confirmed':True}
                report['journal'] = verify_journal(request_body)
                report['server_result'] = {'code':0,'evidence':'created_unverified from frozen Manager05 parser plus single receive05', 'listed':True,'saved':False}
                record('created_new_selection', current)
                screenshot('03-created-listed', '#character-selection .character-selection-panel')
            else:
                require(identity['selection_id'] > refreshed_id, 'Relogin selection did not advance')
                require(verify_journal(request_body) == report['journal'], 'Journal changed during read-only relogin')
                report['relogin_listed'] = True
            # Both success and read-only relogin end via normal cancel, never06.
            current = state()
            require(validate_lobby(current, epoch, original, prepared=round_number==1, created=round_number==1, relogin=round_number==2) == identity, 'Before-close list changed')
            stage = 'cancel_first' if round_number == 1 else 'cancel_second'
            with page.expect_response(lambda r:urlsplit(r.url).path == '/api/characters/cancel') as reply:
                page.locator('#character-selection').get_by_role('button', name='取消选角', exact=True).click()
            require(reply.value.status == 200, 'Normal cancel failed')
            ended = state()
            report['closes'].append(validate_closed(ended, epoch))
            audit_packets(ended, prepared=round_number==1, created=round_number==1)
            owned, report['ended_offline'] = False, True
            record('first_closed' if round_number == 1 else 'second_closed', ended)
            page.wait_for_function('!characterSelectionUI.visible && !characterCreationUI.visible')
            # T183: hidden panels precede disconnectOnline's remaining async work.
            page.wait_for_function("document.getElementById('network-status').textContent.includes('已退出在线预览并释放独立游戏会话')")
            epoch, identity = ended['epoch'] + 1, None
        require(not report['errors'], 'Browser errors recorded')
        for number in (1,2):
            require(any(r['path']=='/api/events' and r['status']==200 and r['round']==number for r in report['responses']), 'Actual SSE HTTP200 missing')
        require([r['path'] for r in report['requests'] if r['method']=='POST'] == ['/api/login','/api/characters/templates','/api/characters/create','/api/characters/cancel','/api/login','/api/characters/cancel'], 'Unexpected POST sequence')
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error=safe_error(error))
    finally:
        if owned:
            stage = 'cleanup'
            try:
                report['cleanup_attempted'] = True
                def cleanup_record(path):
                    report['requests'].append(dict(method='POST', path=path, round=round_number, stage='cleanup'))
                    save()
                report['cleanup_close'] = cleanup_owned(opener, state, epoch, budget, round_number, cleanup_record)
                report['ended_offline'] = True
            except BaseException as error:
                report['cleanup_error'] = safe_error(error)
                report['root_action_required'] = True
        for obj, method in ((browser,'close'), (playwright,'stop')):
            if obj:
                try:
                    getattr(obj, method)()
                except BaseException as error:
                    report['errors'].append(dict(source='browser_cleanup', **safe_error(error)))
        try:
            unchanged(source, head)
            report['source_sha256_end'], report['commit_end'] = source, head
            report['source_hashes_stable'] = True
        except BaseException as error:
            report['source_hashes_stable'] = False
            report['source_error'] = safe_error(error)
        if not report['source_hashes_stable'] or not report['ended_offline'] or report['errors']:
            report['status'] = 'failed'
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        save()
        print(json.dumps({k:report.get(k) for k in ('status','failed_stage','ended_offline','source_hashes_stable','relogin_listed','root_action_required')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
