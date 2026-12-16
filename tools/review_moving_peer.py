"""Replay 7ap through 7ar from private, bounded local evidence. No network or raw output."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_gate_ready import roster
from review_pet_entry_frames import STATS
from review_tree_survey import LOG_ROOT, versions

MEET = [117, 99]
STEP = [125, 99]
SOURCES = {
    '7ar-01': ('ab12f29c', {'D': (474394954, 270, 274)}),
    '7ar-02': ('ab12f29c', {'D': (481668137, 275, 279)}),
    '7ap-01': ('3aaf91f9', {'A': (3261914362, 2096, 2103), 'D': (455105424, 260, 264)}),
    '7aq-01': ('72729875', {'A': (3287256618, 2104, 2108), 'D': (465538952, 265, 269),
                            'E': (309096597, 167, 171)}),
}
ROOTS = {'A': LOG_ROOT, 'D': LOG_ROOT/'client-7-10/founder/runtime',
         'E': LOG_ROOT/'client-7-10/outside/runtime'}


def rows(events, kind, seat=None):
    return [r for r in events if r.get('kind', r.get('type')) == kind
            and (seat is None or r['seat'] == seat)]


def read(run, *, source=None):
    version, seats = SOURCES[run] if source is None else source
    pages = [json.loads(line) for line in (ROOT/f'multi-{run}/timeline.ndjson').read_text().splitlines()]
    check({r['seat'] for r in pages} == seats.keys(), 'seats')
    logs = {}
    for seat, (offset, first, last) in seats.items():
        start, = rows(pages, 'start', seat)
        versions(start, version)
        for file in ('remote-presence.js', 'live-connection.js', 'social-ui.js'):
            raw = subprocess.check_output(['git', 'show', version+':web/'+file], cwd=ROOT.parent)
            check(sha256(raw).hexdigest() == start['web'][file], 'components')
        script = ('tests/browser/interrupt_walk.py' if run == '7ap-01' and seat == 'A'
                  else 'gateway/standalone.py')
        raw = subprocess.check_output(['git', 'show', version+':'+script], cwd=ROOT.parent)
        check(start['entry_script'] == script and start['entry_sha'] == sha256(raw).hexdigest(), 'gateway')
        log = logs[seat] = []
        with (ROOTS[seat]/'standalone-events.ndjson').open('rb') as stream:
            stream.seek(offset)
            for line in stream:
                event = json.loads(line)
                check(first <= event['epoch'] <= last, 'window')
                log.append(event)
                if event['epoch'] == last and event.get('phase') == 'offline':
                    break
        check(log[-1]['epoch'] == last and log[-1].get('phase') == 'offline', 'exit')
        release, = rows(pages, 'released', seat)
        safe, = rows(pages, 'safety', seat)
        check(safe['same_journals'] and release['epoch'] == last-1, 'lease')
        exits = [r for r in rows(pages, 'audit', seat) if r['phase'] == 'offline']
        check(len(exits) == sum(r['path'] == 'api/logout' for r in rows(pages, 'request', seat))
              and exits and all(not r['pending'] and not r['connections'] for r in exits), 'disconnection')
        for audit in rows(pages, 'audit', seat):
            if audit['phase'] != 'online':
                continue
            tag = audit['tag']
            state = snapshot(f'{run}/{seat}-{tag}')
            expected = (0, 0)
            if run == '7aq-01' and tag in ('during','received','result','aged'):
                expected = (int(seat == 'A'), int(seat == 'D'))
            check(tuple(state['packet_counts'].get(f'zone:{direction}:201',0)
                        for direction in ('send','receive')) == expected, 'party traffic')
        check(not any(e['type'] in ('attack_requested', 'combat', 'map_leave', 'pickup_requested')
                      for e in log), 'unexpected action')
        check(not any(e['kind'] in ('pageerror', 'consoleerror', 'error') for e in pages), 'page')
        for s in rows(pages, 'social', seat):
            check(not s['party_size'] and not s['party_messages'] and not s['offers']
                  and s['trade'] in (None, 'idle'), 'private activity')
    return pages, logs


def http(pages, seat, actions, failed=False):
    expected = []
    for session in actions:
        expected += ['login', 'characters/select', *session, 'logout']
    sent = [r['path'] for r in rows(pages, 'request', seat)]
    replies = [(r['path'], r['status']) for r in rows(pages, 'response', seat)]
    check(sent == ['api/'+a for a in expected], 'posts')
    failures = rows(pages, 'requestfailed', seat)
    check([r['path'] for r in failures] == (['api/move'] if failed else [])
          and len(rows(pages, 'denied', seat)) == int(failed), 'intercept')
    if failed:
        del sent[3]
    check(replies == [(a, 200) for a in sent], 'responses')


def frames(pages, log):
    samples = {(r['seat'], r['tag']): r for r in rows(pages, 'display')}
    for k, tag, keys in [('A', 'after', ['2096-4', '2098-9', '2099-13']),
                         ('A', 'final', ['2099-13', '2101-18']), ('D', 'final', ['260-4', '262-9'])]:
        sample = samples[k, tag]
        edges = sample['edges']
        check(not sample['errors'] and [e['key'] for e in edges] == [x for i in keys for x in ('wait', i)]
              and all(not e['stale'] and e['frames'] and
                      (e['usable'] is None if e['key'] == 'wait' else e['usable'] == e['start'])
                      for e in edges), 'frame boundaries')
    wait, ready = samples['A', 'after']['edges'][-2:]
    check(wait['frames'] == 136 and round(ready['start']-wait['start'], 1) == 2333.7, 'local recovery')
    events = samples['D', 'final']['events']
    visible = [e for e in events if e[7]]
    check([e[0] for e in visible] == [1378, 1595, 1734, 2805], 'ghost')
    check([e[0] for e in events if 1378 < e[0] < 2613] == [1595, 1596, 1734, 2556], 'absence')
    check(round(visible[2][1]-next(e[1] for e in events if e[0] == 1596), 1) == 2294.5, 'gap')
    for event, start, actor in zip(visible, (113, 117, 127, 233), (1, 1, 5, 9)):
        group = [e['entity'] for e in log if start <= e['id'] < start+4]
        expected = [[e['key'], e['entry_generation'], actor+i, e['cell'], e.get('target')]
                    for i, e in enumerate(group)]
        check(len(group) == 4 and sorted(expected) == event[7] and event[2] and event[5] == 1, 'actor')


def pet_vitals(state):
    world = state['world']
    check(world['pets_snapshot_complete'] and len(world['pets']) == 23, 'pet roster')
    check([m['slot'] for m in state['latest']] == [0,1,2,3], 'motion slots')
    for slot, (resource, hp, mp, max_hp, max_mp) in enumerate(STATS):
        pet = world['pets'][f'0:{slot}']
        motion = state['latest'][slot+1]
        check(pet['resource'] == resource and pet['slot'] == slot and pet['storage'] == 0
              and motion['generation'] == pet['generation'], 'pet binding')
        if motion.get('position_source') == 'wire_76':
            check('active_slot' not in motion and motion['position_valid'] is False, 'motion only')
        else:
            check(motion.get('position_source') == 'owner_stationary_report'
                  and motion.get('active_slot') == slot and motion['position_valid'] is True, 'entry position')
        check(pet['stats_current'] and pet['stats'][10:14] == [hp,mp,max_hp,max_mp]
              and pet['hp'] == hp and pet['max_hp'] == max_hp, 'pet vitals')


def interrupt(pages, logs):
    http(pages, 'A', [['move']*9, ['move'], []])
    http(pages, 'D', [[], []])
    a, d = logs['A'], logs['D']
    b = snapshot('8bk-01/A-final')
    entries = [(2096, 4, '057', [177, 84], 'first'), (2098, 9, '057', MEET, 'before'),
               (2099, 13, '057', MEET, 'after'), (2101, 18, '057', MEET, 'final')]
    states = {tag: snapshot('7ap-01/A-'+tag) for tag in ('first','met','before','after','refreshed','final')}
    roster(a, states, entries)
    for tag, state in states.items():
        pet_vitals(state)
        expected = deepcopy(b)
        if tag not in ('first', 'met'):
            expected['world']['player']['cell'] = MEET
        compare('A', expected, state)
    for tag in ('wait', 'before', 'after', 'refreshed', 'left', 'final'):
        compare('D', snapshot('8az-02/D-final'), snapshot('7ap-01/D-'+tag))
    requests = rows(a, 'request')
    routes = rows(pages, 'route')
    check(len(requests) == len(routes) == 10 and not rows(d, 'request'), 'move count')
    check([e['targets'][0] for e in requests] == [[169,89],[161,94],[157,95],[149,96],[141,98],
          [133,99],STEP,[118,99],MEET,STEP], 'route')
    for i, (post, req) in enumerate(zip(routes, requests)):
        check(post['epoch'] == req['epoch'] == (2096 if i < 9 else 2098)
              and req['slots'] == [0,1,2,3] and post['actors'] == [
                  dict(slot=j, generation=j, target=t) for j,t in enumerate(req['targets'])], 'formation')
    for kind in ('wire_update', 'update'):
        check([(e['request_id'],e['slot'],e['target']) for e in rows(a, kind)] ==
              [(req['id'],j,t) for req in requests for j,t in enumerate(req['targets'])
               if req['id'] != 427 or j == 0], 'partial movement')
    fault, = rows(a, 'fault')
    wire = rows(a, 'wire_update')[-1]
    check(fault['action'] == 'test_disconnect_after_owner_echo' and fault['outage_ms'] == 1500
          and fault['waiting_slots'] == [1,2,3] and fault['request_id'] == 427
          and wire['id'] < fault['id'] < rows(a, 'update')[-1]['id'], 'one fault')
    reconnect, = [e for e in rows(a, 'phase') if e['phase'] == 'reconnecting']
    online, = [e for e in rows(a, 'phase') if e['phase'] == 'online' and e['epoch'] == 2099]
    check(round(online['bridge_ms']-reconnect['bridge_ms'], 2) == 2264.13, 'recovery')
    check([(e['arrived'], e['changed'], e['enabled']) for e in rows(pages, 'walkend')] ==
          [(True,False,True), (False,True,True)], 'no continuation')
    check([e['id'] for e in rows(d, 'entity_removed')] == [122,123,124,125,132,133,134,135], 'removals')
    for n, target in enumerate(requests[-1]['targets']):
        key = str((n-1)%4)+':24'
        group = [e for e in d if e.get('entity', e).get('key') == key]
        check([e['id'] for e in group] == [113+n,117+n,122+n,127+n,132+n], 'lifetime')
        check([e.get('entity', e)['entry_generation'] for e in group] == [18+n]*3+[22+n]*2, 'generation')
        moving = group[1]['entity']
        check(moving['deadline'] == wire['deadline'] and moving['target'] == target
              and group[3]['entity']['cell'] == MEET and not group[3]['entity'].get('target'), 'remote')
    frames(pages, d)


def invite(pages, logs):
    http(pages, 'A', [['party'], []])
    http(pages, 'D', [['move', 'move'], []], failed=True)
    http(pages, 'E', [[], []])
    popup, = rows(pages, 'popup')
    updated, = rows(pages, 'updated')
    move, = rows(pages, 'route')
    attempt, = rows(pages, 'intent')
    failed, = rows(pages, 'requestfailed')
    check(popup['mono'] < move['mono'] < failed['mono'] < updated['mono'] < attempt['mono']
          and attempt['action'] == 'invite' and attempt['to'] == 'D' and attempt['seat'] == 'A', 'sequence')
    check(popup['trade'] and not updated['trade'] and updated['target'] == STEP
          and all(popup[key] == updated[key] for key in ('seat','epoch','entry','actor','appearance','cell')),
          'menu identity')
    request, = rows(logs['D'], 'request')
    wire, = rows(logs['D'], 'wire_update')
    check(move['actors'] == [dict(slot=0, generation=0, target=STEP)]
          and request['targets'] == [STEP] and wire['request_id'] == request['id']
          and wire['cell'] == MEET and wire['target'] == STEP, 'one allowed step')
    for k in 'AE':
        check(not rows(logs[k], 'request'), 'observer walk')
        entity, = [r['entity'] for r in rows(logs[k], 'entity')
                   if r['entity']['kind'] == 3 and r['entity'].get('target') == STEP]
        check(entity['deadline'] == wire['deadline'] and entity['cell'] == MEET, 'seen step')
        if k == 'A':
            check(entity['id'] == popup['actor'] and entity['entry_generation'] == popup['appearance'],
                  'seen target')
    check([(r['seat'], r['party_op'], r['party_invite']) for r in rows(pages, 'social')
           if r['event'] == 'party_state'] == [('A','sending',False), ('A','sent_unconfirmed',False),
                                               ('D',None,True)], 'party events')
    for k, prior in zip('ADE', ('7ap-01/A-final', '7ap-01/D-final', '8bd-02/E-final')):
        before = snapshot(prior)
        compare(k, before, snapshot('7aq-01/'+k+'-initial'))
        if k == 'D':
            before['world']['player']['cell'] = STEP
        compare(k, before, snapshot('7aq-01/'+k+'-relog'))
        answers = rows(pages, 'answer', k)
        check([r['tag'] for r in answers] == ['initial','guard','received' if k=='D' else 'during',
                                               'result','aged','relog'], 'answer sample')
        for i, r in enumerate(answers):
            incoming = k == 'D' and 2 <= i <= 4
            outgoing = k == 'A' and 2 <= i <= 4
            check(r['seen'] == sorted(set('ADE')-{k}) and not r['overflow'] and r['journals']
                  and (r['shown'] or (k == 'A' and i == 1)), 'visibility')
            check(r['pageInvite'] == r['fromA'] == r['notice'] == bool(r['ticket']) == incoming
                  and r['buttons'] == (['accept','decline'] if incoming else []), 'privacy')
            check(r['operation'] == ('invite' if outgoing else None)
                  and r['status'] == ('sent_unconfirmed' if outgoing else None)
                  and not (r['expired'] or r['rejected'] or r['declined']), 'no reply')
            if incoming:
                check(r['ticket'] == answers[2]['ticket'] and r['peerGeneration'] == r['visibleA']
                      and r['left'] == [30,16,5][i-2] and r['until'] > r['bridge'], 'live ticket')
    check(not any(r['party_invite'] or r['party_op'] for r in rows(pages, 'social', 'E')), 'outsider')


def return_walk(pages, logs):
    log = logs['D']
    sent = [r['path'] for r in rows(pages, 'request')]
    session = ['api/login','api/characters/select','api/logout']
    check(sent == session[:2]+['api/move']+session[2:]+session, 'one attempt')
    check([(r['path'],r['status']) for r in rows(pages,'response')] ==
          [(path,200) for path in session*2], 'account requests')
    failed, = rows(pages,'requestfailed')
    check(failed['path'] == 'api/move' and not rows(pages, 'failure'), 'blocked browser response')
    before = snapshot('7aq-01/D-relog')
    for tag in ('initial','relog'):
        compare('D', before, snapshot('7ar-01/D-'+tag))
    if log[0]['epoch'] == 270:
        check(len(rows(pages, 'denied')) == 1 and not rows(pages, 'route')
              and not rows(log, 'request') and not rows(log, 'wire_update'), 'first attempt locally denied')
        check([r['tag'] for r in rows(pages,'warning')] == ['initial']*2+['lost']+['relog']*2
              and not any(r['warning'] or r['normal'] for r in rows(pages,'warning')), 'inactive panel')
        return
    check(not rows(pages, 'denied'), 'unexpected local refusal')
    route, = rows(pages, 'route')
    loss, = rows(pages, 'lost')
    target = [118,99]
    check(route['mono'] < loss['mono'] < failed['mono'] and loss['status'] == 200 and
          route['actors'] == [dict(slot=0,generation=0,target=target)], 'response intercepted')
    request, = rows(log, 'request')
    check(request['slots'] == [0] and request['targets'] == [target], 'gateway')
    for kind in ('wire_update','update'):
        echo, = rows(log, kind)
        check(echo['request_id'] == request['id'] and echo['epoch'] == request['epoch'] == 275
              and echo['slot'] == 0 and echo['cell'] == STEP and echo['target'] == target, 'echo')
    warnings = rows(pages, 'warning')
    check(len(warnings) == 8, 'both tabs')
    for i, r in enumerate(warnings):
        tag = ('initial','lost','refresh','final')[i//2]
        blocked = tag in ('lost','refresh')
        check(r['tag'] == tag and r['tab'] == ('party','trade')[i%2] and r['flat'] and
              not r['enabled'] and r['warning'] == blocked and r['normal'] == (not blocked and i%2 == 0)
              and (r['epoch'],r['entry']) == ((277,9) if tag=='final' else (275,4)), 'movement hint')
        state = snapshot('7ar-02/D-'+tag)
        expected = deepcopy(before)
        if tag == 'final':
            expected['world']['player']['cell'] = target
        compare('D', expected, state)
        actor, = state['latest']
        check(actor['target'] == (STEP if tag=='initial' else target), 'saved target')


def audit(runtime, *, tails=None):
    for run, validate, mutations in [
        ('7ap-01', interrupt, [
            ('A',432,'waiting_slots',[]), ('D',122,'entry_generation',22),
            ('D',117,'entity',{'key':'3:25'}), ('display', 'final', 'errors', [1])]),
        ('7aq-01', invite, [
            ('updated',None,'trade',True), ('updated',None,'appearance',99),
            ('answer','during','pageInvite',True), ('intent',None,'action','decline')]),
        ('7ar-01', return_walk, [('warning','lost','warning',True)]),
        ('7ar-02', return_walk, [
            ('lost',None,'status',500), ('warning','lost','enabled',1),
            ('warning','refresh','warning',False), ('D',105,'target',MEET)])]:
        pages, logs = read(run)
        validate(pages, logs)
        for source, marker, field, value in mutations:
            if source in logs:
                row = next(r for r in logs[source] if r['id'] == marker)
            else:
                row = next(r for r in rows(pages, source) if r.get('tag') == marker
                           and (source != 'answer' or r['seat'] == 'E'))
            previous = row[field]
            row[field] = value
            try:
                validate(pages, logs)
            except Mismatch:
                pass
            else:
                raise Mismatch('negative accepted')
            finally:
                row[field] = previous
        print(run, 'verified,', len(mutations), 'mutations rejected')
    if runtime:
        from review_tree_survey import review
        check((LOG_ROOT/'fare-journal.json').read_bytes() == (ROOT/'multi-9bk-01/return-receipt.json').read_bytes(),
              'return receipt')
        review(True, tails=tails if tails is not None else dict(A=2108,B=772,C=332,D=279,E=171))


if __name__ == '__main__':
    check(sys.argv[1:] in ([], ['--runtime']), 'arguments')
    audit(bool(sys.argv[1:]))
