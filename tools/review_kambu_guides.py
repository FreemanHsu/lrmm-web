"""Offline 10aa-01 and prior NPC observations. Never show raw dialogue or identifiers."""
from collections import Counter
import hashlib
import json
import re
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_expedition_contacts import SAMPLES
from review_guild_sessions import matching, one
from review_remote_appearances import digest
from review_tree_contacts import LOG_ROOT, collect, events, npc_row

GUIDES = {331:('057',(154,93)),332:('059',(99,166)),333:('063',(134,106))}
RUNS = [*SAMPLES,'10x-01','10x-02','10aa-01']


def coverage():
    zones,totals,audits,seen = {},Counter(),Counter(),set()
    wanted = {146,262,*range(331,339)}
    check(len(RUNS)==len(set(RUNS))==100,'sample scope')
    for tag in RUNS:
        with (ROOT/('multi-'+tag)/'timeline.ndjson').open() as stream:
            collect(tag,map(json.loads,stream),zones,totals,audits,contacts=wanted,sightings=seen)
    counts,updates,entries = events(zones,contacts=wanted,sightings=seen)
    check((totals['audit'],totals['online'],len(zones),len(entries),sum(counts.values()))==
          (2473,2126,807,626,7206), 'evidence window')
    unique = Counter()
    for handle,zone,rid,cell in seen:
        check(zones[handle]==zone and GUIDES.get(rid)==(zone,cell),'new NPC or placement')
        unique[zone,rid,cell] += 1
    visits = Counter(zones.values())
    check(not any(visits[f'{zone:03d}'] for zone in range(9,14)), 'new dungeon evidence')
    return [(zone,visits[zone],unique[zone,rid,cell],audits[zone,rid,cell],updates[zone,rid,cell])
            for rid,(zone,cell) in GUIDES.items()]


def question():
    with (ROOT/'multi-10aa-01/timeline.ndjson').open() as stream:
        rows = list(map(json.loads,stream))
    start = one(rows,'start')
    check({r['seat'] for r in rows}=={'A'} and one(rows,'released')['epoch']==1812, 'seat release')
    for path in ('gateway/npc_policy.py','web/npc-ui.js','web/daily-route.js'):
        folder,file = path.split('/')
        check(start[folder][file]==digest('302f3cc7',path),'build')
    cycle = ['api/login','api/characters/select','api/logout']
    paths = cycle[:2]+['api/npc/open','api/npc/close']+cycle[2:]+cycle
    check([e['path'] for e in matching(rows,'request')]==paths and
          [(e['path'],e['status']) for e in matching(rows,'response')]==[(p,200) for p in paths] and
          not any(r['kind'] in ('denied','pageerror') for r in rows), 'request sequence')
    report = one(rows,'guide')
    check(report['no_ticket'] and report['count']==0 and report['disabled'] and
          not report['arrival'] and report['resource']==331, 'no-ticket page')
    baseline = persistent(snapshot('10x-02/A-saved'))
    for tag,epoch,entry,number in [('before',1809,4,0),('guide',1809,4,1),
                                    ('after',1809,4,1),('saved',1811,9,0)]:
        state = snapshot('10aa-01/A-'+tag)
        check((state['epoch'],state['entry_generation'])==(epoch,entry) and persistent(state)==baseline,
              'identity or assets')
        check(state['social']['trade']=='idle' and not state['social']['party_size']
              and not state['social']['friends_known'], 'social evidence scope')
        check(not any(item['item'] in (1412,8584) for item in state['world']['inventory']['pocket'].values()),
              'ticket in pocket')
        check([state['packet_counts'].get('zone:'+k,0) for k in ('send:166','receive:167')]==[number]*2,
              'open/answer count')
        guides = [e for e in state['world']['entities'].values() if npc_row(e)==(331,GUIDES[331][1])]
        check(len(guides)==1, 'speaker count')
        if tag=='before':
            speaker = guides[0]
        if tag!='saved':
            check(all(speaker[k]==guides[0][k] for k in ('key','entry_generation')), 'changed speaker')
    for tag in ('off','done'):
        state = snapshot('10aa-01/A-'+tag)
        check(state['phase']=='offline' and state['pending'] is None, 'logout')
    found = []
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(2736182256)  # Lower bound preceding this login in the append-only journal.
        stream.readline()
        for line in stream:
            if not re.search(rb'"epoch":1809[,}]',line[:190]) or b'"type":"npc_session"' not in line[:96]:
                continue
            r = json.loads(line)
            if r['epoch']==1809:
                found.append(r)
    check([r['id'] for r in found]==[116,120,122], 'dialog events')
    first,answer,last = [r['state'] for r in found]
    d = answer['dialog']
    check(not any(r['state']['uncertain'] for r in found) and not first['dialog'] and
          first['pending']['request_id']==d['request_id'] and not answer['pending'] and
          not last['dialog'] and not last['pending'], 'dialog continuity')
    check(d['resource']==331 and d['npc']==speaker['id'] and d['text_encoding_valid'] and
          not d['options'] and [item['id'] for item in d['items']]==[0] and
          hashlib.sha256(d['text'].encode()).hexdigest()=='f8aa9128322343e1196811e79ee329863b6ce43e50a439321bce5480988e0361',
          'ticket check')


if __name__=='__main__':
    try:
        question()
        print('One no-ticket response and unchanged save. Map, visits, visible, snapshots, updates:', coverage())
    except (Mismatch,OSError,ValueError,KeyError,TypeError,IndexError,AttributeError):
        sys.exit('Incomplete or changed expedition evidence')
