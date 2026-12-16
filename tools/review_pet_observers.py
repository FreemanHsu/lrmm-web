"""Read-only 8x-01 audit. No player names, wire contents, services or resubmission."""
from collections import Counter
import json

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest

TAGS = 'start north aligned idle coast coast2 hold off'.split()
BASE = {'B': ('9aa-01/B-saved', 767, 36, [62, 215]), 'C': ('10w-01/C-final', 327, 32, [58, 217])}
FILES = ('pet-family-presentation.js', 'skill-art.js', 'remote-presence.js',
         'gameplay-ui.js', 'world-player.js', 'pet-target-ui.js')


def review(seat, rows):
    prior, epoch, moves, cell = BASE[seat]
    start = one(rows, 'start')
    check(all(start['web'][p] == digest('e8fb971a', 'web/'+p) for p in FILES), 'client version')
    check(not matching(rows, 'pageerror') and not matching(rows, 'requestfailed'), 'browser error')
    requests = [r['path'] for r in matching(rows, 'request')]
    check(requests.count('api/move') == moves and [p for p in requests if p != 'api/move'] ==
          ['api/login', 'api/characters/select', 'api/resync', 'api/logout'], 'player actions')
    replies = matching(rows, 'response')
    check(Counter(r['path'] for r in replies) == Counter(requests)
          and all(r['status'] == 200 for r in replies), 'HTTP replies')
    check([r['epoch'] for r in rows if r.get('ready_edge')] == list(range(epoch, epoch+4)), 'entries')
    audits = matching(rows, 'audit')
    check([r['tag'] for r in audits] == TAGS, 'audit sequence')
    states = {t: snapshot('8x-01/'+seat+'-'+t) for t in TAGS}
    origin = states['start']
    baseline = persistent(origin)
    check(baseline == persistent(snapshot(prior)), 'previous independent save')
    check([r['map'] for r in audits] ==
          ['057', '003', '003', '003', '003' if seat == 'B' else '006', '006', '006', None], 'route')
    for row in audits:
        tag = row['tag']
        s = states[tag]
        check((s['epoch'], s['entry_generation'], s['phase'], s['world']['map']) ==
              (row['epoch'], row['entry'], row['phase'], row['map']) and
              not row['pending'] and s['pending'] is None, 'binding')
        check(s['operations'] == ({'pet_synthesis_operation':'confirmed'} if seat == 'B' else {}),
              'operation history')
        if tag == 'off':
            check(s['phase'] == 'offline' and row['connections'] == 0 and
                  s['epoch'] == epoch+4 == one(rows, 'released')['epoch'], 'release')
            continue
        w, social = s['world'], s['social']
        now = persistent(s)
        check(dict(now, map=baseline['map'], player=dict(now['player'], cell=baseline['player']['cell']))
              == baseline and now['player']['hp'] == now['player']['max_hp'], 'assets or health')
        check(w['synthesis_techniques_complete'] and
              w['synthesis_techniques'] == origin['world']['synthesis_techniques'] and
              not w['pickup_pending'] and social['trade'] == 'idle' and
              not any(social[k] for k in ('offers', 'party_size', 'party_invite', 'party_op')), 'pending')
        check(not any(s['packet_counts'].get('zone:'+k) for k in
                      ('send:152', 'receive:153', 'receive:154')), 'unexpected skill traffic')
        if tag in ('aligned','idle') and seat == 'B':
            mobs = [m for m in w['entities'].values() if m['kind'] == 4]
            check(len(mobs) == 10 and all(m.get('target') and m['cell'] != m['target'] for m in mobs),
                  'stationary candidates')
        if tag in ('coast2','hold'):
            check(w['player']['cell'] == cell, 'coast position')
    return states


def verify():
    rows = list(map(json.loads, (ROOT/'multi-8x-01/timeline.ndjson').read_text().splitlines()))
    check({r['seat'] for r in rows} == set(BASE), 'seats')
    both = {a: review(a, [r for r in rows if r['seat'] == a]) for a in BASE}
    for tag in ('coast2', 'hold'):
        for observer, other in [('B','C'), ('C','B')]:
            entities = both[observer][tag]['world']['entities']
            hero = both[other][tag]['world']['player']['entity_id']
            owner = entities['3:'+str(hero)]
            check(owner['kind'] == 3 and owner['id'] == hero, 'peer')
            if observer == 'C':
                for slot in range(3):
                    pet = entities[f'{slot}:{hero}']
                    check(pet['owner_entry_generation'] == owner['entry_generation'] and
                          pet['resource'] == both['B'][tag]['world']['pets']['0:'+str(slot)]['resource'],
                          'visible pets')
    return {'seats': 2, 'online_checks': 14, 'moves': 68, 'skill_requests': 0,
            'released': True, 'destination_relogin': False}


if __name__ == '__main__':
    try:
        print(json.dumps(verify()))
    except (KeyError, IndexError, TypeError, OSError, ValueError, Mismatch) as error:
        raise SystemExit(str(error) if isinstance(error, Mismatch) else 'Invalid or missing local evidence')
