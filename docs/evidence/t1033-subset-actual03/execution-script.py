"""T1033 fixed root-reviewed one-shot. Import/--help performs no I/O or action.
Only --execute enters the existing browser owned-session driver.
"""
import argparse
from copy import copy, deepcopy
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path('/Users/jun/Repos/lrmm-web')
CHARACTER = '1707120702'
PATHS = ('/api/login', '/api/characters/select', '/api/pets/summon',
         '/api/move-members', '/api/pets/recall', '/api/resync', '/api/logout')
BASE_COUNTS = {'zone:send:100': 1, 'zone:send:105': 1}
BASE_SHA = '882846bef094fa21674e6d463cea59e479a00366982b840810a2bd3217c2a73d'
EXTRA = ('tests/browser/test_pet_target_live.py', 'tests/browser/test_pet_leaf_collection_live.py',
         'tests/browser/test_natural_leaf_live.py', 'tests/browser/test_fireball_live.py',
         'tests/browser/test_pet_heal_live.py', 'tests/browser/test_self_effect_family_live.py')


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    p = Path(path); data = p.read_bytes()
    return json.loads(gzip.decompress(data) if p.suffix == '.gz' else data)


def helpers():
    # Existing helpers have no executable main on import. Disable bytecode writes.
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(ROOT/'tests/browser'), str(ROOT/'gateway')]
    import test_pet_target_live as d
    import test_pet_leaf_collection_live as growth
    return d, growth


def scope(d, s, *, active=False):
    w, p = s['world'], s['world']['player']
    require(d.ready(s) and s['connected'] and s['mode'] == 'standalone' and w['map'] == '023'
            and p['name'] == CHARACTER and p['type'] == 0 and p.get('status', 0) == 0,
            'Fresh complete living slot2/map023 required')
    require((p['level'], p['experience'], p['gold'], p['hp'], p['stats'][11])
            == (20, '67300', 8004676, 73, 15), 'Owner baseline/growth/vitals changed')
    keys = {'1:'+str(i) for i in range(6)}
    if active:
        keys = keys - {'1:1'} | {'0:0'}
    require(set(w['pets']) == keys and {m['slot'] for m in s['latest']} == ({0, 1} if active else {0}),
            'Exact current six-pet roster required')
    require(s['pending'] is None and not w['combat']['target'] and not w['pickup_pending']
            and w['inventory_operation'] is None and not w['inventory']['equipment'], 'Peaceful idle assets required')
    for key, pet in w['pets'].items():
        require(key == f"{pet['storage']}:{pet['slot']}" and pet['stats_current'], 'Complete current pet projection required')
        d.origin_bytes(pet)
    for actor in [p, *w['pets'].values()]:
        st = actor['stats']
        require(len(st) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in st)
                and actor['hp'] == st[10] <= actor['max_hp'] == st[12]
                and 0 <= st[11] <= st[13], 'Full authoritative vitality bounds differ')
    pet = w['pets']['0:0' if active else '1:1']
    require((pet['resource'], pet['level'], pet['experience'], pet['variant'], pet['hp'], pet['stats'][11])
            == (208, 20, '73469', 0, 182, 58) and pet.get('status', 0) == 0, 'Selected208 identity/growth/vitals changed')
    protected = w['pets']['1:5']
    require((protected['resource'], protected['level'], protected['variant'], protected['hp'], protected['stats'][11])
            == (278, 35, 0, 610, 49), 'Protected278 including49MP changed')
    scroll = w['inventory']['pocket'].get('2', {})
    require(scroll.get('item') == 8115 and scroll.get('count') == 7, 'Revival scroll preimage changed')
    if active:
        require(next(m for m in s['latest'] if m['slot'] == 1)['generation'] == pet['generation'],
                'Active208 motion generation differs')
    return deepcopy(pet)


def original_owner(d, s, rows):
    """Use actual fresh66 plus current-owner45 end only; never preserve stale18."""
    from entry import map_entry
    from skill_effects import SelfSkillEffects, reduce_skill_effects, skill_effects
    frames = [r for r in rows if r['epoch'] == s['epoch'] and r['received_ms'] <= s['bridge_ms']]
    entries = [(i, r) for i, r in enumerate(frames) if bytes.fromhex(r['data'])[0] == 0x66]
    require(len(entries) == 1, 'Unique original fresh66 required')
    index, raw = entries[0]
    entry = map_entry(bytes.fromhex(raw['data']), raw['received_ms'])
    p = entry['player']; now = s['world']['player']
    require(entry['map'] == '023' and p['name'] == CHARACTER and p['entity_id'] == now['entity_id'], 'Original66 owner differs')
    require(p['effects'] in ([], [{'kind': 18, 'slot': 5}]), 'Unexpected fresh effect; no cast allowed')
    state = SelfSkillEffects(s['epoch'], p['entity_id'], tuple((v['slot'], v['kind']) for v in p['effects']), (), True)
    ends = []
    for row in frames[index+1:]:
        b = bytes.fromhex(row['data'])
        if b[0] != 0x45:
            continue
        event = skill_effects(b)
        if event['kind'] == 3 and event['entity'] == p['entity_id']:
            require(event['action'] == 1 and event['effects'] == [{'skill': 18, 'effect': 5}],
                    'Only original current-owner18:5 expiry allowed')
            ends.append(row)
        state = reduce_skill_effects(state, event, epoch=s['epoch'])
    expected = [{'kind': r['skill'], 'slot': r['effect']} for r in state.public()['effects']]
    require(now['effects'] == expected and now['budget'] == p['budget'] and 1 <= p['budget'] <= 31,
            'Current owner effects/budget lack original66/45 authority')
    # The original initial full stats are checked too; no silent regeneration mask.
    require(p['stats'] == now['stats'] and p['level'] == now['level'] and p['experience'] == now['experience']
            and p['gold'] == now['gold'], 'Owner stats/growth changed since original66')
    return dict(original66=raw, original45_ends=ends, current_effects=expected,
                current_budget=p['budget'], entry_cell=p['cell'])


