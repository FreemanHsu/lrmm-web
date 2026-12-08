"""Reusable root-owned browser observation, exact one-shot writes and cleanup.
No actions on import. Caller supplies reviewed intents; no credentials are logged.
"""
from copy import deepcopy
import hashlib
import base64
import subprocess
import sys
import json
from pathlib import Path
import time
import uuid
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = 'http://127.0.0.1:18800'


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def source_hashes(extra_sources=()):
    paths = sorted({p for folder in ('gateway', 'web') for p in (ROOT / folder).glob('*')
                    if p.suffix in ('.py', '.js', '.html', '.css')} |
                   {Path(__file__), ROOT / 'tests/browser/test_mp_consumable_live.py',
                    ROOT / 'tests/browser/live_navigation.js', ROOT / 'web/navigation.js'} |
                   {ROOT / p for p in extra_sources})
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def stable_assets(world):
    """Full decoded stable assets; separately observe positions, HP/MP and counters."""
    value = {k: deepcopy(world[k]) for k in ('map', 'inventory', 'skills', 'skill_points', 'quests')}
    value['player'] = {k: deepcopy(v) for k, v in world['player'].items()
                       if k not in ('cell', 'entity_id', 'budget', 'stats')}
    value['player']['stats'] = [v for i, v in enumerate(world['player']['stats']) if i != 11]
    fields = ('storage', 'slot', 'resource', 'name', 'level', 'sex', 'variant', 'record91',
              'experience', 'base_experience', 'next_experience', 'synergy',
              'equipment_slots', 'equipment_items', 'equipment_durations')
    value['pets'] = {k: {**{f: deepcopy(p[f]) for f in fields},
                        'stats': deepcopy(p['stats'])}
                     for k, p in world['pets'].items()}
    return value


class OwnedSession:
    def __init__(self, page, out, report, *, extra_sources=()):
        self.page, self.out, self.report = page, out, report
        self.armed = None
        self.owned = False
        self.extra_sources = tuple(extra_sources)
        self.source = source_hashes(self.extra_sources)
        report.update(source_sha256=self.source, requests=[], steps=[], errors=[], screenshots=[])
        page.route('**/*', self.guard)
        page.on('pageerror', lambda e: self.report['errors'].append({'type': 'browser_pageerror'}))

    def save(self):
        (self.out / 'report.json').write_text(json.dumps(self.report, ensure_ascii=False, indent=2) + '\n')

    def guard(self, route):
        r = route.request; u = urlsplit(r.url)
        try:
            require(u.scheme + '://' + u.netloc == ORIGIN, 'External request forbidden')
            if r.method == 'GET':
                require(not u.path.startswith('/api/') or u.path in ('/api/state', '/api/config', '/api/events'), 'Unknown GET')
            else:
                require(r.method == 'POST' and self.armed is not None, 'Unarmed POST')
                path, expected, fresh = self.armed
                body = r.post_data_json
                if fresh:
                    require(type(body) is dict and type(body.get('request_id')) is str and str(uuid.UUID(body['request_id'])) == body['request_id'], 'Fresh canonical request id required')
                    require(all(x['body'].get('request_id') != body['request_id'] for x in self.report['requests']), 'Repeated operation id')
                    expected = dict(expected, request_id=body['request_id'])
                require(u.path == path and body == expected, 'Intent differs from reviewed one-shot intent')
                require(path == '/api/logout' or source_hashes(self.extra_sources) == self.source, 'Source changed during session')
                self.armed = None  # reserve before dispatch; never replay ambiguous actions
                if path == '/api/login': self.owned = True
                self.report['requests'].append({'path': path, 'body': deepcopy(expected)})
                self.save()
            route.continue_()
        except Exception as e:
            self.armed = None
            self.report['errors'].append({'type': type(e).__name__, 'guard': str(e) if type(e) is AssertionError else ''})
            self.save(); route.abort()

    def state(self):
        return self.page.evaluate("() => worldPreview.live.get('/api/state')")

    def snapshot(self, label, state=None):
        s = self.state() if state is None else state
        self.report['steps'].append({'step': label, 'state': deepcopy(s)}); self.save(); return s

    def wait(self, predicate, timeout=40):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            s = self.state()
            if predicate(s): return s
            self.page.wait_for_timeout(100)
        self.snapshot('timeout', s)
        raise AssertionError('Timed out; result unknown; no resend')

    def write(self, path, expected, action, *, fresh=False):
        require(self.armed is None, 'Previous write not dispatched')
        self.armed = (path, deepcopy(expected), fresh)
        with self.page.expect_response(lambda r: r.url == ORIGIN + path, timeout=45000) as result:
            action()
        require(self.armed is None, 'Intent was not dispatched')
        self.report['requests'][-1]['http_status'] = result.value.status; self.save()
        require(result.value.status == 200, 'HTTP operation rejected/unknown; stop without retry')
        return result.value.json()

    def click(self, selector, path, expected, *, fresh=False):
        return self.write(path, expected, lambda: self.page.locator(selector).click(), fresh=fresh)

    def panel(self, name):
        if self.page.locator('#' + name + '-panel').is_hidden():
            self.page.locator('[data-panel-target="' + name + '-panel"]').click()

    def shot(self, label):
        self.page.screenshot(path=str(self.out / (label + '.png')), full_page=True)
        self.report['screenshots'].append(label + '.png')
        self.report.setdefault('views', []).append({'step': label, 'text': self.page.evaluate('''() => Object.fromEntries(['minimap-position','minimap-status','shop-purchase-status','inventory-status'].map(id=>[id,document.getElementById(id)?.textContent]))''')})
        self.save()

    def close(self):
        if not self.owned: return
        # Normal owned logout is allowed even after an earlier write failed.
        self.armed = None
        self.write('/api/logout', {}, lambda: self.page.evaluate('() => worldPreview.live.disconnect()'))
        s = self.wait(lambda x: x['phase'] == 'offline' and not x['connected'])
        close = s['transport']['last_close']
        require(close and close['complete'] and s['transport']['zone_connections'] == 0, 'Incomplete owned close')
        self.report.update(terminal_state=s, ended_offline=True, normal_close_verified=True)
        self.owned = False; self.save()


