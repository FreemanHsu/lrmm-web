"""T150 one-shot, root-leased Manager template probe; inert on import.

Only --print-source-digest is intended for offline preparation. Execution is an
explicit live account operation; no retry, character selection, creation or Zone.
"""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
STATE_URL = 'http://127.0.0.1:18800/api/state'
CLEANUP_TIMEOUT_SECONDS = 3
REASONS = frozenset(('arguments', 'output', 'source_changed', 'commit', 'offline',
    'epoch_changed', 'endpoint', 'reopen', 'send', 'repeat_send', 'trace', 'phase',
    'manager_result', 'public_result', 'packet_callback', 'send_counts', 'closure',
    'redirect', 'http_status'))


class ProbeFailure(Exception):
    def __init__(self, reason):
        self.reason = reason if reason in REASONS else 'public_result'
        super().__init__(self.reason)


def require(condition, reason):
    if not condition:
        raise ProbeFailure(reason)


def safe_error(error):
    if type(error) is ProbeFailure:
        return {'reason': error.reason}
    name = type(error).__name__
    return {'type': name if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,79}', name) else 'ExternalError'}


def source_hashes():
    # No configuration content, auth material, packets or unknown template tails.
    paths = set((ROOT / 'gateway').glob('*.py')) | {Path(__file__).resolve()}
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def source_digest(hashes):
    return hashlib.sha256(json.dumps(hashes, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def commit():
    value = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT,
                                    text=True, stderr=subprocess.DEVNULL).strip()
    require(re.fullmatch(r'[0-9a-f]{40,64}', value), 'commit')
    return value


def fresh_output(value):
    var = ROOT / 'var'
    candidate = ROOT / value
    out = candidate.resolve()
    require(var.resolve() == var and out != var and out.is_relative_to(var)
            and not os.path.lexists(candidate) and not out.exists(), 'output')
    # Reject symlinks even when they point back inside var.
    require(all(not p.is_symlink() for p in [candidate, *candidate.parents]
                if p == var or p.is_relative_to(var)), 'output')
    return out


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProbeFailure('redirect')


def gateway_state():
    # Fixed GET only: never config, POST, proxy, redirect or gateway logout.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(urllib.request.Request(STATE_URL, method='GET'), timeout=5) as response:
        require(response.status == 200, 'http_status')
        data = json.load(response)
    require(type(data) is dict and data.get('mode') == 'standalone'
            and data.get('phase') == 'offline' and data.get('connected') is False
            and data.get('ready') is False and type(data.get('epoch')) is int, 'offline')
    return {'mode': 'standalone', 'phase': 'offline', 'connected': False,
            'ready': False, 'epoch': data['epoch']}


def manager_result(value):
    require(type(value) is int and value in {0, 1, 2, 3, 4, *range(101, 112)}
            or type(value) is str and value == 'unknown' or value is None, 'manager_result')
    return value


def public_result(value):
    require(type(value) is dict and type(value.get('templates')) is list
            and type(value.get('characters')) is list, 'public_result')
    rows, seen = [], set()
    require(len(value['templates']) <= 16, 'public_result')
    for row in value['templates']:
        require(type(row) is dict, 'public_result')
        fields = ('type', 'str', 'dex', 'aim', 'luck', 'points')
        require(all(type(row.get(k)) is int and 0 <= row[k] <= (15 if k == 'type' else 65535)
                    for k in fields) and row['type'] not in seen, 'public_result')
        seen.add(row['type'])
        rows.append({k: row[k] for k in fields})
    chars = []
    for row in value['characters']:
        require(type(row) is dict and all(type(row.get(k)) is int and 0 <= row[k] <= limit
                for k, limit in (('slot', 255), ('type', 255), ('level', 65535))), 'public_result')
        chars.append({k: row[k] for k in ('slot', 'type', 'level')})
    notices = value.get('manager_notices', [])
    require(type(notices) is list and len(notices) <= 64, 'public_result')
    summaries = []
    for notice in notices:
        require(type(notice) is dict and notice.get('kind') == 'guild_mark_list'
                and type(notice.get('gms_num')) is int and 0 <= notice['gms_num'] <= 255
                and type(notice.get('more')) is bool
                and type(notice.get('entry_count')) is int and 0 <= notice['entry_count'] <= 600,
                'public_result')
        summaries.append({k: notice[k] for k in ('kind', 'gms_num', 'more', 'entry_count')})
    return {'templates': rows, 'characters': chars, 'character_count': len(chars),
            'manager_notices': summaries,
            'occupied_slots': [row['slot'] for row in chars],
            'manager_login_result': manager_result(value.get('manager_login_result'))}


class Guard:
    """Instance-only endpoint and send gates, installed before authentication."""
    def __init__(self):
        self.owned = []
        self.opened = set()
        self.sent = {'login': [], 'manager': []}
        self.counts = {}
        self.phases = []
        self.manager_results = []
        self.closed = {}
        self.client = None

    def trace(self, direction, role, opcode, length):
        require(role in ('login', 'manager') and direction in ('send', 'receive')
                and (opcode is None or type(opcode) is int and 0 <= opcode <= 255)
                and type(length) is int and 0 <= length <= 65535, 'trace')
        key = (role, direction, opcode, length)
        require(key in self.counts or len(self.counts) < 512, 'trace')
        self.counts[key] = self.counts.get(key, 0) + 1

    def phase(self, value):
        require(value in ('login', 'characters'), 'phase')
        self.phases.append(value)

    def login_status(self, value):
        require(type(value) is dict and value.get('stage') == 'manager_auth'
                and value.get('shape') in ('valid', 'invalid'), 'manager_result')
        self.manager_results.append({'stage': 'manager_auth', 'shape': value['shape'],
                                     'result': manager_result(value.get('result'))})

    async def packet(self, *args):
        raise ProbeFailure('packet_callback')

    def install(self, client):
        self.client = client
        original_open = client._open
        async def guarded_open(port, index, role):
            require(type(port) is int and type(index) is int and
                    (role, port, index) in (('login', 22005, 100), ('manager', 21286, 29)), 'endpoint')
            require(role not in self.opened, 'reopen')
            self.opened.add(role)  # No retry after an unsuccessful opening either.
            conn = await original_open(port, index, role)
            self.owned.append(conn)
            original_send, original_close = conn.send, conn.close
            self.closed[id(conn)] = False
            async def guarded_send(payload, wrapped=False, guard=None):
                require(type(payload) is bytes and payload and type(wrapped) is bool
                        and wrapped == (role == 'manager'), 'send')
                allowed = {'login': {0x0a: 5, 0x15: 55, 0x1b: 2}, 'manager': {0: 45, 2: 1, 3: 1}}
                opcode = payload[0]
                require(opcode in allowed[role] and len(payload) == allowed[role][opcode], 'send')
                sequence = (0x0a, 0x15, 0x1b) if role == 'login' else (0, 2, 3)
                position = len(self.sent[role])
                require(position < len(sequence) and opcode == sequence[position], 'repeat_send')
                self.sent[role].append(opcode)  # Reserve before await; never resend on error.
                def current():
                    return not client._closed and (guard is None or guard())
                return await original_send(payload, wrapped, guard=current)
            async def tracked_close():
                await original_close()
                self.closed[id(conn)] = True
            conn.send, conn.close = guarded_send, tracked_close
            return conn
        client._open = guarded_open
        client.on_login_status = self.login_status

    def evidence(self):
        return {'phases': list(self.phases), 'manager_results': list(self.manager_results),
                'close_wait_incomplete': getattr(self.client, '_close_wait_incomplete', None),
                'opcode_counts': [dict(role=k[0], direction=k[1], opcode=k[2], length=k[3], count=v)
                                  for k, v in self.counts.items()],
                'connections': [{'role': c.role, 'close_returned': self.closed.get(id(c), False),
                                 'writer_is_closing': bool(c.writer.is_closing())} for c in self.owned]}

    def verify_success(self):
        require(self.sent == {'login': [0x0a, 0x15, 0x1b], 'manager': [0, 2, 3]}, 'send_counts')
        require(all(sum(v for k, v in self.counts.items() if k[:3] == ('manager', 'send', op)) == 1
                    for op in (2, 3)), 'send_counts')
        require(getattr(self.client, '_close_wait_incomplete', None) is False, 'closure')
        require(len(self.owned) == 2 and all(self.closed.get(id(c)) and c.writer.is_closing()
                                           for c in self.owned), 'closure')


async def run_client(report, guard):
    # This import is deliberately after offline HTTP preflight and source checks.
    sys.path.insert(0, str(ROOT / 'gateway'))
    from client import GameClient
    client = GameClient(guard.packet, guard.phase, guard.trace)
    guard.install(client)
    try:
        report['stage'] = 'templates'
        report.update(public_result(await client.creation_templates()))
    except BaseException:
        report['failed_stage'] = 'templates'
        raise
    finally:
        report['stage'] = 'closing'
        # Method finally closes its channels; independently try every owned channel
        # here even if its close loop stopped on a transport error.
        try:
            async with asyncio.timeout(CLEANUP_TIMEOUT_SECONDS):
                await client.close()
        except BaseException as error:
            report['errors'].append({'stage': 'client_close', **safe_error(error)})
        for conn in guard.owned:
            try:
                conn.writer.close()  # Revoke all writers before any remaining wait.
            except BaseException as error:
                report['errors'].append({'stage': 'writer_close', **safe_error(error)})
        async def close_one(conn):
            try:
                await conn.close()
            except BaseException as error:
                report['errors'].append({'stage': 'connection_close', **safe_error(error)})
        try:
            async with asyncio.timeout(CLEANUP_TIMEOUT_SECONDS):
                await asyncio.gather(*(close_one(conn) for conn in guard.owned))
        except BaseException as error:
            report['errors'].append({'stage': 'connection_close_wait', **safe_error(error)})
        report.update(guard.evidence())
    guard.verify_success()


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise ProbeFailure('arguments')


def main(argv=None):
    report, out, source, initial_commit, before = None, None, None, None, None
    preflight_started = False
    try:
        parser = SafeParser(description=__doc__, allow_abbrev=False)
        parser.add_argument('--exclusive-root-lease', action='store_true')
        parser.add_argument('--read-only-templates', action='store_true')
        parser.add_argument('--source-digest')
        parser.add_argument('--output')
        parser.add_argument('--print-source-digest', action='store_true')
        args = parser.parse_args(argv)
        source = source_hashes()
        if args.print_source_digest:
            require(not (args.exclusive_root_lease or args.read_only_templates
                         or args.source_digest or args.output), 'arguments')
            print(source_digest(source))
            return 0
        require(args.exclusive_root_lease and args.read_only_templates and args.output
                and args.source_digest == source_digest(source), 'arguments')
        out = fresh_output(args.output)
        initial_commit = commit()
        out.mkdir(parents=True, exist_ok=False)
        report = {'tool': 'T150', 'status': 'running', 'stage': 'preflight', 'errors': [],
                  'exclusive_root_lease_attested': True, 'source_sha256_start': source,
                  'source_digest': source_digest(source), 'commit_start': initial_commit,
                  'gateway_unchanged': False, 'source_stable': False}
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        preflight_started = True
        before = gateway_state()  # First network action, before client/settings import.
        report['gateway_before'] = before
        require(source_hashes() == source and commit() == initial_commit, 'source_changed')
        asyncio.run(run_client(report, Guard()))
        report['status'] = 'passed'
    except BaseException as error:
        if isinstance(error, SystemExit) and error.code == 0:
            return 0
        if report is None:
            print(json.dumps({'status': 'failed', 'error': safe_error(error)}))
            return 1
        report['status'] = 'failed'
        report['errors'].append({'stage': report.get('failed_stage', report['stage']), **safe_error(error)})
    finally:
        if report is not None:
            report['stage'] = 'verification'
            try:
                require(preflight_started, 'output')
                after = gateway_state()
                report['gateway_after'] = after
                require(before is not None and after == before, 'epoch_changed')
                report['gateway_unchanged'] = True
            except BaseException as error:
                report['errors'].append({'stage': 'gateway_after', **safe_error(error)})
            try:
                report['source_sha256_end'] = source_hashes()
                report['commit_end'] = commit()
                require(report['source_sha256_end'] == source and report['commit_end'] == initial_commit,
                        'source_changed')
                report['source_stable'] = True
            except BaseException as error:
                report['errors'].append({'stage': 'source_after', **safe_error(error)})
            if report['errors'] or not report['gateway_unchanged'] or not report['source_stable']:
                report['status'] = 'failed'
            report['stage'] = 'finished'
            try:
                (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
            except BaseException as error:
                report['status'] = 'failed'
                report['errors'].append({'stage': 'report_write', **safe_error(error)})
            print(json.dumps({k: report[k] for k in ('status', 'errors', 'gateway_unchanged', 'source_stable')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
