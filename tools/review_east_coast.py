"""Private dual-client 017 replay. Only read the original bounded local runs."""
from copy import deepcopy
from itertools import groupby
import json
import sys

from review_client_saves import check, Mismatch, snapshot
from review_member_delivery import TAILS, runtime
from review_north_observers import timeline, gauges, digest, FILES
from review_town_returns import RUNTIME, rows, LOGIN, difference

ATTEMPT = {
    'B':((792,1630988056),(799,1639297100),[177,84],[26,185],[175,85]),
    'C':((361,664389146),(368,672662796),[173,84],[22,185],[175,83]),
}


def read(actor,start,end):
    before,first = start
    last,limit = end
    with (RUNTIME[actor]/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(first)
        events = list(map(json.loads,stream.read(limit-first).splitlines()))
    check([n for n,g in groupby(e['epoch'] for e in events)]==list(range(before+1,last+1))
          and events[-1].get('phase')=='offline','bounded exit')
    return events


def session(run,actor,start,end,expected,*,revision='d5a4f095',handoffs=None):
    pages = [r for r in timeline(run) if r['seat']==actor]
    events = read(actor,start,end)
    version, = rows(pages,'start')
    check(all(version['web'][name]==digest(revision,'web/'+name)
              for name in (*FILES,'daily-route.js','pet-target-ui.js','npc-ui.js','minimap-ui.js')),'client')
    check((version['epoch'],rows(pages,'offset')[0]['offset'])==start and
          [r['epoch'] for r in rows(pages,'released')]==[end[0]-1],'leases')
    check(not any(r['kind'] in ('denied','failure','requestfailed','pageerror','consoleerror')
                  for r in pages),'page')
    check([r['path'] for r in rows(pages,'request')]==expected and
          [(r['path'],r['status']) for r in rows(pages,'response')]==[(p,200) for p in expected],'actions')
    legs = rows(pages,'leg')
    members = 4 if actor=='B' else 1
    check(len(legs)==expected.count('api/move') and all(len(r['legs'])==members for r in legs),'legs')
    arrivals = {e['epoch']:e['cell'] for e in rows(events,'entry')}
    last = {}
    moves = []
    for r in legs:
        epoch = r['epoch']
        for i,cell in enumerate(r['legs']):
            previous = last.get((epoch,i),arrivals[epoch])
            if cell!=previous:
                moves.append((epoch,i,cell))
            last[epoch,i] = cell
    for kind in ('wire_update','update'):
        check([(e['epoch'],e['slot'],e['target']) for e in rows(events,kind)]==moves,'receipt')
    audits = rows(pages,'audit')
    # gateway/client.py counts zone connections since this client was built,
    # including handoffs. This is not a count of simultaneously open sockets.
    if handoffs is None:
        handoffs = {802:2,806:2,807:2,371:2,372:3,373:3} if run=='9br-02' else {}
    for r in audits:
        phase = 'online' if r['map'] else 'offline'
        count = handoffs.get(r['epoch'],1) if r['map'] else 0
        check(not r['pending'] and (r['phase'],r['connections'])==(phase,count),'session')
    check(not any(e['type'] in ('attack_requested','pickup_requested','inventory_delta',
              'skill_operation') for e in events),'unexpected operation')
    return events,{r['tag']:snapshot(run+'/'+actor+'-'+r['tag']) for r in audits if r['map']}


def stable(base,state):
    prior = deepcopy(base)
    prior['world'].update(map=state['world']['map'])
    prior['world']['player']['cell'] = state['world']['player']['cell']
    difference(prior,state)
    check(prior['world']['synthesis_techniques']==state['world']['synthesis_techniques']
          and state['pending'] is None and state['phase']=='online','save')


def first():
    for actor,(start,end,origin,north,home) in ATTEMPT.items():
        events,states = session('9br-01',actor,start,end,LOGIN[:2]+['api/move']*2+LOGIN[2:]+LOGIN)
        check([e['map'] for e in rows(events,'entry')]==['057','003','057','057']
              and [e['cell'] for e in rows(events,'entry')]==[origin,north,home,home],'first route')
        check(list(states)==['before','north','home','relog','final'],'first tags')
        for state in states.values():
            stable(snapshot('8bn-03/'+actor+'-final'),state)
        difference(states['home'],states['final'])

def duo(left,right,tag):
    b,c = left[tag]['world'],right[tag]['world']
    gauges(b)
    for own,other in ((b,c),(c,b)):
        check(own['map']=='017' and '1' not in own['quests'] and '2' not in own['quests'],'tree history')
        peer = other['player']
        hero = own['entities']['3:'+str(peer['entity_id'])]
        check(hero['name']==peer['name'] and hero['status']!=1,'peer')
        if tag in ('both','aligned'):
            tree, = [e for e in own['entities'].values() if e['kind']==5 and e['resource']==251]
            check(tree['cell']==[125,87],'tree')
        if own is c:
            generation,pets,owners = {
                'both':(27,[28,25,26],[27,None,None]),
                'aligned':(30,[31,32,33],[30]*3),
                'herd':(57,[58,59,60],[57]*3),
                'rest':(67,[68,69,70],[67]*3),
            }[tag]
            check(hero['entry_generation']==generation,'avatar')
            for i in range(3):
                pet = c['entities'][f"{i}:{hero['id']}"]
                same = b['pets'][f"0:{i}"]
                check(pet['entry_generation']==pets[i] and pet['owner_entry_generation']==owners[i]
                      and (pet['level'],pet['resource'])==(same['level'],same['resource']),'appearance')


END = {'B':(811,1656233416),'C':(377,684323734)}
TRIP = {
    'B':[(800,4,'057',[175,85]),(801,5,'003',[24,184]),(802,6,'017',[36,137]),
         (804,14,'017',[121,91]),(805,19,'017',[179,92]),(806,20,'003',[227,31]),
         (807,21,'057',[174,81]),(809,26,'057',[174,81])],
    'C':[(369,4,'057',[175,83]),(370,5,'003',[26,178]),(371,6,'017',[36,133]),
         (372,7,'003',[230,29]),(373,8,'057',[177,81]),(375,13,'057',[177,81])],
}


def coast(actor):
    moves = ['api/move']
    sync = ['api/resync']
    b = actor=='B'
    route = moves*44+sync+moves*11+sync+moves*52 if b else moves*105
    run = '9br-02'
    events,states = session(run,actor,ATTEMPT[actor][1],END[actor],LOGIN[:2]+route+LOGIN[2:]+LOGIN)
    seat = [r for r in timeline(run) if r['seat']==actor]
    check([(r['epoch'],r['map'],r['cell']) for r in rows(events,'entry')]==
          [(n,m,t) for n,_,m,t in TRIP[actor]],'landings')
    check([(r['epoch'],r['entry'],r['map']) for r in seat if r.get('ready_edge')]==
          [(n,i,m) for n,i,m,_ in TRIP[actor]],'loaded maps')
    check([(r['epoch'],r['label'],r['enabled']) for r in rows(seat,'selection')]==
          ([(804,'2',False),(804,'1',False),(805,'2',True),(805,'1',False)] if b else []),'selection')
    check([r['samples'] for r in rows(seat,'samples')]==[[]],'no effect observed')
    check([(r['epoch'],r['retry']) for r in rows(events,'phase') if r['phase']=='reconnecting']==
          ([(802,0),(802,1),(803,2),(804,2),(804,3)] if b else []),'recovery')
    if b:
        check(any(r['epoch']==803 and r.get('reason')=='LoginRejected' for r in rows(events,'phase')),
              'retry preserved')
    check(not any(e['type'] in ('combat','pet_target_operation') for e in events)
          and all(e['operation'] is None for e in rows(events,'pet_target_state')),'no cast')
    for tag,state in states.items():
        stable(snapshot('9br-01/'+actor+'-final'),state)
        check(not any(state['packet_counts'].get('zone:'+k) for k in
                      ('send:152','receive:153','receive:154')),'no skill packets')
        if tag in ('shrine','both','aligned','herd','pigs','rest','idle'):
            check(state['latest'][0]['target']==([121,91] if tag in ('shrine','both','aligned')
                                                else [179,92]),'route landmarks')
    difference(states['home'],states['final'])
    return states


def audit():
    first()
    b,c = coast('B'),coast('C')
    for tag in ('both','aligned','herd','rest'):
        duo(b,c,tag)
    peer = str(b['both']['world']['player']['entity_id'])
    def entities(tag):
        return c[tag]['world']['entities']
    for tag,obj,key,bad in [
          ('both',entities('both')['1:'+peer],'owner_entry_generation',27),
          ('both',entities('both')['2:'+peer],'owner_entry_generation',27),
          ('aligned',entities('aligned')['0:'+peer],'owner_entry_generation',27),
          ('aligned',entities('aligned')['3:'+peer],'entry_generation',27),
          ('both',c['both']['world']['quests'],'1',2),
          ('herd',entities('herd')['2:'+peer],'resource',327),
          ('rest',b['rest']['world']['pets']['0:1']['stats'],11,55)]:
        present = key in obj if isinstance(obj,dict) else True
        prior = obj[key] if present else None
        try:
            obj[key] = bad
            duo(b,c,tag)
        except Mismatch:
            continue
        else:
            raise Mismatch('negative accepted')
        finally:
            if present:
                obj[key]=prior
            else:
                del obj[key]
    print('Initial menu stop preserved. Coast trip 212 walks, two syncs and both saves verified.')
    print('Seven false bindings, prerequisite and gauge controls rejected. No dialogue or cast submitted.')


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit()
    if sys.argv[1:]:
        runtime(dict(TAILS,A=2153,B=811,C=377))