def navigation(state, target, *, pacing=False):
    c, m = state['world']['map_collision'], state['latest'][0]
    require(c['status'] == 'active' and c['epoch'] == state['epoch'] and c['map'] == state['world']['map']
            and m.get('position_valid') is True and not m.get('position_requires_resync') and state['pending'] is None,
            'Current authoritative collision/motion required')
    elapsed = state['bridge_ms'] - m['received_ms']
    require(0 <= elapsed <= 60000, 'Stale planning state')
    obj = dict(width=c['width'], height=c['height'], flags=c['flags_b64'], motion=m, elapsed_ms=elapsed,
               pacing=pacing, goal=target['cell'])
    result = json.loads(subprocess.check_output(['node', str(ROOT / 'tests/browser/live_navigation.js')],
                        input=json.dumps(obj), text=True, stderr=subprocess.PIPE, timeout=5))
    require(0 <= result['remaining_ms'] <= 12000, 'Unbounded pacing')
    if not pacing:
        require(2 <= len(result['path']) <= 17 and result['path'][0] == result['planning_cell']
                and result['path'][-1] == result['target'] and result['target'] not in result['reported_path'],
                'Bounded new route required')
    return result


def npc(state, resource, *, near=False):
    rows = [n for n in state['world']['entities'].values() if n.get('kind') == 5 and n.get('resource') == resource]
    require(len(rows) == 1, 'Unique current NPC required')
    n = rows[0]
    require(n['key'] == '5:' + str(n['id']) and 0 <= n['id'] < 64 and n.get('status') != 1, 'Current NPC identity invalid')
    if near:
        sys.path.insert(0, str(ROOT / 'gateway'))
        try:
            from movement_guard import reported_near
        finally: sys.path.pop(0)
        c, m = state['world']['map_collision'], state['latest'][0]
        require(c['status'] == 'active' and c['epoch'] == state['epoch'] and c['map'] == state['world']['map']
                and state['pending'] is None and m.get('position_valid') is True and not m.get('position_requires_resync')
                and reported_near(m, n['cell'], 16, base64.b64decode(c['flags_b64'], validate=True), c['width'], c['height']),
                'Full authoritative reported route must be near NPC')
    return n
