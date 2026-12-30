"""Match dialogued orders to journal changes, grants and post-restart receipts."""
from tests.e2e.story.rules import PLACES, meeting, quest_event, same


def selected(events, cid, name):
    return [e for e in events if e['action'] == name and e.get('cid') == cid]


def interactions(events, cid):
    """Each page uses a distinct live contact. A cancellation spends no asset version."""
    opened, visits, review, latest = [], [], None, None
    for e in events:
        if e.get('cid') != cid:
            continue
        a = e['action']
        if a == 'desk':
            if e['target'].startswith('story:'):
                opened.append(e)
            latest = e
        elif a == 'story review':
            assert review is None and e['mode'] in ('start', 'finish', 'step', 'look')
            _, q, person = e['speaker'].split(':')
            zone, foot, stand = PLACES[int(person)]
            same([e['number'], e['zone'], e['foot'], e['cell']], [int(q), zone, foot, stand])
            n = e['pages']
            same([e['speaker'], e['initial'], n], meeting(int(q), int(person), e['mode']))
            revisions = e['revisions']
            assert len(revisions) == n + 2
            assert all(type(v) is int and v > 0 for v in revisions)
            assert revisions == sorted(set(revisions))
            assert [x['revision'] for x in opened] == revisions[1:]
            assert [x['branch'] for x in opened] == ['page'+str(i+1) for i in range(n)] + [e['mode']]
            for x in opened:
                assert x['near'] is True and x['target'] == e['speaker']
                same([x['zone'], x['cell']], [zone, stand])
            opened, review = [], e
        elif a in ('story order', 'story refused', 'story cancelled', 'story probe'):
            assert latest and latest['near'] is True and e['revision'] == latest['revision']
            if latest['target'].startswith('quest:'):
                assert a == 'story order' and review is None
                assert latest['branch'] == 'quest' and e['speaker'] == latest['target']
                continue
            assert review and review['revisions'][-1] == e['revision']
            assert latest['target'] == review['speaker'] == e.get('sender', e['speaker'])
            same(e['version'], review['version'] + int(a == 'story order'))
            if a in ('story order', 'story refused'):
                for key in ('number', 'mode', 'zone', 'cell'):
                    same(e[key], review[key])
            if a in ('story order', 'story cancelled'):
                if a == 'story cancelled':
                    assert e['stale'] is True
                visits.append(review)
                review = None
    assert not opened and review is None
    return visits


def confirm(events, row, cid, plan, replay_count):
    orders = selected(events, cid, 'story order')
    same([[e['number'], e['mode'], e['speaker']] for e in orders], plan)
    assert [e['version'] for e in orders] == sorted({e['version'] for e in orders})
    assert all(e['replay'] is True and e['conflict'] is True for e in orders)
    calls = [e for e in row['adventure'] if e['reason'].startswith('quest_')]
    same([e['version'] for e in calls], [e['version'] for e in orders])
    replays = selected(events, cid, 'story replay')
    assert len(replays) == replay_count
    for e, replay in zip(orders, replays):
        for key in ('result', 'version', 'number', 'operation', 'replay', 'conflict'):
            same(e[key], replay[key])
    return [quest_event(row, e) for e in orders]


def restarts(events, names, seats):
    restored = [e for e in events if e['action'] == 'story restored']
    shutdown = [e for e in events if e['action'] == 'story shutdown']
    assert [e['phase'] for e in restored] == names == [e['phase'] for e in shutdown]
    for before, after in zip(shutdown, restored):
        same(before['versions'], after['versions'])
        same(after['statuses'], [401]*seats)
        assert len(after['versions']) == seats
