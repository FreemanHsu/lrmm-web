"""Reconcile 7ac-01 visibility, the held pointer and both saves. Offline, aliases only."""
from copy import deepcopy
from itertools import groupby
import json

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest
from review_tree_contacts import LOG_ROOT


SEATS = {
    'A': ('9aw-01/A-final', 1951, 2, 'watch received left released reloaded return after'),
    'D': ('8an-01/D-final', 217, 13, 'away return after'),
}
MEET = [117, 99]


def peer_events(seat, key):
    directory = LOG_ROOT if seat == 'A' else LOG_ROOT / 'client-7-10/founder/runtime'
    with (directory / 'standalone-events.ndjson').open('rb') as stream:
        for line in stream:
            if b'"type":"entity"' not in line[:72] and b'"type":"entity_removed"' not in line[:72]:
                continue
            row = json.loads(line)
            entity = row.get('entity') or row
            if row['epoch'] == SEATS[seat][1] and entity.get('key') == key:
                yield row['type'], entity['entry_generation'], row['bridge_ms']


def sight(states, seat, other):
    name = states[other, 'initial']['world']['player']['name']
    found = {}
    for tag in ['initial', *SEATS[seat][3].split()]:
        entities = states[seat, tag]['world']['entities'].values()
        visible = [v for v in entities if v.get('kind') == 3 and v.get('name') == name]
        absent = tag in ('left', 'released', 'reloaded', 'away')
        check(len(visible) == int(not absent), 'peer visibility')
        if visible:
            found[tag] = visible[0]
    key = found['initial']['key']
    before, after = (18, 19) if seat == 'A' else (9, 42)
    for tag, peer in found.items():
        generation = after if tag in ('return', 'after') else before
        check((peer['key'], peer['entry_generation']) == (key, generation), 'peer incarnation')
    return key


def timing(rows, events):
    intent = one(rows, 'intent')
    check((intent['seat'], intent['action'], intent['to'], intent['epoch'], intent['entry']) ==
          ('D', 'invite', 'A', 217, 9), 'single invitation')
    screens = {r['tag']: r for r in matching(rows, 'answer', seat='A')}
    receipt = screens['received']
    hold, up = one(rows, 'hold'), one(rows, 'up')
    check(hold['seat'] == up['seat'] == 'A' and hold['epoch'] == up['epoch'] == 1951 and
          hold['ticket'] == receipt['ticket'] == 2 and receipt['left'] == 30, 'held answer')
    ready = [r['mono'] for r in rows if r['seat']=='A' and r.get('ready_edge') is True
             and r['epoch']==1951]
    check(len(ready) == 2 and ready[0] < screens['watch']['mono'] < intent['mono'] <
          receipt['mono'] < hold['mono'] < screens['left']['mono'] < up['mono'] <
          screens['released']['mono'] < ready[1] < screens['reloaded']['mono'] <
          screens['return']['mono'] < screens['after']['mono'], 'pointer and refresh')
    limit = receipt['until']
    start = limit - 30000
    check(intent['mono']*1000 < start < receipt['bridge'] < hold['mono']*1000, 'local clock')
    for seat, before, after in [('A', 18, 19), ('D', 9, 42)]:
        # A subsequent logout can also remove the new instance.
        seq = [item for item in events[seat]
               if item[2] <= one(rows, 'answer', seat=seat, tag='after')['bridge']]
        check([(kind, gen) for (kind, gen), _ in groupby(seq, key=lambda x: x[:2])] ==
              [('entity', before), ('entity_removed', before), ('entity', after)], 'departure')
        check([x[2] for x in seq] == sorted(x[2] for x in seq), 'event order')
        removed, = [ms for kind, _, ms in seq if kind == 'entity_removed']
        back = min(ms for _, gen, ms in seq if gen == after)
        check(hold['mono']*1000 < removed < screens['left']['mono']*1000 and
              screens['reloaded']['mono']*1000 < back < limit < screens['after']['bridge'],
              'departure before release, return before local deadline')
        if seat == 'A':
            offsets = removed - start, back - start
    return offsets


