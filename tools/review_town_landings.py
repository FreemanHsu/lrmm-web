"""Read-only 9bq evidence. Compare actual entrances with later, partial collision grids."""
from base64 import b64decode
from copy import deepcopy
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_member_delivery import TAILS, digest, runtime
from review_town_returns import HOME, LOGIN, difference, rows

# Configuration layer 253 rectangles (inclusive). Compare only *observed* updates.
RECT = {'057':(155,158,99,104), '059':(83,86,154,162), '060':(68,70,76,83),
        '063':(123,126,65,72), '067':(88,95,178,185)}
# Map, entry generation, last observed collision revision, entry cell, source.
VISITS = {
    1785:('067',5,10,[91,178],'9x-01/A-arrival'),
    2123:('059',5,7,[84,154],'9bp-01/A-arrival0'),
    2124:('063',6,12,[124,68],'9bp-01/A-arrival1'),
    2125:('060',7,2,[70,78],'9bp-01/A-arrival2'),
    2126:('057',8,11,[158,104],'9bp-01/A-refresh'),
    2149:('057',4,28,[117,99],'9bq-01/A-first'),
    2151:('057',9,11,[155,103],'9bq-01/A-final'),
}
CHANGES = {2124:[(504,977)],2126:[(879,283),(881,1128),(885,355)],
           2149:[(186,355),(188,283),(190,1128)],2151:[(359,283),(361,1128),(365,355)]}
CENTERS = {977:[127,73],283:[159,101],1128:[159,99],355:[159,104]}


