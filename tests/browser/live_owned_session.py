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
                pair = getattr(self, '_attack_pair', None)
                if pair is not None:
                    index = len(pair['sent'])
                    require(pair['failure'] is None and index < 2 and path == '/api/attack'
                            and body == pair['bodies'][index], 'Attack pair order differs')
                    self._attack_pair_body(body, bool(index))
                self.armed = None  # reserve before dispatch; never replay ambiguous actions
                if path == '/api/login': self.owned = True
                record = {'path': path, 'body': deepcopy(expected)}
                self.report['requests'].append(record)
                if pair is not None:
                    pair['sent'].append({'request': r, 'record': record, 'index': index, 'done': False, 'response_seen': False, 'reply': None})
                    pair['public']['replies'].append(None)
                    if index == 0: self.armed = ('/api/attack', deepcopy(pair['bodies'][1]), False)
                self.save()
            if r.method == 'POST' and getattr(self, '_attack_pair', None) is not None:
                # This counts forwarding attempts, not a server socket write or hit.
                pair['public']['dispatched'] = len(pair['sent'])
            route.continue_()
        except Exception as e:
            self.armed = None
            pair = getattr(self, '_attack_pair', None)
            if pair is not None:
                pair['failure'] = pair['failure'] or 'Attack route rejected; no replay'
                pair['public'].update(status='failed', failure=pair['failure'])
            self.report['errors'].append({'type': type(e).__name__, 'guard': str(e) if type(e) is AssertionError else ''})
            self.save(); route.abort()

    def state(self):
        return self.page.evaluate("() => window.worldPreview.live.get('/api/state')")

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

    @staticmethod
    def _attack_pair_body(body, pet):
        keys = {'epoch', 'target', 'expected_target', 'actor'} | ({'generation'} if pet else set())
        require(type(body) is dict and set(body) == keys, 'Exact ordinary attack body required')
        integer = lambda value, lo, hi: type(value) is int and lo <= value <= hi
        require(integer(body['epoch'], 0, 9007199254740991), 'Invalid attack epoch')
        require(integer(body['actor'], 0, 2) if pet else type(body['actor']) is int and body['actor'] == 3,
                'Owner then one active pet required')
        if pet: require(integer(body['generation'], 1, 9007199254740991), 'Current pet generation required')
        key = body['target']
        require(type(key) is str and key.startswith('4:') and key[2:].isascii() and key[2:].isdigit()
                and len(key) <= 6 and 0 <= int(key[2:]) <= 1023 and key == f'4:{int(key[2:])}', 'Canonical monster key required')
        target = body['expected_target']
        require(type(target) is dict and set(target) == {'resource', 'entry_generation'}
                and integer(target['resource'], 1, 65535)
                and integer(target['entry_generation'], 1, 9007199254740991), 'Exact target identity required')

    def click_attack_pair(self, selector, bodies):
        """One normal click, at most two frozen ordinary attacks; never replay.

        Return complete/partial with browser forwarding attempts and replies in body
        order. HTTP failure/unknown raises after retaining the same public report.
        Root still owns write-time context/assets and normal close.
        """
        require(self.owned and self.armed is None and getattr(self, '_attack_pair', None) is None,
                'Owned idle session required for attack pair')
        require(type(selector) is str and bool(selector.strip()) and type(bodies) is list and len(bodies) == 2,
                'One selector and exactly two attacks required')
        frozen = deepcopy(bodies)
        for index, body in enumerate(frozen): self._attack_pair_body(body, bool(index))
        require(all(frozen[0][key] == frozen[1][key] for key in ('epoch', 'target', 'expected_target')),
                'Pair must bind one epoch and one monster identity')
        state = self.state(); world = state.get('world') or {}
        target = world.get('entities', {}).get(frozen[0]['target'])
        pet = world.get('pets', {}).get(f"0:{frozen[1]['actor']}")
        require(state.get('ready') is True and state.get('phase') == 'online'
                and type(state.get('epoch')) is int and state['epoch'] == frozen[0]['epoch']
                and world.get('player', {}).get('hp', 0) > 0 and world['player'].get('status') != 1,
                'Current living owned entry required')
        require(target and type(target.get('kind')) is int and target['kind'] == 4
                and target.get('id') == int(frozen[0]['target'][2:])
                and all(type(target.get(key)) is int and target[key] == value for key, value in frozen[0]['expected_target'].items())
                and type(target.get('hp')) is int and target['hp'] > 0 and target.get('status') != 1,
                'Current living target required')
        require(pet and type(pet.get('generation')) is int and pet['generation'] == frozen[1]['generation']
                and pet.get('storage') == 0 and pet.get('slot') == frozen[1]['actor'] and pet.get('variant') == 0
                and type(pet.get('hp')) is int and pet['hp'] > 0 and pet.get('status') != 1,
                'Current living selected active pet required')
        public = {'bodies': deepcopy(frozen), 'status': 'running', 'dispatched': 0, 'replies': []}
        pair = {'bodies': frozen, 'sent': [], 'failure': None, 'public': public}
        self.report.setdefault('attack_pairs', []).append(public)
        self._attack_pair = pair
        handlers = []

        def fail(reason):
            pair['failure'] = pair['failure'] or reason
            self.armed = None
            public['status'] = 'failed'; public['failure'] = pair['failure']
            self.save()

        def response(value):
            if getattr(self, '_attack_pair', None) is not pair: return
            item = next((item for item in pair['sent'] if value.request is item['request']), None)
            if item is None: return
            try:
                require(not item['response_seen'], 'Duplicate attack response')
                item['response_seen'] = True
                item['record']['http_status'] = value.status
                if value.status != 200:
                    fail('Attack HTTP rejected or unknown'); return
                reply = value.json()
                require(type(reply) is dict and set(reply) == {'sent'} and reply['sent'] is True,
                        'Attack response did not confirm send')
                item['reply'] = deepcopy(reply); item['done'] = True
                public['replies'][item['index']] = deepcopy(reply)
                self.save()
            except Exception:
                fail('Attack response unavailable or invalid')

        def request_failed(request):
            if getattr(self, '_attack_pair', None) is not pair: return
            if any(item['request'] is request for item in pair['sent']): fail('Attack request failed; no replay')

        try:
            for event, callback in [('response', response), ('requestfailed', request_failed)]:
                self.page.on(event, callback); handlers.append((event, callback))
            self.armed = ('/api/attack', deepcopy(frozen[0]), False)
            self.save()
            deadline = time.monotonic() + 45
            self.page.locator(selector).click()
            while True:
                require(pair['failure'] is None, pair['failure'] or 'Attack pair failed')
                if all(item['done'] for item in pair['sent']) and self.page.evaluate('() => window.gameplay?.busy === false'):
                    public['status'] = 'complete' if len(pair['sent']) == 2 else 'partial'
                    return deepcopy(public)
                require(time.monotonic() < deadline, 'Attack pair timed out; no replay')
                self.page.wait_for_timeout(50)
        except Exception:
            fail(pair['failure'] or 'Attack pair interrupted; no replay')
            raise
        finally:
            self.armed = None
            self._attack_pair = None
            for event, callback in handlers:
                try: self.page.remove_listener(event, callback)
                except Exception: self.report['errors'].append({'type': 'attack_pair_listener_cleanup'})
            self.save()

    def panel(self, name):
        if self.page.locator('#' + name + '-panel').is_hidden():
            self.page.locator('#skills-toggle' if name == 'skills' else '[data-panel-target="' + name + '-panel"]').click()

    def select_owned_character(self, slot, name, *, label='login'):
        """Caller attests ownership; select a fresh exact roster row, never create."""
        require(type(slot) is int and 0 <= slot <= 255 and type(name) is str and name,
                'Explicit owned character identity required')
        s = self.snapshot(label + '_gateway')
        require(s['phase'] == 'offline' and not s['connected'] and s['world'] is None,
                'Gateway occupied')
        self.report.update(ended_offline=False, normal_close_verified=False)
        self.click('#character-login', '/api/login', {'select_character': True})
        s = self.wait(lambda s: s['phase'] == 'selecting')
        self.snapshot(label + '_roster', s)
        rows = [r for r in s['character_selection']['characters']
                if r['slot'] == slot and r['name'] == name]
        require(len(rows) == 1 and rows[0]['status'] == 0, 'Owned roster differs')
        self.page.locator(f'#character-selection input[value="{slot}"]').check()
        self.write('/api/characters/select', dict(epoch=s['epoch'],
                   selection_id=s['character_selection']['selection_id'], slot=slot, name=name),
                   lambda: self.page.locator('#character-selection').get_by_role(
                       'button', name='进入游戏', exact=True).click())

    def shot(self, label):
        self.page.screenshot(path=str(self.out / (label + '.png')), full_page=True)
        self.report['screenshots'].append(label + '.png')
        self.report.setdefault('views', []).append({'step': label, 'text': self.page.evaluate('''() => Object.fromEntries(['minimap-position','minimap-status','shop-purchase-status','inventory-status'].map(id=>[id,document.getElementById(id)?.textContent]))''')})
        self.save()

    def approach(self, resource, fallback_cell, check, *, limit=12):
        """Bounded T691 approach; check(state, moves) owns assets/epoch/budget.

        A static cell is only a planning hint. Interaction always requires a
        unique fresh NPC and the full authoritative reported route near it.
        """
        require(type(limit) is int and 1 <= limit <= 12, 'Invalid approach bound')
        for moves in range(limit + 1):
            s = self.state(); check(s, moves)
            visible = [n for n in s['world']['entities'].values()
                       if n.get('kind') == 5 and n.get('resource') == resource]
            require(len(visible) <= 1, 'Ambiguous current NPC')
            if visible:
                target = npc(s, resource)
                try:
                    npc(s, resource, near=True)
                    return s, moves
                except AssertionError:
                    pass
            else:
                target = {'cell': fallback_cell}
            require(moves < limit, 'Approach limit reached')
            pacing = navigation(s, target, pacing=True)
            if pacing['remaining_ms']:
                self.page.wait_for_timeout(pacing['remaining_ms'] + 250)
                s = self.state(); check(s, moves)
                visible = [n for n in s['world']['entities'].values()
                           if n.get('kind') == 5 and n.get('resource') == resource]
                require(len(visible) <= 1, 'Ambiguous current NPC after pacing')
                target = npc(s, resource) if visible else {'cell': fallback_cell}
                if visible:
                    try:
                        npc(s, resource, near=True)
                        return s, moves
                    except AssertionError:
                        pass
            plan = navigation(s, target)
            epoch = s['epoch']
            expected = dict(epoch=epoch, actors=[dict(slot=0, generation=s['latest'][0]['generation'], target=plan['target'])])
            reply = self.write('/api/move', expected,
                               lambda: self.page.evaluate('t => window.worldPreview.live.move([t])', plan['target']))
            s = self.wait(lambda s: s['epoch'] != epoch or
                          s['pending'] is None and s['latest'][0].get('request_id') == reply['request_id'], timeout=8)
            check(s, moves + 1)
            require(s['latest'][0]['target'] == plan['target'] and s['latest'][0]['position_valid'], 'Actual motion response missing')
            self.snapshot('actual_move_' + str(moves + 1), s)

    def npc_menu(self, resource, choices, check):
        """Normal UI read-only path; check(state, menus) validates each stage.

        Only already-reviewed forward menus may be passed; economic choice201
        is deliberately excluded. Each completed A7 binds current NPC/request.
        """
        require(type(choices) is tuple and 1 <= len(choices) <= 8 and choices[0] == 1
                and all(type(c) is int and 1 <= c <= 65535 and c != 201 for c in choices), 'Read-only NPC path required')
        self.panel('npc')
        previous_revision = None
        for menus, choice in enumerate(choices):
            s = self.state(); check(s, menus)
            n = npc(s, resource, near=True); flow = s['npc_session']; epoch = s['epoch']
            require(not flow['pending'] and not flow['uncertain'], 'Unresolved NPC dialog')
            expected = dict(epoch=epoch, npc_key=n['key'], expected_resource=resource)
            if menus == 0:
                require(flow['dialog'] is None, 'Unexpected pre-existing NPC dialog')
                self.page.locator('#npc-list').select_option(n['key'])
                selector, path = '#npc-open', '/api/npc/open'
            else:
                d = flow['dialog']
                require(d and d['npc'] == n['id'] and d['resource'] == resource
                        and d['revision'] == previous_revision
                        and sum(o['id'] == choice for o in d['options']) == 1, 'Fresh forward NPC menu required')
                expected.update(revision=d['revision'], choice=choice)
                selector, path = '#npc-options [data-choice="' + str(choice) + '"]', '/api/npc/select'
            self.click(selector, path, expected, fresh=True)
            request_id = self.report['requests'][-1]['body']['request_id']
            s = self.wait(lambda s: s['epoch'] != epoch or
                          s['npc_session']['uncertain'] or not s['npc_session']['pending'])
            check(s, menus + 1)
            d = s['npc_session']['dialog']; current_npc = npc(s, resource, near=True)
            require(not s['npc_session']['uncertain'] and d and d['request_id'] == request_id
                    and current_npc['key'] == n['key'] and current_npc['cell'] == n['cell']
                    and d['npc'] == n['id'] and d['resource'] == resource
                    and (previous_revision is None or d['revision'] == previous_revision + 1), 'Current A7 menu missing')
            previous_revision = d['revision']
            self.snapshot('npc_choice_' + str(choice), s)
            self.page.wait_for_function('id => window.npcUI.flow.dialog?.request_id === id && !window.npcUI.busy', arg=request_id)
        return s

    def close(self):
        if not self.owned: return
        # Normal owned logout is allowed even after an earlier write failed.
        self.armed = None
        self.write('/api/logout', {}, lambda: self.page.evaluate('() => window.worldPreview.live.disconnect()'))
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