def compare(d, growth, before, after, *, before_key='1:1', after_key='1:1', cross=False, transfer=False):
    """Full stable assets plus every decoded pet field, exact HP/MP and raw origins."""
    a, b = d.full_assets(before['world']), d.full_assets(after['world'])
    old_effects, new_effects = a['player']['effects'], b['player']['effects']
    require(old_effects == new_effects or old_effects == [{'kind': 18, 'slot': 5}] and new_effects == [],
            'Only separately proved natural18 expiration may change effects')
    a['player']['effects'] = deepcopy(new_effects)  # comparison copy only; originals remain in report
    a.pop('pets'); b.pop('pets')
    require(a == b, 'Full owner/inventory/skills/quests/44/techniques/vitals changed')
    old, new = before['world']['pets'], after['world']['pets']
    if cross:
        return growth.q.cross_entry_pets(old, new)  # full six raw67; only original96..99 differ
    require(set(old)-{before_key} == set(new)-{after_key}, 'Other pet roster changed')
    for key in set(old)-{before_key}:
        require(old[key] == new[key], 'Non-selected full pet row/origin changed: '+key)
    if not transfer:
        require(old[before_key] == new[after_key], 'Selected pet changed outside proved transfer')
        return {}
    # Transfer reducer proof is mandatory at the call site. This independent
    # comparison narrows the otherwise permitted conversion to no stat change.
    left = growth.projection(old[before_key])['projection']['view']
    right = growth.projection(new[after_key])['projection']['view']
    changes = d.differences(left, right)
    for row in (left, right):
        for field in ('storage', 'slot', 'budget', 'equipment_durations'):
            row.pop(field)
    require(left == right, 'Selected208 transfer altered stats/growth/identity/equipment')
    require(old[before_key]['stats'] == new[after_key]['stats'], 'Selected208 HP/MP changed')
    return dict(proved_transfer_field_differences=changes)


def lifecycle(d, before, after, body, rid, life, rows, *, summon):
    """T1021 positive_lifecycle with fixed growth pocket1, not old pocket5."""
    require(before['epoch'] == after['epoch'] == body['epoch'], 'Lifecycle epoch changed')
    require(d._rows(life.snapshot()['records']) == before['world']['pets'], 'Frozen full lifecycle preimage changed')
    tracker = d.PetSummon(rid, 1, 0, life) if summon else d.PetRecall(rid, 0, life)
    frames = d.preparation_frames(rows, body['epoch'], before['world']['player']['entity_id'])
    result = None
    for row in frames:
        prior = copy(life); seq = life.snapshot()['last_sequence']+1
        packet = bytes.fromhex(row['data']); life.apply(packet, body['epoch'], seq)
        result = tracker.observe(packet, prior, life, body['epoch'], seq)
    require(result == 'confirmed' and after['world']['pet_operation'] == dict(tracker.public(), status='confirmed')
            and not life.snapshot()['retired'] and d._rows(life.snapshot()['records']) == after['world']['pets']
            and life.snapshot()['revision'] == after['world']['pet_roster_revision'], 'Actual full lifecycle/receipt proof missing')
    control = [bytes.fromhex(r['data'])[0] for r in frames if bytes.fromhex(r['data'])[0] not in (0xbc, 0xbd)]
    require(control == ([0x8f] if summon else [0x53, 0x8e, 0x67]), 'Only one original conversion chain allowed')
    if summon:
        require([bytes.fromhex(r['data'])[0] for r in frames][:2] == [0x8f, 0xbc], 'Original8F then completeBC required')
    else:
        require(tracker.public()['pocket_slot'] == 1, 'Recall destination must be first empty1')
    d.send_delta(before, after, 0x8d if summon else 0x8c)
    for op in set(control):
        key = 'zone:receive:'+str(op)
        require(after['packet_counts'].get(key, 0)-before['packet_counts'].get(key, 0) == control.count(op), 'Original lifecycle RX count differs')
    return dict(receipt=tracker.public(), raw=frames)


AUTH_CANCEL = '/api/characters/cancel'


def auth_journal_rows(path, offset, initial, current):
    # Read only this run's bounded tail; never emit raw journal dictionaries.
    size = path.stat().st_size
    require(0 <= offset <= size and size-offset <= 2*1024*1024, 'Authentication journal truncated or bound exceeded')
    with path.open('rb') as stream:
        stream.seek(offset); data = stream.read(size-offset)
    rows = []
    allowed = {'id','type','epoch','bridge_ms','phase','retry','reason','attempt',
               'stage','shape','result','direction','role','opcode','bytes'}
    passive = {'starter_reward','storage_session','shop_session','pet_revive_service','pet_synthesis_service'}
    for line in data[:data.rfind(b'\n')+1].splitlines():
        raw = json.loads(line)
        if not initial['last_event_id'] < raw['id'] <= current['last_event_id']:
            continue
        require(raw['bridge_ms'] <= current['bridge_ms'], 'Journal row exceeds frozen authentication snapshot')
        kind = raw.get('type')
        require(kind in passive | {'phase','protocol','login_status','character_selection'}, 'Non-authentication journal event; no adoption')
        row = {key: raw[key] for key in allowed if key in raw}
        if kind == 'character_selection':
            selection = raw.get('selection')
            row['selection'] = None if selection is None else {
                key: selection.get(key) for key in ('epoch','selection_id','status')}
        rows.append(row)
    require(rows and rows[-1]['id'] == current['last_event_id']
            and all(a['id'] < b['id'] for a,b in zip(rows, rows[1:])), 'Current authentication journal boundary missing')
    return rows


