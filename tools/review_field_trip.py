"""Verify the 9t field trip from local, private snapshots. Never connect or replay."""
from itertools import groupby
import json
import re
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot

RUN = '9t-01'
ROUTE = '057 003 006 002 063 015 021 033 035 033 131 057'.split()
POINTS = {
    'start': (640, 0, [108, 106]), 'field6': (648, 176, [219, 128]),
    'near2': (648, 180, [219, 128]), 'spoke': (648, 180, [219, 128]),
    'away2': (649, 185, [67, 145]), 'path3': (650, 200, [220, 232]),
    'canyon1': (650, 205, [232, 192]), 'saved': (651, 205, [88, 112]),
    'end': (651, 205, [88, 112]), 'relog': (653, 0, [88, 112]), 'final': (653, 0, [88, 112]),
}


def verify(rows, load=snapshot):
    login = ['api/login', 'api/characters/select']
    move = ['api/move']
    paths = (login + move*180 + ['api/npc/open', 'api/npc/close'] + move*25
             + ['api/player/revive', 'api/logout'] + login + ['api/logout'])
    check({r['seat'] for r in rows} == {'B'} and
          not any(r['kind'] in ('pageerror', 'requestfailed') for r in rows), 'owner or browser')
    for kind in ('request', 'response'):
        check([r['path'] for r in rows if r['kind'] == kind] == paths, 'request sequence')
    check(all(r['status'] == 200 for r in rows if r['kind'] == 'response'), 'response status')
    entries = [(r['epoch'], r['map']) for r in rows if r.get('ready_edge')]
    check(entries == list(enumerate(ROUTE, 640)) + [(653, '057')], 'ready sequence')
    marks = [r for r in rows if r['kind'] == 'audit']
    check(len(marks) == 36 and len({r['tag'] for r in marks}) == 36, 'audit count')
    check([r['tag'] for r in marks if r['tag'] in POINTS] == list(POINTS), 'checkpoints')
    check([e for e, _ in groupby(marks, key=lambda r: r['epoch'])] == list(range(640, 655)),
          'epoch order')
    before = load('7l-01/B-final')
    base = persistent(before)
    check(base['player']['experience']=='3356947' and base['player']['gold']==281471722
          and base['inventory']['pocket']['1']['count']==84
          and base['inventory']['pocket']['1']['item']==8593 and len(base['pets'])==20, 'baseline')
    for mark in marks:
        tag, epoch = mark['tag'], mark['epoch']
        check(re.fullmatch('[a-z0-9-]+', tag), 'checkpoint name')
        state = load(f'{RUN}/B-{tag}')
        check(state['epoch'] == epoch and state['entry_generation'] == mark['entry']
              and not mark['pending'] and state['pending'] is None, 'binding or pending')
        if epoch in (652, 654):
            check(mark['phase'] == state['phase'] == 'offline' and mark['connections'] == 0
                  and state['world']['player'] is None, 'logout')
            continue
        world = state['world']
        p = world['player']
        current = persistent(state)
        check(world['map'] == mark['map'] == dict(entries)[epoch] and mark['phase']=='online', 'map')
        check(not world['pickup_pending'] and world['synthesis_techniques_complete'] and
              world['synthesis_techniques'] == before['world']['synthesis_techniques'], 'techniques or pickup')
        for key in ('inventory', 'pets', 'skills', 'quests', 'skill_points'):
            check(current[key] == base[key], key)
        check(p['experience'] == ('3321294' if tag == 'canyon1' or epoch >= 651 else '3356947'), 'experience')
        changed = {k for k in set(current['player']) | set(base['player'])
                   if current['player'].get(k) != base['player'].get(k)}
        check(changed <= {'cell','experience','stats','status','hp'}, 'unexpected player changes')
        if tag == 'start':
            check(not changed, 'departure')
        if epoch >= 651:
            check(changed == {'cell','experience'} and p['cell'] == [88,112], 'return or relogin')
        if tag in POINTS:
            counts = state['packet_counts']
            check((epoch, counts.get('zone:send:114',0), p['cell']) == POINTS[tag], 'position or move count')
            talk = tag in ('spoke','away2','path3','canyon1','saved','end')
            check(counts.get('zone:send:166',0) == counts.get('zone:receive:167',0) == int(talk), 'A6/A7')
            check(counts.get('zone:send:192',0) == int(epoch==651), 'revival count')
        if tag == 'spoke':
            guard = world['entities']['5:1']
            check(guard['resource']==1149 and guard['cell']==[203,98] and guard['entry_generation']>0
                  and state['latest'][0]['target']==[205,102], 'speaker')
        if tag == 'canyon1':
            hits = world['combat']['events']
            check(p['hp']==0 and [h['damage'] for h in hits]==[85,118,102,136,90] and
                  all(h['target']==f"3:{p['entity_id']}" for h in hits), 'death')
    check([r['epoch'] for r in rows if r['kind']=='released']==[654], 'release')


if __name__ == '__main__':
    try:
        with (ROOT/f'multi-{RUN}'/'timeline.ndjson').open(encoding='utf8') as stream:
            verify(list(map(json.loads,stream)))
        print('9t trip, one dialogue, death, return, independent login and release OK')
    except Mismatch as error:
        sys.exit('Field trip mismatch: '+str(error))
    except (KeyError, IndexError, ValueError, TypeError, OSError):
        sys.exit('Missing or malformed private field evidence')