def verify(rows, states, events):
    check({r['seat'] for r in rows} == set(SEATS) and
          not any(r['kind'] in ('denied', 'pageerror', 'requestfailed') for r in rows), 'browser')
    for seat, (_, epoch, moves, middle) in SEATS.items():
        ev = [r for r in rows if r['seat'] == seat]
        begin, base = one(ev, 'start'), states[seat, 'base']
        check(begin['epoch'] == base['epoch'] + 2 == epoch - 3, 'prior logout')
        for path in ('web/social-ui.js', 'web/world-player.js', 'gateway/social_party_session.py'):
            folder, name = path.split('/')
            check(begin[folder][name] == digest('c718996f', path), 'build')
        login = ['api/login', 'api/characters/select']
        walk = ['api/party'] + ['api/move']*15 if seat == 'D' else []
        paths = login + ['api/move']*moves + ['api/logout'] + login + walk + ['api/logout']
        paths += login + ['api/logout']
        check([r['path'] for r in matching(ev, 'request')] == paths and
              [(r['path'], r['status']) for r in matching(ev, 'response')] ==
              [(p, 200) for p in paths], 'request sequence')
        expected = [(moves, 'meet', True)]
        if seat == 'D':
            expected += [(20, 'away', True), (28, 'meet', True)]
        check([(r['segments'], r['destination'], r['hit']) for r in matching(ev, 'arrival')]
              == expected, 'walk')
        changes = [(r['party_invite'], r['party_op']) for r in
                   matching(ev, 'social', event='party_state')]
        check(changes == ([(True, None), (False, None)] if seat == 'A' else
                          [(False, 'sending'), (False, 'sent_unconfirmed')]), 'party events')
        tags = ['first', 'met', 'initial', *middle.split(), 'final']
        check([r['tag'] for r in matching(ev, 'answer')] == tags, 'screen order')
        other = 'D' if seat == 'A' else 'A'
        sight(states, seat, other)
        for tag in tags:
            if tag == 'initial':
                base = deepcopy(base)
                base['world']['player']['cell'] = MEET
            screen = one(ev, 'answer', tag=tag)
            state = states[seat, tag]
            current = (epoch-2, 4) if tag in ('first', 'met') else (
                (epoch+2, 14) if tag == 'final' else (epoch, 9))
            one(ev, 'audit', tag=tag, epoch=current[0], entry=current[1], connections=1, pending=False)
            check((state['epoch'], state['entry_generation']) == current ==
                  (screen['epoch'], screen['entry']), 'session')
            check(persistent(state) == persistent(base), 'persistent fields')
            if tag in ('first', 'initial', 'final'):
                compare(seat, base, state)
            if tag != 'first':
                local, = [m for m in state['latest'] if m['slot'] == 0]
                check(local['target'] == ([70, 147] if tag == 'away' else MEET), 'destination')
            hidden = tag in ('first', 'away', 'left', 'released', 'reloaded')
            check(screen['seen'] == ([] if hidden else [other]) and screen['journals'] and
                  not screen['overflow'] and (screen['shown'] or tag in ('first', 'met', 'initial')),
                  'panel')
            active = tag == 'received'
            gone = seat == 'A' and tag in ('left', 'released', 'reloaded', 'return', 'after')
            sent = seat == 'D' and tag in ('away', 'return', 'after')
            check(screen['gone'] is gone and all(screen[k] is active for k in
                  ('notice', 'pageInvite', 'fromD')) and not any(screen[k] for k in
                  ('expired', 'rejected', 'declined', 'fromA')), 'notice')
            check(screen['buttons'] == (['accept', 'decline'] if active else []) and
                  (active or all(screen[k] is None for k in ('ticket', 'until', 'left'))), 'buttons')
            check((screen['operation'], screen['status']) ==
                  (('invite', 'sent_unconfirmed') if sent else (None, None)), 'sender')
            social = state['social']
            check(not any(social[k] for k in ('party_messages', 'party_size', 'blocked', 'offers'))
                  and social['trade']=='idle' and social['party_invite'] is active and
                  social['party_op'] == screen['status'], 'party')
            counts = state['packet_counts']
            check(counts.get('zone:send:201', 0) == int(sent) and
                  counts.get('zone:receive:201', 0) == int(active or gone) == screen['recv'], 'C9')
        for tag, n in [('rest', epoch-1), ('off', epoch+1), ('done', epoch+3)]:
            state = states[seat, tag]
            one(ev, 'audit', tag=tag, epoch=n, connections=0, pending=False)
            check(state['phase']=='offline' and state['epoch']==n and state['pending'] is None, 'exit')
        one(ev, 'released', epoch=epoch+3)
    return timing(rows, events)


def main():
    rows = list(map(json.loads, (ROOT/'multi-7ac-01/timeline.ndjson').read_text().splitlines()))
    states = {(r['seat'], r['tag']): snapshot(f"7ac-01/{r['seat']}-{r['tag']}")
              for r in matching(rows, 'audit')}
    for seat, (ref, *_) in SEATS.items():
        states[seat, 'base'] = snapshot(ref)
    events = {s: list(peer_events(s, sight(states, s, other))) for s, other in [('A','D'), ('D','A')]}
    offsets = verify(rows, states, events)
    for seat, tag, key, bad in [
            ('A', 'left', 'gone', False), ('A', 'released', 'buttons', ['decline']),
            ('A', 'received', 'until', 0), ('A', 'reloaded', 'expired', True),
            ('A', 'return', 'pageInvite', True), ('D', 'return', 'rejected', True),
            ('D', 'after', 'status', None), ('D', 'final', 'recv', 1)]:
        changed = deepcopy(rows)
        one(changed, 'answer', seat=seat, tag=tag)[key] = bad
        try:
            verify(changed, states, events)
        except Mismatch:
            continue
        raise Mismatch('negative control')
    for change in ('reuse', 'late', 'asset'):
        data, log = deepcopy(states), deepcopy(events)
        if change == 'asset':
            data['D', 'final']['world']['player']['hp'] -= 1
        else:
            limit = one(rows, 'answer', seat='A', tag='received')['until']
            log['A'] = [(kind, 18 if change == 'reuse' else gen,
                         max(limit, ms) if change == 'late' and gen == 19 else ms)
                        for kind, gen, ms in log['A']]
        try:
            verify(rows, data, log)
        except Mismatch:
            continue
        raise Mismatch('event or save control')
    print('7ac: peer exit and return after receipt (ms)', tuple(map(round, offsets)),
          '1 invitation, 0 replies, 2 independent saves, 11 negative controls OK')


if __name__ == '__main__':
    main()
