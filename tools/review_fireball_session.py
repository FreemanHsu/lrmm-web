"""Reconcile local 8v-01 receipts and sampled display state without contacting a game service."""
from collections import Counter
import json
import sys

from review_client_saves import ROOT, check, snapshot, persistent, Mismatch
from review_guild_sessions import matching, one
from review_remote_appearances import digest

RUN = '8v-01'


def read(seat, tag):
    return snapshot(f'{RUN}/{seat}-{tag}')


def compare_poses():
    # trace holds one sample per observed tick. It is not a screenshot.
    traces = []
    for seat, observer in [('B', False), ('C', True)]:
        rows = read(seat, 'poses-three')
        check(len(rows) == 1, 'fireball instance count')
        row = rows[0]
        check(row['observer'] is observer and row['type'] == 3, 'wrong cast')
        check(row['poses'] == row['drawn'] == list(range(21)), 'incomplete pose samples')
        check([(e['resource'], e['end']) for e in row['effects']] ==
              [('ef011', 15), ('ef010', 29)], 'trigger sequence')
        trace = row['trace']
        check([r[0] for r in trace] == list(range(1, 32)), 'observed logical ticks')
        for tick, _, _, _, _, step, direction, stopped, slots in trace:
            check(step == 2 * (tick // 3) + (tick % 3 == 2) and direction == 2 and
                  stopped is False, 'pose interruption or step mismatch')
            check(len(slots) == 1 + (tick >= 15), 'effect count')
        traces.append(trace)
    pairs = list(zip(*traces))
    check(all(a[1:3] == b[1:3] for a, b in pairs), 'caster location')
    offsets = [max(abs(a[i] - b[i]) for a, b in pairs) for i in (3, 4)]
    summary = []
    for slot in (0, 1):
        effects = [(a[8][slot], b[8][slot]) for a, b in pairs if len(a[8]) > slot]
        check(all(a[2:] == b[2:] for a, b in effects), 'effect step or removal')
        visible = [(a, b) for a, b in effects if not a[3]]
        summary.append(dict(ticks=len(visible), equal=sum(a == b for a, b in visible),
                            max_xy=[max(abs(a[i]-b[i]) for a, b in visible) for i in (0, 1)]))
    return dict(common=len(pairs), target_max_xy=offsets, effects=summary)


def review_seat(seat, rows):
    sources = one(rows, 'start')['web']
    for file in ('world-player.js', 'low-fireball-presentation.js', 'avatar.js', 'remote-presence.js'):
        check(sources[file] == digest('71385aca', 'web/'+file), 'runtime source')
    check(not matching(rows, 'pageerror') and not matching(rows, 'requestfailed'), 'browser failure')
    requests = Counter(r['path'] for r in matching(rows, 'request'))
    moves = requests.pop('api/move', 0)
    expected = Counter({'api/login': 2, 'api/characters/select': 2, 'api/logout': 2, 'api/resync': 1})
    if seat == 'B':
        expected['api/skill/fireball'] = 1
        send = one(rows, 'request', path='api/skill/fireball')
        response = one(rows, 'response', path='api/skill/fireball')
        check(one(rows, 'audit', tag='aligned')['mono'] < send['mono'] < response['mono'] <
              one(rows, 'audit', tag='three')['mono'] and response['status'] == 200, 'submission')
    check(moves > 0 and requests == expected, 'unexpected player action')
    start = read(seat, 'start')
    check(persistent(start) == persistent(snapshot('10s-01/'+seat+'-relog')), 'prior independent login')
    route = ['start', 'north', 'coast2', 'field', 'aligned', 'three', 'west', 'return', 'town', 'relog']
    states = [read(seat, tag) for tag in route]
    check([s['world']['map'] for s in states] ==
          ['057','003','006','002','002','002','006','003','057','057'], 'route')
    before, after = states[4:6]
    check(after['entry_generation'] == before['entry_generation'] and
          after['epoch'] == before['epoch'], 'replaced entry')
    counts = ('send:152', 'receive:153', 'receive:154')
    def packets(s):
        return [s['packet_counts'].get('zone:'+k, 0) for k in counts]
    check(packets(start) == packets(before) and
          [a-b for a, b in zip(packets(after), packets(before))] ==
          ([1, 1, 0] if seat == 'B' else [0, 0, 1]), 'fireball packets')
    check([s['world']['player']['stats'][11] for s in (before, after)] ==
          ([54, 19] if seat == 'B' else [24, 24]), 'MP change')
    check(read(seat, 'poses-complete') == read(seat, 'poses-three'), 'later animation')
    town, relog = states[-2:]
    baseline = persistent(start)
    baseline['player']['cell'] = town['world']['player']['cell']
    check(baseline == persistent(town) == persistent(relog), 'save after independent login')
    for state in (town, relog):
        world, social = state['world'], state['social']
        check(world['synthesis_techniques_complete'] and
              world['synthesis_techniques'] == start['world']['synthesis_techniques'], 'technique change')
        check(not world['pickup_pending'] and not state['operations'] and
              social['trade'] == 'idle' and not any(social[k] for k in
                ('offers','party_size','party_invite','party_op')), 'pending action')
    for tag in ('out','offline'):
        row = one(rows, 'audit', tag=tag)
        check(row['phase']=='offline' and not row['connections'] and not row['pending'],
              'not disconnected')
    check(town['epoch'] < read(seat,'out')['epoch'] < relog['epoch'] <
          read(seat,'offline')['epoch'] == one(rows,'released')['epoch'], 'release order')
    return dict(moves=moves, pets=len(town['world']['pets']), released=True)


def review():
    timeline = (ROOT / ('multi-'+RUN) / 'timeline.ndjson').read_text().splitlines()
    events = [json.loads(line) for line in timeline]
    result = {seat:review_seat(seat, [r for r in events if r['seat']==seat]) for seat in 'BC'}
    result['comparison'] = compare_poses()
    return result


if __name__ == '__main__':
    try:
        print(json.dumps(review()))
    except Mismatch as error:
        sys.exit('Review failed: '+str(error))
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        sys.exit('Missing or incomplete local 8v-01 evidence')