def auth_boundary(initial, current, requests, rows, *, cleanup=False, known=()):
    """One initial auth or one explicit manager0 retry; timeout is cancel-only.

    A cancel-only extra timeout needs a previously accepted local boundary to
    retain proof of every earlier full close. No unknown world/epoch is adopted.
    """
    from collections import Counter
    require(len(requests) == 1 and requests[0]['path'] == '/api/login'
            and requests[0]['body'] == {'select_character': True}
            and requests[0].get('http_status') == 200, 'One owned login and no selection/business dispatch required')
    first, retry = initial['epoch']+1, initial['retry']
    last = current['epoch']; count = last-first+1
    require(type(last) is int and 1 <= count <= (3 if cleanup else 2)
            and current['retry'] == retry+count-1, 'Authentication epoch/retry chain exceeds bound')
    require(current['mode'] == 'standalone' and current['phase'] == 'selecting' and current['connected']
            and not current['ready'] and current['world'] is None and current['pending'] is None
            and current['latest'] == [], 'Cleanup/adoption is limited to a world-free selecting session')
    transport = current['transport']; selection = current['character_selection']
    require(transport['manager_login_result'] == 1 and transport['zone_connections'] == 0
            and transport['zone_port'] is None and transport['handoffs'] == []
            and selection['epoch'] == last and selection['status'] == 'waiting'
            and type(selection['selection_id']) is int and selection['selection_id'] > 0, 'Exact authenticated no-zone selection required')
    require(rows and rows[-1]['id'] == current['last_event_id']
            and all(first <= row['epoch'] <= last for row in rows), 'Old or unrelated epoch in current journal tail')
    rejects = timeouts = 0
    safe = [row for row in rows if row['type'] in ('phase','protocol','login_status','character_selection')]
    for epoch in range(first, last+1):
        part = [row for row in safe if row['epoch'] == epoch]
        phases = [row for row in part if row['type'] == 'phase']
        statuses = [row for row in part if row['type'] == 'login_status']
        require(len(statuses) == 1 and statuses[0]['stage'] == 'manager_auth'
                and statuses[0]['shape'] == 'valid' and type(statuses[0]['result']) is int
                and statuses[0]['result'] in (0,1), 'One original valid manager0/1 result required')
        result = statuses[0]['result']; base_retry = retry+epoch-first
        expected = [('login',base_retry), ('characters',base_retry)]
        if result == 1:
            expected.append(('selecting',base_retry))
        if epoch < last:
            expected.append(('reconnecting',base_retry+1))
            reason = 'LoginRejected' if result == 0 else 'TimeoutError'
            require(phases and phases[-1].get('reason') == reason
                    and phases[-1].get('attempt') == epoch-first+1, 'Original bounded authentication failure reason missing')
            if result == 0:
                rejects += 1
            else:
                timeouts += 1
                require(cleanup, 'Authentication timeout cannot authorize another character selection')
            close = dict(epoch=epoch, complete=True, roles=['login','manager'])
            close_sources = [transport['last_close']] + [proof['context']['last_close'] for proof in known]
            require(close in close_sources, 'Every earlier pure-auth attempt needs an observed complete close')
        else:
            require(result == 1, 'Current manager authentication not successful')
        require([(row['phase'],row['retry']) for row in phases] == expected, 'Unexpected authentication phase chain')
        protocol = [row for row in part if row['type'] == 'protocol']
        counts = Counter((row['role'],row['direction'],row['opcode']) for row in protocol)
        required = {('login','send',10):1, ('login','receive',11):1,
                    ('login','send',21):1, ('login','receive',22):1,
                    ('login','send',27):1, ('login','receive',28):1,
                    ('manager','send',0):1, ('manager','receive',0):1}
        if result == 1:
            required.update({('manager','send',2):1, ('manager','receive',2):1})
        optional = {('manager','receive',7), ('manager','receive',9)}
        require(all(counts[key] == value for key,value in required.items())
                and all(key in required or key in optional and value == 1 for key,value in counts.items()),
                'Only original login/manager authentication protocol allowed; no zone/business')
        auth_receive = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','receive',0))
        require(auth_receive['bytes'] == 2 and auth_receive['id'] < statuses[0]['id']
                and phases[0]['id'] < protocol[0]['id'] and phases[1]['id'] < auth_receive['id'], 'Original manager result ordering differs')
        if result == 1:
            request_list = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','send',2))
            receive_list = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','receive',2))
            require(statuses[0]['id'] < request_list['id'] < receive_list['id'] < phases[2]['id'], 'Original authenticated roster sequence differs')
        if epoch < last:
            require(statuses[0]['id'] < phases[-1]['id'], 'Failure precedes original authentication result')
        if epoch == last:
            require(current['packet_counts'] == {f'{role}:{direction}:{opcode}':n for (role,direction,opcode),n in counts.items()},
                    'Current packet counts differ from full original authentication tail')
            selections = [row['selection'] for row in part if row['type'] == 'character_selection']
            require(selections and selections[-1] == {key:selection[key] for key in ('epoch','selection_id','status')}, 'Original current selection boundary missing')
    require(rejects <= 1 and timeouts <= (1 if cleanup else 0), 'More than one rejection or cleanup-only timeout')
    previous = initial['transport']['last_close'] if count == 1 else dict(epoch=last-1,complete=True,roles=['login','manager'])
    require(transport['last_close'] == previous, 'Current previous-close identity differs')
    return dict(context=dict(epoch=last,retry=current['retry'],last_close=deepcopy(previous)),
                selection_id=selection['selection_id'],cleanup_only=bool(timeouts),
                manager_rejections=rejects,authentication_timeouts=timeouts,events=deepcopy(safe))