def read(offset,first,last):
    result = {epoch:[] for epoch in range(first,last+1)}
    with (HOME/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(offset)
        for line in stream:
            row = json.loads(line)
            if row['epoch']>last:
                break
            check(row['epoch'] in result,'unexpected login')
            result[row['epoch']].append(row)
            if row['epoch']==2153 and row.get('phase')=='offline':
                break
    check(all(result.values()),'missing history')
    return result


def blocked(events,epoch):
    zone,entry,last,point,name = VISITS[epoch]
    state = snapshot(name)
    check(state['world']['player']['cell']==point and state['world']['map']==zone
          and state['epoch']==epoch and state['entry_generation']==entry,'entry audit')
    arrival, = rows(events,'entry')
    check(arrival['cell']==point and arrival['map']==zone,'initial position')
    x0,x1,y0,y1 = RECT[zone]
    cells = {(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)}
    current = set()
    changes = []
    revision = 0
    for i,event in enumerate(events):
        if event['type']!='map_collision':
            continue
        p = event['collision']
        check(p['status']=='active' and p['complete'] is False and p['map']==zone and
              (p['width'],p['height'],p['epoch'],p['entry_generation'],p['revision'])==
              (256,256,epoch,entry,revision),'projection scope')
        flags = b64decode(p['flags_b64'],validate=True)
        check(len(flags)==65536,'grid length')
        # Native grids are column-major. The mobile actor uses the low bit.
        observed = {(x,y) for x,y in cells if flags[x*256+y]&1}
        check(not observed or revision>0,'initial flags')
        if observed!=current:
            check(i+1<len(events) and events[i+1]['type']=='entity' and
                  events[i+1]['id']==event['id']+1,'placement order')
            entity = events[i+1]['entity']
            resource = entity['resource']
            check(entity['kind']==5 and CENTERS.get(resource)==entity['cell'],'NPC')
            cx,cy = entity['cell']
            near = {(x,y) for x,y in cells if max(abs(x-cx),abs(y-cy))<=1}
            check(observed==current|near,'neighbourhood')
            changes.append((event['id'],resource))
            current = observed
        check(all(flags[x*256+y]==(7 if (x,y) in current else 0) for x,y in cells),'channel mask')
        revision += 1
    check(revision==last+1 and changes==CHANGES.get(epoch,[]),'missing or duplicate updates')
    expected = {'057':{(158,y) for y in range(99,105)},'063':{(126,72)}}.get(zone,set())
    check(current==expected,'clipped rectangle')
    return len(cells),len(current),tuple(point) in current


def walk(pages,events):
    begin, = rows(pages,'start')
    check(begin['epoch']==2148,'initial tail')
    for path in ('web/world-player.js','web/minimap-ui.js','web/navigation.js','gateway/map_collision.py'):
        folder,file = path.split('/')
        check(begin[folder][file]==digest('0e20cbc9',path),'run sources')
    check(all(r['seat']=='A' and r['kind'] not in ('denied','failure','requestfailed','pageerror',
              'consoleerror') for r in pages),'page')
    req = rows(pages,'request')
    expected = LOGIN[:2]+['api/move']*6+LOGIN[2:]+LOGIN
    check([r['path'] for r in req]==expected and
          [(r['path'],r['status']) for r in rows(pages,'response')]==[(p,200) for p in expected],'HTTP')
    goals = rows(pages,'ground')
    seen = rows(pages,'reopened')
    check(len(goals)==len(seen)==2 and req[6]['mono']<goals[0]['mono']<seen[0]['mono']<
          goals[1]['mono']<req[7]['mono']<seen[1]['mono']<req[8]['mono'],'two clicks')
    check([r['goal'] for r in goals]==[[158,104],[155,103]] and
          [(r['cell'],r['moves']) for r in seen]==[([155,100],0),([155,103],1)],'HUD')
    check([r['leg'][0] for r in rows(pages,'step')]==
          [[x,100] for x in (125,133,141,149,155)]+[[155,103]],'party route')
    check(len(rows(events[2149],'wire_update'))==len(rows(events[2149],'update'))==24
          and not rows(events[2151],'wire_update'),'movement receipts')
    base = snapshot('10az-02-finish/A-result')
    for tag,epoch,dest in [('first',2149,[117,99]),('near',2149,[155,100]),('arrival',2149,[155,100]),
                           ('refresh',2149,[155,103]),('final',2151,[155,103])]:
        state = snapshot('9bq-01/A-'+tag)
        before = deepcopy(base)
        if epoch==2151:
            before['world']['player']['cell']=dest
        difference(before,state)
        compare('A',state,state)
        check(state['epoch']==epoch and state['latest'][0]['target']==dest and
              state['world']['synthesis_techniques']==base['world']['synthesis_techniques'],'location')
    check([r['epoch'] for r in rows(pages,'audit') if r['phase']=='offline' and not r['pending']
           and not r['connections']]==[2150,2152] and rows(pages,'released')[0]['epoch']==2152
           and events[2153][-1]['phase']=='offline','exit')


def audit():
    logs = read(2693784077,1785,1785)
    logs.update(read(3322876917,2122,2128))
    logs.update(read(3382895916,2149,2153))
    pages = list(map(json.loads,(ROOT/'multi-9bq-01/timeline.ndjson').read_bytes().splitlines()))
    check([e for e in VISITS if blocked(logs[e],e)[2]]==[2126],'only one blocked arrival')
    saved, = rows(logs[2128],'entry')
    check(saved['map']=='057' and saved['cell']==[91,112],'later login')
    walk(pages,logs)
    events = logs[2126]
    placement, = [r for r in events if r['id']==886]
    grid, = [r['collision'] for r in events if r['id']==885]
    tests = [(grid,'epoch',2149),(grid,'entry_generation',9),(grid,'complete',True),
             (grid,'revision',8),(placement['entity'],'resource',283),(placement['entity'],'cell',[160,104]),
             (rows(pages,'reopened')[0],'moves',1),(rows(pages,'ground')[0],'goal',[155,103])]
    for obj,key,bad in tests:
        old = obj[key]
        try:
            obj[key]=bad
            if key in ('moves','goal'):
                walk(pages,logs)
            else:
                blocked(events,2126)
        except Mismatch:
            continue
        else:
            raise Mismatch('missed negative')
        finally:
            obj[key]=old
    sizes = [blocked(logs[e],e)[0] for e in (1785,2123,2124,2125,2126)]
    check(sizes==[64,36,32,24,24],'five rectangles')
    print('Five layer-253 rectangles, 180 cells. Observed blocked: 057 six, 063 one.')
    print('First target no POST. Control walk persisted. Eight negatives rejected.')
    print('No server-side explanation of the 9bp relog inferred.')


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit()
    if sys.argv[1:]:
        from review_member_delivery import audit as delivery
        delivery()
        runtime(dict(TAILS,A=2153))
