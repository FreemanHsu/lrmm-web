"""Verify the 057 priest visit from saved local records. No requests or log mutation."""
from copy import deepcopy
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_client_checkpoint import CASES, TAILS, audit as audit_saves, check_runtime, negative_controls
from review_tree_contacts import LOG_ROOT


RUN = '9bd-01'
REV = 'e249d564'
TAGS = ['first','npc215','refresh','off','final','done']
START, FROM, END = [112,115], [103,192], [96,194]
UPDATES = {
    'A': ('A', RUN, 'refresh', 'final', 'done', 1982, 0, 12, '057', END),
    'D': ('D', '7ag-02', 'refreshed', 'final', 'done', 234, 1, 4, '057', [117,99]),
}


def check_sources(start):
    for group, names in [('web', ('daily-route.js','frontier.js','npc-ui.js','world-player.js')),
                         ('gateway', ('npc_policy.py',))]:
        for name in names:
            data = subprocess.check_output(['git','show',REV+':'+group+'/'+name],
                                           cwd=ROOT.parent,stderr=subprocess.DEVNULL)
            check(start[group][name]==sha256(data).hexdigest(),'source version')


def verify(rows, states, events, before):
    login = ['api/login','api/characters/select']
    expected = (login + ['api/move']*11 + ['api/npc/open','api/npc/close','api/logout']
                + login + ['api/logout'])
    check(all(r['seat']=='A' for r in rows),'seat')
    check([r['kind'] for r in rows if r['kind'] not in
           ('request','response','sample','timing','social','audit','observed')]==['start','released'],'lifecycle')
    check([r['path'] for r in rows if r['kind']=='request']==expected,'operations')
    check([(r['path'],r['status']) for r in rows if r['kind']=='response']==[(p,200) for p in expected],
          'responses')
    audits = [r for r in rows if r['kind']=='audit']
    check([r['tag'] for r in audits]==TAGS,'order')
    page, = [r for r in rows if r['kind']=='observed']
    check((page['zone'],page['resource'],page['level'],page['options'])==('057',215,33,5) and
          page['matched'] and page['locked'] and page['title'],'visible menu')
    for row,tag,epoch,entry,count in zip(audits,TAGS,(1980,1980,1980,1981,1982,1983),
                                         (4,4,4,5,9,10),(0,1,1,1,0,0),strict=True):
        s = states[tag]
        online = tag not in ('off','done')
        phase = 'online' if online else 'offline'
        check((row['epoch'],row['entry'],row['phase'],row['connections'])==
              (epoch,entry,phase,int(online)) and not row['pending'],'connection')
        check((s['epoch'],s['entry_generation'],s['phase'])==(epoch,entry,phase)
              and s['pending'] is None,'snapshot')
        p = s['packet_counts']
        check(p.get('zone:send:166',0)==p.get('zone:receive:167',0)==count and
              p.get('zone:send:114',0)==11*count,'walk and greeting')
        if not online:
            check(s['world']['player'] is None,'offline')
            continue
        check(p.get('zone:receive:67')==1 and not p.get('zone:receive:66') and
              not p.get('zone:receive:133'),'no quest or inventory change')
        baseline = deepcopy(before)
        if tag=='final':
            baseline['world']['player']['cell'] = END
        compare('A',baseline,s)
        motion, = [m for m in s['latest'] if m['slot']==0]
        # The final walk report carries both an origin and a destination.
        points = (END,END) if tag=='final' else (FROM,END) if count else (START,START)
        check((motion['cell'],motion['target'])==points,'position')
        actors = [e for e in s['world']['entities'].values() if e['kind']==5 and e['resource']==215]
        check([(e['cell'],e['entry_generation']) for e in actors]==
              ([] if tag=='first' else [([92,196],1 if tag=='final' else 15)]),'speaker')
        if tag=='npc215':
            speaker = actors[0]['id']

    pending,received,closed = events
    check(states['first']['last_event_id'] < pending['id'] < received['id'] <=
          states['npc215']['last_event_id'] < closed['id'] <= states['refresh']['last_event_id'],'event order')
    request = pending['result']['request_id']
    for event,status in ((pending,'pending'),(received,'received')):
        result = event['result']
        check(not event['state']['uncertain'] and (result['request_id'],result['npc'],result['resource'],
              result['choice'],result['status'])==(request,speaker,215,1,status),'receipt')
    menu = received['state']['dialog']
    check(request and menu['request_id']==request and menu['resource']==215 and menu['npc']==speaker
          and menu['text_encoding_valid'] and '等级' in menu['text'] and
          [(r['id'],r['text']) for r in menu['options']]==list(enumerate(
              [str(i)+'级以上' for i in (20,50,70,90,100)],2)), 'options')
    check(not any(closed['state'].get(k) for k in ('pending','dialog','uncertain')), 'dismissal')
    return round(received['bridge_ms']-pending['bridge_ms'],2)


def audit():
    rows = [json.loads(line) for line in (ROOT/f'multi-{RUN}/timeline.ndjson').read_text().splitlines()]
    start, = [r for r in rows if r['kind']=='start']
    check_sources(start)
    states = {t:snapshot(f'{RUN}/A-'+t) for t in TAGS}
    before = snapshot('7ag-02/A-final')
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
        events = [e for line in stream if b'"npc_session"' in line[:95] and b'1980' in line[:155]
                  for e in [json.loads(line)] if e['type']=='npc_session' and e['epoch']==1980]
    latency = verify(rows,states,events,before)
    for case in range(8):
        r,s,e = deepcopy((rows,states,events))
        if case==0:
            next(x for x in r if x['kind']=='request' and x['path']=='api/npc/close')['path']='api/npc/select'
        elif case==1:
            next(x for x in r if x['kind']=='observed')['locked']=False
        elif case==2:
            e[1]['state']['dialog']['options'][0]['id']=101
        elif case==3:
            e[1]['result']['choice']=2
        elif case==4:
            s['refresh']['packet_counts']['zone:send:166']+=1
        elif case==5:
            s['final']['world']['quests']['109']=1
        elif case==6:
            s['final']['world']['player']['cell']=FROM
        else:
            s['done']['pending']=True
        try:
            verify(r,s,e,before)
        except Mismatch:
            continue
        raise Mismatch('missed negative control')
    print('057 menu only, 11 walk reports, latency (ms)',latency,'relog and 8 negative controls OK')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path)
    args = parser.parse_args()
    try:
        audit()
        cases = tuple(UPDATES.get(row[0], row) for row in CASES)
        audit_saves(cases=cases)
        negative_controls(cases=cases)
        if args.runtime:
            check_runtime(args.runtime,dict(TAILS,A=1984,D=236))
    except Mismatch as exc:
        sys.exit(f'Priest visit evidence mismatch: {exc}')
    except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError,IndexError):
        sys.exit('Missing or invalid priest visit evidence')