def session_type(d):
    class SubsetSession(d.PositiveOwnedSession):
        def exact(self, s, context, *, online=True):
            require(s['mode'] == 'standalone' and s['epoch'] == context['epoch'] and s['retry'] == context['retry']
                    and s['transport']['last_close'] == context['last_close'] and not s['transport']['handoffs'],
                    'Owned epoch/retry/previous-close changed')
            if online:
                require(d.ready(s) and s['connected'] and s['world']['player']['name'] == CHARACTER
                        and s['world']['player']['type'] == 0 and s['transport']['zone_connections'] == 1,
                        'Exact owned complete online character required')

        def accept_authentication(self, state, *, cleanup=False):
            rows = auth_journal_rows(self.auth_journal, self.auth_journal_offset, self.root_offline, state)
            proof = auth_boundary(self.root_offline, state, self.report['requests'], rows,
                                  cleanup=cleanup, known=self.report.get('authentication_boundaries', []))
            self.owned_context = deepcopy(proof['context'])
            previous = self.report.setdefault('authentication_boundaries', [])
            if not previous or previous[-1]['context'] != proof['context']:
                previous.append(proof)
            self.save()
            return proof

        def write(self, path, expected, action, *, fresh=False):
            # Fail before inherited expect_response arms a long HTTP wait.
            if path in ('/api/characters/select', AUTH_CANCEL):
                if path != AUTH_CANCEL:
                    require(not self.report['errors'], 'Earlier error; only bounded auth cleanup allowed')
                proof = self.accept_authentication(self.state(), cleanup=path == AUTH_CANCEL)
                require(expected['epoch'] == proof['context']['epoch']
                        and expected['selection_id'] == proof['selection_id'], 'Old selected UI boundary; no POST')
            return super().write(path, expected, action, fresh=fresh)

        def wait(self, predicate, timeout=40):
            if self.report['requests'] and self.report['requests'][-1]['path'] == AUTH_CANCEL:
                return d.OwnedSession.wait(self, predicate, timeout=min(timeout,40))
            return super().wait(predicate, timeout=timeout)

        def guard(self, route):
            if route.request.method == 'POST':
                path = urlsplit(route.request.url).path
                try:
                    require((path in PATHS or path == AUTH_CANCEL) and not any(v['path'] == path for v in self.report['requests']), 'Unapproved or duplicate POST')
                    require(sha(__file__) == self.script_sha and sha(self.lease_path) == self.lease_sha, 'Frozen script/lease changed')
                    if path not in ('/api/logout',AUTH_CANCEL):require(dt.datetime.now(dt.timezone.utc)<self.lease_expires, 'Root operation lease expired; only owned close permitted')
                    state = self.state()
                    if path == '/api/login':
                        require(state == self.root_offline or all(state[k] == self.root_offline[k] for k in
                                ('mode', 'epoch', 'retry', 'phase', 'connected', 'ready', 'world', 'pending', 'transport')),
                                'Login no longer matches exact leased offline')
                        self.owned_context = dict(epoch=state['epoch']+1, retry=state['retry'], last_close=deepcopy(state['transport']['last_close']))
                    elif path == '/api/characters/select':
                        self.accept_authentication(state)
                    elif path == AUTH_CANCEL:
                        require(self.report.get('auth_cancel_attempted') is True, 'Cancel is only an explicit cleanup intent')
                        proof = self.accept_authentication(state, cleanup=True)
                        require(route.request.post_data_json == dict(epoch=state['epoch'],selection_id=proof['selection_id']), 'Stale selection cancel')
                        self.closing = dict(epoch=state['epoch'],retry=state['retry'],roles=['login','manager'])
                    elif path == '/api/logout':
                        self.exact(state, self.owned_context, online=False)
                        require(state['connected'] and state['phase'] == 'online' and state['world'] is not None, 'No unowned/offline logout')
                        zones = state['transport']['zone_connections']
                        require(zones == (1 if state['phase'] == 'online' else 0), 'Closing zone identity differs')
                        self.closing = dict(epoch=state['epoch'], retry=state['retry'],
                                            roles=['login', 'manager', 'zone'] if zones else ['login', 'manager'])
                    else:
                        self.exact(state, self.owned_context)
                        self.pre_dispatch(state, path)
                        if path == '/api/resync':
                            self.recovery = dict(epoch=state['epoch']+1, retry=state['retry']+1,
                                last_close=dict(epoch=state['epoch'], complete=True, roles=['login', 'manager', 'zone']))
                except Exception as error:
                    self.armed = None
                    self.report['errors'].append(dict(type='SubsetOwnershipRejected', reason=str(error) if isinstance(error, AssertionError) else type(error).__name__))
                    self.save(); route.abort(); return
            return super().guard(route)

        def close(self):
            if not self.owned:
                return
            require(not self.report.get('auth_cancel_attempted') and not any(r['path'] in ('/api/logout',AUTH_CANCEL) for r in self.report['requests']), 'Close already attempted; never retry')
            self.armed = None
            current = self.state()
            if current['phase'] == 'selecting':
                proof = self.accept_authentication(current, cleanup=True)
                body = dict(epoch=current['epoch'],selection_id=proof['selection_id'])
                self.report['auth_cancel_attempted'] = True; self.save()
                self.write(AUTH_CANCEL, body, lambda: self.page.evaluate('body => worldPreview.live.disconnect(body)',body))
            else:
                self.write('/api/logout', {}, lambda: self.page.evaluate('() => worldPreview.live.disconnect()'))
            state = self.wait(lambda s: s['phase'] == 'offline' and not s['connected'])
            self.report['terminal_state'] = deepcopy(state); self.save()
            c = self.closing
            require(state['epoch'] == c['epoch']+1 and state['retry'] == c['retry'] and state['world'] is None
                    and state['pending'] is None and not state['ready'] and state['transport']['zone_connections'] == 0
                    and state['transport']['last_close'] == dict(epoch=c['epoch'], complete=True, roles=c['roles'])
                    and not state['transport']['handoffs'], 'Exact final owned close mismatch')
            self.owned = False
            self.report.update(ended_offline=True, normal_close_verified=True, exact_close_verified=True); self.save()
    return SubsetSession


