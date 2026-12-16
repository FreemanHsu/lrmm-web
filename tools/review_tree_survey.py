"""Read-only 9bf town survey. Report only seat aliases and aggregate observations."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_tree_contacts import CONTROLS, LOG_ROOT, controls, events, npc_row
from review_trade_history import audit as trade_history, read_record, TAILS, check_runtime

HOME = [117,99]
ROUTE = [
    [109,99],[109,104],[104,106],[100,106],[95,106],[95,103],
    [92,103],[92,98],[95,98],
    [95,92],[100,92],[108,92],[110,96],HOME,
]
# Number of completed ground clicks at each inspection. Never use the
# movement origin as proof of arrival. The next login checks both endpoints.
VISITS = [
    (1998,4,0,'origin east bend corner south left close',range(7)),
    (2000,9,6,'saved northclose',[6,9]),
    (2002,14,9,'west north northeast home',[9,11,12,14]),
    (2004,19,14,'final',[14]),
]


def names(state):
    rows = [npc_row(e) for e in state['world']['entities'].values() if e['kind']==5]
    check(set(CONTROLS.items())<=set(rows),'missing control')
    check(not any(n in (146,262) for n,_ in rows),'candidate needs review')
    return rows


def nearest(mask):
    check(len(mask)==27 and all(len(line)==34 and set(line)<={'#','.'} for line in mask),'crop')
    return min(max(abs(x-100),abs(y-100)) for y,line in enumerate(mask,87)
               for x,c in enumerate(line,87) if c=='.')


def inspect(rows,states):
    pos = [HOME]+ROUTE
    check([(e['start'],e['goal']) for e in rows if e['kind']=='ground']==list(zip(pos,ROUTE)),'walk')
    survey = [r for r in rows if r['kind']=='survey']
    check([e['tag'] for e in survey]==[t for _,_,_,tags,_ in VISITS for t in tags.split()],'survey')
    records = {r['tag']:r for r in survey}
    result = Counter()
    for epoch,entry,base,tags,indexes in VISITS:
        for tag,index in zip(tags.split(),indexes,strict=True):
            row,s = records[tag],states[tag]
            m, = [r for r in s['latest'] if r['slot']==0]
            check((s['epoch'],s['entry_generation'])==(epoch,entry) and
                  m['position_valid'] is True and row['hud']==pos[index]==m['target'] and
                  m['cell']==pos[max(base,index-1)] and s['world']['player']['cell']==pos[base],'motion')
            check(s['packet_counts'].get('zone:send:114',0)==index-base,'moves sent')
            seen = names(s)
            check(row['options']==len(seen)+1 and row['seen'] is False,'visible list')
            check(nearest(row['region'])==(3 if tag=='final' else 5),'map projection')
            result['npc'] += len(seen)
            result['stationary'] += index==base
    check(result==dict(npc=197,stationary=4),'totals')


def versions(start,revision):
    for folder,names_ in [('web',['minimap-ui.js','world-player.js','npc-ui.js']),
                          ('gateway',['standalone.py','map_collision.py','npc.py'])]:
        for name in names_:
            raw = subprocess.check_output(['git','show',f'{revision}:{folder}/{name}'],cwd=ROOT.parent)
            check(start[folder][name]==sha256(raw).hexdigest(),'run sources')


def run(label,prior,counts,revision='4fa8a028'):
    logs = ROOT/f'multi-{label}'
    rows = [json.loads(line) for line in (logs/'timeline.ndjson').read_text().splitlines()]
    versions(rows[0],revision)
    check(rows[0]['kind']=='start' and rows[0]['epoch']==prior and
          rows[-1]['kind']=='released' and rows[-1]['epoch']==prior+2*len(counts),'run edges')
    expected = []
    for count in counts:
        expected += ['api/login','api/characters/select']+['api/move']*count+['api/logout']
    check([r['path'] for r in rows if r['kind']=='request']==expected and
          [(r['path'],r['status']) for r in rows if r['kind']=='response']==[(p,200) for p in expected] and
          not any(r['kind'] in ('denied','pageerror') for r in rows),'unexpected request')
    baseline = snapshot('7aj-01/A-final')
    check(baseline['world']['quests']['2']==2 and baseline['world']['player']['cell']==HOME,'old quest')
    states = {}
    for r in rows:
        if r['kind']!='audit':
            continue
        tag = r['tag']
        s = snapshot(f'{label}/A-{tag}')
        check(not s['pending'] and s['epoch']==r['epoch'] and s['phase']==r['phase'],'audit')
        if s['phase']=='offline':
            continue
        check(s['epoch'] in range(prior+1,prior+2*len(counts),2),'epoch')
        before = deepcopy(baseline)
        before['world']['player']['cell'] = s['world']['player']['cell']
        compare('A',before,s)
        check(not s['packet_counts'].get('zone:send:166') and not s['packet_counts'].get('zone:receive:167'),'dialogue')
        if not any(counts):
            check(s['world']['player']['cell']==HOME,'initial attempt')
        states[tag] = s
    check('first' in states and 'refresh' in states,'audit coverage')
    return rows,states


def reopen(rows,states):
    path = [HOME,[109,99],HOME]
    check([(r['start'],r['goal']) for r in rows if r['kind']=='ground']==list(zip(path,path[1:])),
          'reopen walk')
    check([(r['goal'],r['cell'],r['moves']) for r in rows if r['kind']=='reopened']==
          [(point,point,1) for point in path[1:]],'first visible position')
    check([r['kind'] for r in rows if r['kind'] in ('reopened','ground') or
           (r['kind']=='response' and r['path']=='api/move')]==['ground','response','reopened']*2,
          'visible position ordering')
    for tag,epoch,start,count in [('first',2007,HOME,0),('refresh',2007,path[1],2),('final',2009,HOME,0)]:
        s = states[tag]
        m, = [r for r in s['latest'] if r['slot']==0]
        check(s['epoch']==epoch and s['world']['player']['cell']==HOME and m['position_valid'] is True
              and m['cell']==start and m['target']==HOME and
              s['packet_counts'].get('zone:send:114',0)==count,'reopen position')


def review(runtime, *, tails=None):
    controls()
    run('9bf-01',1991,[0])
    run('9bf-02',1994,[0])
    rows,states = run('9bf-03',1997,[6,3,5,0])
    inspect(rows,states)
    for bad in ('owner','motion','target','list','candidate','coverage','cell','map'):
        changed = deepcopy(states)
        sample = changed['saved']
        edits = deepcopy(rows)
        event = next(r for r in edits if r['kind']=='survey' and r['tag']=='saved')
        if bad=='owner':sample['world']['player']['cell'] = HOME
        if bad=='motion':sample['latest'][0]['position_valid'] = False
        if bad=='target':sample['latest'][0]['target'] = HOME
        if bad=='list':event['seen'] = True
        if bad in ('candidate','coverage'):
            item = next(e for e in sample['world']['entities'].values()
                        if e['kind']==5 and (e['resource'] in CONTROLS)==(bad=='coverage'))
            item['resource'] = 262 if bad=='candidate' else 333
        if bad=='cell':event['hud'] = HOME
        if bad=='map':event['region'][13] = '.'*34
        try:
            inspect(edits,changed)
        except Mismatch:
            continue
        check(False,'accepted negative control')
    regions = {('A',e):'057' for e,_,_,_,_ in VISITS}
    sightings = set()
    totals,_,entries = events(regions,contacts=(*CONTROLS,146,262),sightings=sightings)
    check(totals['057']==75 and entries==set(regions) and sightings=={(key,'057',rid,cell) for key in regions
                                              for rid,cell in CONTROLS.items()},'entity contacts')
    print('A: 14 moves, 14 surveys, 197 NPC rows, 4 independent entries,',
          totals['057'],'NPC events. Seven controls, no candidate. Eight negatives rejected.')
    replay,after = run('9bg-01',2006,[2,0],'a8a646b2')
    reopen(replay,after)
    for r in (event for event in replay if event['kind']=='reopened'):
        old = r['cell']
        r['cell'] = HOME if old!=HOME else [109,99]
        try:
            reopen(replay,after)
        except Mismatch:
            continue
        else:
            check(False,'accepted stale position')
        finally:
            r['cell'] = old
    print('9bg: two first reads current, independent return verified. Both stale variants rejected.')
    if runtime:
        check(not (LOG_ROOT/'guild-delivery.json').exists(),'delivery record changed')
        records = trade_history()[3]
        check_runtime(LOG_ROOT,dict(TAILS,A=2011,D=241,E=145) if tails is None else tails)
        for folder,record in zip((LOG_ROOT,LOG_ROOT/'client-7-10/founder/runtime'),records,strict=True):
            check(read_record(folder/'player-trade-journal.json')==record,'live receipt')
        check(not (LOG_ROOT/'client-7-10/outside/runtime/player-trade-journal.json').exists(),'observer')


if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['--runtime']),'arguments')
        review(bool(sys.argv[1:]))
    except Mismatch as exc:
        sys.exit(f'Town evidence mismatch: {exc}')
    except (KeyError,IndexError,TypeError,OSError,ValueError,subprocess.SubprocessError):
        sys.exit('Missing or invalid local town evidence')
