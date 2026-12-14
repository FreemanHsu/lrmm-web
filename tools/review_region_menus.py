"""Replay only 9a/9b menu contents into a synthetic session. No network or identity export."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from review_client_saves import ROOT, check, compare, snapshot
from review_remote_appearances import digest
from review_trial_menus import RUNTIME

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tests/unit'))
from test_region_travel import fixture
from region_travel import DIRECTIONS, prepare_travel, project_region_menu


EXPECTED = {
    1504: [(355, 1, [2])], 1507: [(356, 1, [2])],
    1523: [(355, 1, [2])], 1526: [(356, 1, [2])],
    326: [(218, 1, [2]), (218, 2, [12,13]), (218, 13, []),
          (218, 1, [2]), (218, 2, [12,13]), (218, 12, [22])],
    328: [(254, 1, [2]), (254, 2, [12])],
}


def records(path, epochs):
    with (path/'standalone-events.ndjson').open('rb') as stream:
        for line in stream:
            if b'npc_session' not in line[:158]:
                continue
            event = json.loads(line)
            if event['epoch'] > max(epochs):
                break
            if event['epoch'] not in epochs or event['type'] != 'npc_session':
                continue
            dialog = event['state']['dialog']
            if not dialog or dialog['resource'] not in (218,254,355,356,357):
                continue
            result = event['result']
            check(result['status'] == 'received' and result['request_id'] == dialog['request_id']
                  and (result['resource'], result['npc']) == (dialog['resource'], dialog['npc']), 'reply')
            yield event['epoch'], result['choice'], dialog


def replay(dialog, prior, level):
    rid = dialog['resource']
    route = next(d for d in DIRECTIONS if d.resource == rid)
    b, _ = fixture(route)
    flow = b.dialog_session
    b.world['player']['level'] = level
    speaker = b.world['entities']['5:7']
    # Reuse the original ordered strings and encoding flags, never the old identity.
    flow.dialog.update({key:dialog[key] for key in ('items','options','text','text_encoding_valid')})
    flow.requests['synthetic']['choice'] = prior
    flow.travel_binding = ('synthetic', prepare_travel(b, speaker, 26, 1, None).contact)
    project_region_menu(b, speaker)
    menu = flow.view()['dialog'].get('region_menu')
    choices = menu['choices'] if menu else []
    for choice in choices:
        prepare_travel(b, speaker, 26, choice, 1)
    speaker['entry_generation'] += 1
    project_region_menu(b, speaker)
    check('region_menu' not in flow.dialog and flow.pending is None, 'stale speaker')
    return choices


def review():
    actual = {key:[] for key in EXPECTED}
    for path, epochs in [(RUNTIME, {1504,1507,1523,1526}), (RUNTIME/'expansion/account/runtime', {326,328})]:
        for epoch, prior, dialog in records(path, epochs):
            rid = dialog['resource']
            actual[epoch].append((rid, prior, replay(dialog, prior, 31)))
            if rid == 355:
                for level, expected in [(50,[2]), (51,[3]), (100,[3]), (101,[])]:
                    check(replay(dialog, prior, level) == expected, 'synthetic level boundary')
    check(actual == EXPECTED, 'historical menu sequence')
    print('12 original replies, 8 additional synthetic levels, 20 speaker changes OK')


def review_ranch(rows, states, replies):
    check({e['seat'] for e in rows} == {'A'} and not any(e['kind'] in
          ('denied','requestfailed','pageerror') for e in rows), 'browser')
    start = rows[0]
    for path in ('gateway/standalone.py', 'gateway/region_travel.py', 'web/npc-ui.js'):
        folder, name = path.split('/')
        check(start[folder][name] == digest('d4120bf7', path), 'source')
    check(start['epoch'] == 1857 and rows[-1]['kind'] == 'released' and rows[-1]['epoch'] == 1861, 'lease')
    login = ['api/login','api/characters/select']
    paths = login + ['api/move']*5 + ['api/npc/open','api/npc/close','api/logout'] + login + ['api/logout']
    check([e['path'] for e in rows if e['kind']=='request'] == paths, 'requests')
    check([(e['path'],e['status']) for e in rows if e['kind']=='response'] ==
          [(p,200) for p in paths], 'responses')
    menus = [e for e in rows if e['kind']=='menu']
    edges = [e for e in rows if e.get('ready_edge')]
    check([(e['epoch'],e['entry']) for e in edges] == [(1858,4),(1858,4),(1860,9)]
          and len(menus)==2 and edges[0]['mono'] < menus[0]['mono'] < edges[1]['mono']
          < menus[1]['mono'] < edges[2]['mono'], 'refresh')
    for event in menus:
        check(event['epoch']==1858 and event['enabled']==[True]+[False]*5
              and event['focus'] and event['hint'], 'visible options')
    check(len(replies)==1, 'single received menu')
    epoch, choice, d = replies[0]
    check((epoch,choice,d['resource'])==(1858,1,355) and replay(d,1,33)==[2]
          and [o['id'] for o in d['options']]==list(range(2,8)), 'original page')
    audits = [e for e in rows if e['kind']=='audit']
    check([e['tag'] for e in audits]==['first','view','refresh','canceled','off','saved','done'], 'audit order')
    baseline = states['base']
    destination = [155,100]
    for event in audits:
        tag = event['tag']
        check(not event['pending'], 'pending')
        if tag in ('off','done'):
            check(event['phase']=='offline' and event['connections']==0, 'logout')
            continue
        st = states[tag]
        scope = (1860,9) if tag=='saved' else (1858,4)
        check((event['epoch'],event['entry'])==(st['epoch'],st['entry_generation'])==scope
              and event['connections']==1 and event['phase']=='online', 'online')
        m, = [x for x in st['latest'] if x['slot']==0]
        ref = deepcopy(baseline)
        if tag=='saved':
            # A movement report's cell can still be the start of the last segment.
            # Only the independent fresh entry establishes the persisted cell.
            ref['world']['player']['cell'] = destination
        compare('A', ref, st)
        if tag in ('first','saved'):
            check(m['cell']==m['target']==st['world']['player']['cell'], 'independent position')
        else:
            check(m['position_valid'] and m['cell']==[149,100] and m['target']==destination, 'final segment')
            npc = st['world']['entities']['5:'+str(d['npc'])]
            check((npc['kind'],npc['resource'],npc['cell'])==(5,355,[159,104]) and
                  d['region_menu']==dict(map='057',level=33,generation=npc['entry_generation'],choices=[2]), 'speaker')
    for key, count in [('send:114',5),('send:166',1),('receive:167',1)]:
        check(states['canceled']['packet_counts'].get('zone:'+key,0) -
              states['first']['packet_counts'].get('zone:'+key,0)==count, 'zone counts')


if __name__ == '__main__':
    review()
    with (ROOT/'multi-9am-01/timeline.ndjson').open() as stream:
        rows = [json.loads(line) for line in stream]
    states = {tag:snapshot('9am-01/A-'+tag) for tag in ('first','view','refresh','canceled','saved')}
    states['base'] = snapshot('7s-01/A-final')
    review_ranch(rows, states, list(records(RUNTIME, {1858})))
    print('9am-01: one inquiry, same-session refresh and independent save OK')