CANDIDATES = r'''(options={}) => {
 options=options||{};
 const allowPending=options.allowPending===true;
 const w=worldPreview,selection=memberSelectionUI.snapshot(),planOptions={route:'astar',maxSteps:4,maxNativeSteps:4};
 if(w.liveWorld.map!=='023'||selection.mode!=='subset'||selection.actors.map(a=>a.slot).join(',')!=='0,1')throw Error('Normal digit5 subset missing');
 if(!allowPending&&w.live.pending.size||[w.sim.player,...w.sim.pets].some(a=>a.action||a.route.length||a.segment))throw Error('Current actors not idle');
 const p=w.sim.player.cell,rows=[];
 for(const [dx,dy] of [[1,0],[0,1],[-1,0],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1],[2,0],[0,2],[-2,0],[0,-2]]){
  const goal={x:p.x+dx,y:p.y+dy},plan=w.planSelectedMove(goal,selection,planOptions);
  let safe=plan.status==='ok'&&plan.subset&&!plan.shortened&&plan.actors.length===2&&(__INTERIOR__)(w,plan);
  if(safe)for(const a of plan.actors){
   const local=[w.sim.player,...w.sim.pets].find(v=>v.serverSlot===a.slot),m=w.live.motion.get(a.slot),to={x:a.target[0],y:a.target[1]};
   const actual=w.nav.findNative(local.cell,to,a.slot?1:0),reported=w.nav.findNative({x:m.cell[0],y:m.cell[1]},to,a.slot?1:0);
   if(actual.status!=='ok'||reported.status!=='ok'||actual.path.length<2||actual.path.length>5||reported.path.length>5||a.target[0]===m.cell[0]&&a.target[1]===m.cell[1])safe=false;
   // Permit bounded retreat from already-near observations without approaching
   // them; retain6-cell clearance for far observations. This is a driver
   // choice, not an assertion about original AI range or future monster motion.
   for(const e of Object.values(options.entities||w.liveWorld.entities))if(e.kind===4&&e.status!==1&&e.hp!==0)
    for(const path of [actual.path,reported.path])for(const node of path)for(const cell of [e.cell,e.target||e.cell])
     {const distance=Math.max(Math.abs(node.x-cell[0]),Math.abs(node.y-cell[1])),startDistance=Math.max(Math.abs(path[0].x-cell[0]),Math.abs(path[0].y-cell[1]));if(distance===0||distance<Math.min(6,startDistance))safe=false;}
  }
  rows.push({goal,plan,safe});
 }
 return {selection,epoch:w.live.epoch,collision:w.nav.collisionRevision,rows};
}'''


def preflight(a, d):
    require(a.execute and a.gateway_pid > 1, 'Explicit --execute and attested gateway PID required')
    for key in ('baseline', 'proof', 'lease', 'runtime'):
        require(sha(getattr(a, key)) == getattr(a, key+'_sha256'), 'Pinned input SHA differs: '+key)
    baseline_bytes=Path(a.baseline).read_bytes()
    if Path(a.baseline).suffix=='.gz':baseline_bytes=gzip.decompress(baseline_bytes)
    require(hashlib.sha256(baseline_bytes).hexdigest() == BASE_SHA, 'Only root-reviewed T1033 actual01 uncompressed report accepted')
    baseline, proof, lease, runtime = (read(getattr(a, key)) for key in ('baseline', 'proof', 'lease', 'runtime'))
    require(proof['status'] == 'verified_zero_move_group_preference_and_recall_recovery'
            and proof['report_sha256'] == BASE_SHA and proof['source_commit'] == baseline['source_commit']
            and proof['complete_assets_vitals_equal'] and proof['original_lifecycle_replayed'] and proof['subset_move_count']==0
            and proof['normal_close_verified'] and baseline['normal_close_verified'] and baseline['ended_offline'], 'Independent baseline root proof missing')
    states = [v['state'] for v in baseline['steps'] if v['step'] == 'final_assets']
    require(len(states) == 1 and states[0]['epoch'] == 709, 'Unique root-verified final_assets709 required'); reference = states[0]
    scope(d, reference)
    backend = {'gateway/'+p.name: sha(p) for p in (ROOT/'gateway').glob('*.py')}
    backend['gateway/cipher-table.json'] = sha(ROOT/'gateway/cipher-table.json')
    require(sha(ROOT/'assets-manifest.json')==runtime['manifest_sha256'], 'Root asset manifest changed')
    require(runtime['source_sha256'] == backend, 'Loaded backend source manifest differs')
    require(runtime['driver_source_sha256'] == d.source_hashes(EXTRA), 'Final full product/driver source manifest differs')
    require({'index.html', 'world-player.js', 'live-connection.js', 'navigation.js', 'member-selection-ui.js'} <= set(runtime['http_sha256']), 'Critical served frontend pins missing')
    expected = dict(owner='root', status='active', character=CHARACTER, slot=2, gateway_pid=a.gateway_pid,
                    source_commit=runtime['source_commit'], runtime_sha256=a.runtime_sha256,
                    baseline_sha256=a.baseline_sha256, proof_sha256=a.proof_sha256, script_sha256=sha(__file__),
                    purpose='T1033 one subset move', max_move_members=1)
    require(all(lease.get(k) == v for k, v in expected.items()) and runtime['gateway_pid'] == a.gateway_pid,
            'Exclusive root lease does not bind final runtime/script/baseline/PID')
    now = dt.datetime.now(dt.timezone.utc)
    require(0 <= (now-dt.datetime.fromisoformat(runtime['attested_at_utc'])).total_seconds() <= 120
            and now < dt.datetime.fromisoformat(lease['expires_at_utc']), 'Fresh root runtime/lease required')
    for name, item in runtime['assets'].items():
        p = ROOT/'web'/name
        require(p.is_file() and sha(p) == item['sha256'] and p.stat().st_size == item['bytes'], 'Frozen cache differs')
    return reference, lease, runtime


def run(a):
    auth_journal = ROOT/'var/standalone-events.ndjson'
    auth_journal_offset = auth_journal.stat().st_size
    if auth_journal_offset:
        with auth_journal.open('rb') as stream:
            stream.seek(auth_journal_offset-1)
            require(stream.read(1) == b'\n', 'Authentication journal starts at an incomplete line')
    d, growth = helpers(); reference, lease, runtime = preflight(a, d)
    # The only direct HTTP is read-only preflight after explicit execution.
    import urllib.request
    def get(path):
        require(isinstance(path, str) and not path.startswith('//') and '://' not in path and '..' not in path.split('/'), 'Local runtime path required')
        return urllib.request.urlopen(d.ORIGIN+'/'+path.lstrip('/'), timeout=10).read()
    require(runtime['http_sha256'], 'Root HTTP manifest required')
    for path, value in runtime['http_sha256'].items():
        require(hashlib.sha256(get(path)).hexdigest() == value, 'Loaded HTTP resource differs')
    fresh = json.loads(get('/api/state')); expected_offline = runtime['offline_state']
    require(all(fresh[k] == expected_offline[k] for k in ('mode', 'epoch', 'retry', 'phase', 'connected', 'ready', 'world', 'pending', 'transport'))
            and fresh['phase'] == 'offline' and not fresh['connected'] and not fresh['ready'] and fresh['world'] is None
            and fresh['pending'] is None and fresh['transport']['zone_connections'] == 0 and not fresh['transport']['handoffs'], 'Fresh leased offline differs')
    require(lease['before_offline_epoch'] == fresh['epoch'] and lease['before_owned_close'] == fresh['transport']['last_close'], 'Lease offline predecessor differs')
    out = Path(a.output).resolve(); require(not out.exists(), 'Output must be new'); out.mkdir(parents=True)
    raw = ROOT/'var/transition-packets.ndjson'; offset = raw.stat().st_size
    report = dict(status='running', actual_game_server=True, synthetic_events=False, source_commit=runtime['source_commit'],
                  gateway_pid_attested=a.gateway_pid, script_sha256=sha(__file__), baseline_sha256=a.baseline_sha256,
                  proof_sha256=a.proof_sha256, runtime_sha256=a.runtime_sha256, lease_sha256=a.lease_sha256,
                  ended_offline=False, save_claim=False, raw_offset=offset,
                  limits=['One208 summon; at most one73+74 subset; one recall to1; one owned resync; one logout.',
                          'Each member max4 native/local/reported steps; no72/98/7A/economy/revival/retry.',
                          'All owner/six-pet assets and vitals preserved; only raw-proved placement/budget/time/effect expiry.'])
    def rows():
        require(raw.stat().st_size >= offset, 'Original RX capture truncated')
        with raw.open('rb') as f:
            f.seek(offset); data = f.read()
        return d.safe_rows([json.loads(line) for line in data[:data.rfind(b'\n')+1].splitlines() if line])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        x = session_type(d)(browser.new_page(viewport={'width': 1440, 'height': 1100}), out, report, extra_sources=EXTRA)
        x.auth_journal = auth_journal; x.auth_journal_offset = auth_journal_offset
        report['auth_journal_start_offset'] = auth_journal_offset
        x.root_offline = deepcopy(fresh); x.script_sha = sha(__file__); x.lease_path = a.lease; x.lease_sha = a.lease_sha256; x.lease_expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
        counts = deepcopy(BASE_COUNTS); trusted = None; active = False; approved_row = None
        def check(s, label, *, previous=None, cross=False, transfer=False, before_key='1:1', after_key='1:1'):
            require(not report['errors'], 'Prior browser/guard error; no further business action')
            x.exact(s, x.owned_context); scope(d, s, active=active)
            require(d.writes(s) == counts, 'Exact original write budget differs; no additional business action')
            authority = original_owner(d, s, rows())
            observation = compare(d, growth, previous or trusted, s, before_key=before_key, after_key=after_key, cross=cross, transfer=transfer)
            report.setdefault('checks', []).append(dict(step=label, authority=authority, asset_proof=observation)); x.save()
            return s
        def pre_dispatch(s, path):
            x.snapshot('dispatch_'+path.rsplit('/',1)[-1],s)
            check(s, 'dispatch:'+path, before_key='0:0' if active else '1:1', after_key='0:0' if active else '1:1')
            if path == '/api/move-members':
                # Our own transport reservation may already exist, but no body
                # has crossed the intercepted POST. Recheck fresh safety now.
                current = x.page.evaluate(CANDIDATES.replace('__INTERIOR__', d.INTERIOR_PARTY), dict(allowPending=True,entities=s['world']['entities']))
                require(current['epoch'] == s['epoch'] and approved_row is not None and any(
                    row['safe'] and row['goal'] == approved_row['goal'] and row['plan']['actors'] == approved_row['plan']['actors']
                    for row in current['rows']), 'Frozen subset candidate is no longer currently safe')
                report['dispatch_candidate_check'] = current; x.save()
        x.pre_dispatch = pre_dispatch
        try:
            p = x.page; p.goto(d.ORIGIN+'/', wait_until='domcontentloaded')
            p.wait_for_function('!!window.worldPreview?.live&&!!window.memberSelectionUI&&!!window.petUI')
            x.select_owned_character(2, CHARACTER); s = x.wait(d.ready); x.snapshot('fresh_entry', s)
            trusted = deepcopy(reference); check(s, 'fresh_entry', cross=True)
            require(original_owner(d, s, rows())['entry_cell'] == reference['world']['player']['cell'], 'Initial saved owner cell changed')
            d.preparation_lifecycle(s, [v for v in rows() if v['received_ms']<=s['bridge_ms']]); trusted = deepcopy(s)
            x.panel('pets'); p.locator('#pet-summon-source').select_option('1'); p.locator('#pet-summon-target').select_option('0')
            before = x.snapshot('before_summon'); check(before, 'before_summon')
            body = dict(epoch=before['epoch'], pocket_slot=1, active_slot=0, expected_source=scope(d, before), expected_target=None)
            life = d.preparation_lifecycle(before, [v for v in rows() if v['received_ms']<=before['bridge_ms']]); start = len(rows())
            d.positive_once(x, '/api/pets/summon', body, '#pet-summon-confirm'); rid = report['requests'][-1]['body']['request_id']
            s = x.wait(lambda v: d.pet_terminal(v, rid), timeout=15); x.snapshot('summon_result', s)
            report['summon_proof'] = lifecycle(d, before, s, body, rid, life, [v for v in rows() if before['bridge_ms']<v['received_ms']<=s['bridge_ms']], summon=True)
            active = True; counts['zone:send:141'] = 1
            check(s, 'summoned', previous=before, transfer=True, after_key='0:0'); trusted = deepcopy(s)
            # Normal number selection and visible normal save action only. No direct storage write.
            p.wait_for_function('worldPreview.memberContext().ready&&!worldPreview.live.pending.size&&[worldPreview.sim.player,...worldPreview.sim.pets].every(a=>!a.action&&!a.route.length&&!a.segment)')
            p.evaluate('document.activeElement?.blur()'); p.keyboard.press('5')
            selected = p.evaluate('memberSelectionUI.snapshot()')
            require(selected['mode'] == 'subset' and [r['slot'] for r in selected['actors']] == [0, 1], 'Digit5 did not select owner+pet0')
            n = len(report['requests']); p.get_by_role('button', name='保存到组 5', exact=True).click()
            stored = p.evaluate('Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith("lrmm.member-groups.v1:")))')
            require(len(stored) == 1 and json.loads(next(iter(stored.values())))['groups'][4] == [0, 1], 'Normal group5 preference save missing')
            p.reload(wait_until='domcontentloaded'); p.wait_for_function('!!window.worldPreview?.live?.get&&!!window.memberSelectionUI&&!!window.petUI',timeout=15000); p.wait_for_function('worldPreview.live.ready&&memberSelectionUI.snapshot().mode==="all"')
            require(len(report['requests']) == n and p.evaluate('Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith("lrmm.member-groups.v1:")))') == stored, 'Save/refresh posted or lost preference')
            s = x.snapshot('saved_group5_refreshed'); x.shot('saved-group5-refreshed'); check(s, 'saved_group5_refreshed', before_key='0:0', after_key='0:0'); trusted = deepcopy(s)
            p.evaluate('document.activeElement?.blur()'); p.keyboard.press('5')
            diagnostic = p.evaluate(CANDIDATES.replace('__INTERIOR__', d.INTERIOR_PARTY), {}); report['candidates'] = diagnostic; x.save()
            row = next((v for v in diagnostic['rows'] if v['safe']), None)
            if row is None:
                report['zero_move_reason'] = 'No fresh interior4-step candidate; no movement attempted'
            else:
                approved_row = deepcopy(row)
                before = x.snapshot('before_subset'); check(before, 'before_subset', before_key='0:0', after_key='0:0')
                actors = row['plan']['actors']; target = deepcopy(actors[0]['target'])
                require([r['slot'] for r in actors] == [0, 1] and actors[1]['target'] == [target[0]-1, target[1]], 'T1027 owner+pet0 formation differs')
                for actor in actors:
                    require(actor['generation'] == next(m['generation'] for m in before['latest'] if m['slot'] == actor['slot']), 'Frozen actor generation changed')
                untouched = {m['slot']: deepcopy(m) for m in before['latest'] if m['slot'] not in (0, 1)}
                start = len(rows()); body = dict(epoch=before['epoch'], actors=actors)
                reply = x.write('/api/move-members', body, lambda: p.evaluate('g=>worldPreview.commandSelected(g,{route:"astar",maxSteps:4,maxNativeSteps:4})', row['goal']))
                require(reply.get('epoch') == before['epoch'] and reply.get('written_slots') == [0, 1] and reply.get('atomic') is False, 'Subset write receipt differs; no retry')
                s = x.wait(lambda v: v['epoch'] == before['epoch'] and d.ready(v) and v['pending'] is None and all(any(m['slot'] == a['slot'] and m['generation'] == a['generation'] and m['target'] == a['target'] and m.get('request_id') == reply['request_id'] for m in v['latest']) for a in actors), timeout=30)
                p.wait_for_function('worldPreview.moveProgress()==="reached"', timeout=30000)
                s = x.snapshot('after_subset'); x.shot('subset-local-complete'); counts.update({'zone:send:115': 1, 'zone:send:116': 1})
                check(s, 'after_subset', before_key='0:0', after_key='0:0')
                require({m['slot']: m for m in s['latest'] if m['slot'] not in (0, 1)} == untouched, 'Unselected motion changed')
                from protocol import decode_update
                updates = [(r, decode_update(bytes.fromhex(r['data']))) for r in rows() if r['epoch'] == before['epoch'] and before['bridge_ms']<r['received_ms']<=s['bridge_ms']]
                updates = [(r, v) for r, v in updates if v is not None]
                require(len(updates) == 2, 'Exactly one original75 and76 required')
                for actor in actors:
                    matches = [(r, v) for r, v in updates if v['slot'] == actor['slot'] and v['target'] == actor['target']]
                    require(len(matches) == 1, 'Unique original target/slot proof missing')
                    latest = next(m for m in s['latest'] if m['slot'] == actor['slot'])
                    require(latest['generation'] == actor['generation'] and latest['cell'] == matches[0][1]['cell'] and not latest.get('position_requires_resync')
                            and (actor['slot'] != 0 or latest['position_valid']), 'Original response/current generation differs')
                report['movement'] = dict(body=body, reply=reply, original_updates=updates, local_completion=True, unselected_motion_unchanged=True,
                    pet_position_valid_note='Moving76 may have C!=T and position_valid=false; original76 target and local completion are separate proofs')
                trusted = deepcopy(s)
            # No retry or substituted movement. Even zero-move success restores pocket1 once.
            x.panel('pets'); p.locator('#pet-recall-source').select_option('0')
            before = x.snapshot('before_recall'); check(before, 'before_recall', before_key='0:0', after_key='0:0')
            require(next(i for i in range(20) if '1:'+str(i) not in before['world']['pets']) == 1, 'First empty pocket is not1')
            body = dict(epoch=before['epoch'], active_slot=0, expected_source=scope(d, before, active=True))
            life = d.preparation_lifecycle(before, [v for v in rows() if v['received_ms']<=before['bridge_ms']]); start = len(rows())
            d.positive_once(x, '/api/pets/recall', body, '#pet-recall-confirm'); rid = report['requests'][-1]['body']['request_id']
            s = x.wait(lambda v: d.pet_terminal(v, rid), timeout=15); x.snapshot('recall_result', s)
            report['recall_proof'] = lifecycle(d, before, s, body, rid, life, [v for v in rows() if before['bridge_ms']<v['received_ms']<=s['bridge_ms']], summon=False)
            active = False; counts['zone:send:140'] = 1
            check(s, 'recalled', previous=before, transfer=True, before_key='0:0'); trusted = deepcopy(s)
            saved_target = next(m['target'] for m in s['latest'] if m['slot'] == 0)
            s = d.positive_resync(x, s, 'recovered'); x.exact(s, x.recovery); x.owned_context = deepcopy(x.recovery)
            counts = deepcopy(BASE_COUNTS); check(s, 'recovered', cross=True)
            d.preparation_lifecycle(s, [v for v in rows() if v['received_ms']<=s['bridge_ms']])
            require(original_owner(d, s, rows())['entry_cell'] == saved_target, 'Original recovery66 owner saved position differs')
            report.update(recall_and_recovery_assets_verified=True, saved_owner_cell=saved_target,
                          save_scope='All six pocket rows/full assets after one owned resync and exact owner cell; no general active-pet rollback claim')
            trusted = deepcopy(s); x.snapshot('final_assets', s); x.shot('final-recovered-assets')
            require(d.source_hashes(EXTRA) == x.source and not report['errors'], 'Source/browser error before close')
            x.close()
            expected = list(PATHS)
            if row is None:
                expected.remove('/api/move-members')
            require([r['path'] for r in report['requests']] == expected, 'Unexpected final HTTP sequence')
            report['status'] = 'observed_subset_requires_root_review' if row else 'no_safe_move_recalled_requires_root_review'
        except Exception as error:
            report.update(status='stopped_requires_root_review', failure=d.safe_failure(error))
            try:
                x.snapshot('failed_current')
            except Exception:
                pass
        finally:
            try:
                if x.owned:
                    if any(r['path'] in ('/api/logout',AUTH_CANCEL) for r in report['requests']):
                        report['cleanup_error'] = 'SentLogoutUnverifiedNoRetry'
                    else:
                        x.close()
            except Exception as error:
                report['cleanup_error'] = d.safe_failure(error)
            try:
                captured = ''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows()).encode()
                (out/'packets.ndjson').write_bytes(captured); report['raw_sha256'] = hashlib.sha256(captured).hexdigest()
            except Exception as error:
                report['raw_capture_error'] = d.safe_failure(error)
            x.save(); browser.close()
    return 0 if report['status'] in ('observed_subset_requires_root_review', 'no_safe_move_recalled_requires_root_review') and report['ended_offline'] and not report.get('raw_capture_error') else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description='T1033 fixed root-only subset movement; no actions without --execute')
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--gateway-pid', type=int)
    for key in ('baseline', 'proof', 'lease', 'runtime'):
        parser.add_argument('--'+key); parser.add_argument('--'+key+'-sha256')
    parser.add_argument('--output')
    a = parser.parse_args(argv)
    if not a.execute:
        parser.error('--execute is required; no action was performed')
    require(all(getattr(a, key) is not None for key in ('gateway_pid', 'baseline', 'baseline_sha256', 'proof', 'proof_sha256', 'lease', 'lease_sha256', 'runtime', 'runtime_sha256', 'output')), 'All root-frozen inputs required')
    return run(a)


if __name__ == '__main__':
    raise SystemExit(main())
