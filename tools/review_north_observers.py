"""Private 8bn audit. No connections or automatic gameplay. No role names in output."""
from copy import deepcopy
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_member_delivery import TAILS, audit as delivery, runtime
from review_pet_observers import FILES, digest, one, matching
from review_town_landings import audit as landings
from review_town_returns import RUNTIME, LOGIN, rows, difference

BASE = {'B':'9bo-02/B-saved','C':'10az-02-delivered/C-result'}
ENDS = dict(TAILS,A=2153,B=792,C=361)
STARTS = {'B':(784,1614545227), 'C':(354,650030502)}
ENTRIES = {
    'B':[(785,4,'057',[94,113]),(786,5,'003',[22,178]),(787,10,'003',[30,178]),
         (788,11,'057',[177,84]),(790,16,'057',[177,84])],
    'C':[(355,4,'057',[117,99]),(356,5,'003',[23,180]),
         (357,6,'057',[173,84]),(359,11,'057',[173,84])],
}


def timeline(run):
    return list(map(json.loads,(ROOT/f'multi-{run}/timeline.ndjson').read_bytes().splitlines()))


def first():
    pages = timeline('8bn-01')
    check([(r['seat'],r['path']) for r in rows(pages,'request')]==[('B',p) for p in LOGIN],'first')
    for label in ('before','first'):
        state = snapshot('8bn-01/B-'+label)
        difference(snapshot(BASE['B']),state)
        check(state['epoch']==782 and state['social']['friends_known'] and state['social']['friends']==0,
              'narrow visibility')
    check(one(pages,'released',seat='B')['epoch']==783 and
          one(pages,'released',seat='C')['epoch']==one(pages,'start',seat='C')['epoch']==353,'early close')
    with (RUNTIME['C']/'standalone-events.ndjson').open('rb') as f:
        f.seek(650029515)
        end = list(map(json.loads,f.read(STARTS['C'][1]-650029515).splitlines()))
    check([r['type'] for r in end]==['storage_session','shop_session','pet_revive_service',
          'pet_synthesis_service','phase','hero_revival'] and all(r['epoch']==354 for r in end)
          and end[-2]['phase']=='offline' and end[-1]['state']==
          dict(eligible=False,death_revision=0,operation=None),'unused gateway tail')


def events(actor):
    previous,offset = STARTS[actor]
    result = []
    with (RUNTIME[actor]/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(offset)
        for line in stream:
            e = json.loads(line)
            check(previous<e['epoch']<=ENDS[actor],'range')
            result.append(e)
            if e['epoch']==ENDS[actor] and e.get('phase')=='offline':
                return result
    raise Mismatch('exit not recorded')


def route(actor,pages,log):
    start = one(pages,'start')
    check(all(start['web'][name]==digest('3d9cce5e','web/'+name)
              for name in (*FILES,'minimap-ui.js')),'version')
    check((start['epoch'],one(pages,'offset')['offset'])==STARTS[actor] and
          one(pages,'released')['epoch']==ENDS[actor]-1,'bounded run')
    b = actor=='B'
    expected = LOGIN[:2]+['api/move']*(14 if b else 10)+(['api/resync'] if b else [])+['api/move']*2+LOGIN[2:]+LOGIN
    check([r['path'] for r in rows(pages,'request')]==expected and
          [(r['path'],r['status']) for r in rows(pages,'response')]==[(p,200) for p in expected],'actions')
    check(not any(r['kind'] in ('failure','pageerror','requestfailed','denied') for r in pages),'page')
    check([(r['label'],r['epoch'],r['enabled']) for r in rows(pages,'selection')]==
          ([('2',786,False),('1',786,False),('2',787,False),('1',787,False)] if b else []),'pick')
    check(one(pages,'samples')['samples']==[],'animation samples')
    check([(r['epoch'],r['map'],r['cell']) for r in rows(log,'entry')]==
          [(n,m,c) for n,_,m,c in ENTRIES[actor]],'entry sequence')
    check(not any(e['type'] in ('combat','attack_requested','pickup_requested','inventory_delta',
              'skill_operation','pet_target_operation') for e in log)
          and all(e['operation'] is None for e in rows(log,'pet_target_state')),'action history')
    legs = rows(pages,'leg')
    expected_moves = [(r['epoch'],i,target) for r in legs for i,target in enumerate(r['legs'])]
    check(len(legs)==expected.count('api/move') and len(expected_moves)==(64 if b else 12),'party')
    for kind in ('wire_update','update'):
        check([(e['epoch'],e['slot'],e['target']) for e in rows(log,kind)]==expected_moves,'motion')
    check([(r['epoch'],r['map']) for r in pages if r.get('ready_edge')]==
          [(n,m) for n,_,m,_ in ENTRIES[actor]],'ready')


def saves(actor,pages):
    states = {}
    origin = snapshot(BASE[actor])
    expected = ['before','north']+(['sync'] if actor=='B' else [])+['idle','home','off','relog','final','done']
    check([r['tag'] for r in rows(pages,'audit')]==expected,'audits')
    for r in rows(pages,'audit'):
        tag = r['tag']
        state = snapshot(f'8bn-03/{actor}-{tag}')
        check(state['pending'] is None and not r['pending'] and state['epoch']==r['epoch']
              and state['entry_generation']==r['entry'],'audit binding')
        if tag in ('off','done'):
            check(state['phase']=='offline' and not r['connections'],'offline')
            continue
        idx = {'before':0,'north':1,'sync':2,'idle':-3,'home':-2,'relog':-1,'final':-1}[tag]
        epoch,entry,zone,cell = ENTRIES[actor][idx]
        check((r['epoch'],r['entry'],r['map'],r['connections'])==(epoch,entry,zone,1),'scope')
        ref = deepcopy(origin)
        ref['world'].update(map=zone)
        ref['world']['player']['cell'] = cell
        difference(ref,state)
        check(state['world']['synthesis_techniques']==ref['world']['synthesis_techniques'] and
              not any(state['packet_counts'].get('zone:'+k) for k in
                      ('send:152','receive:153','receive:154')),'skill packets')
        check(state['operations']==({'pet_synthesis_operation':'confirmed'} if actor=='B' else {}),'history')
        if zone=='057':
            compare(actor,state,state)
        states[tag]=state
    difference(states['home'],states['final'])
    return states['idle']


def gauges(world):
    for i,(resource,hp,mp) in enumerate(((341,1051,85),(327,992,78),(254,368,41))):
        pet = world['pets']['0:'+str(i)]
        check((pet['resource'],pet['hp'],pet['max_hp'])==(resource,hp,hp)
              and pet['stats'][10:14]==[hp,mp,hp,mp],'pet HP and MP')


def encounter(states):
    gauges(states['B']['world'])
    for actor,peer in ('BC','CB'):
        world = states[actor]['world']
        other = states[peer]['world']['player']
        avatar = world['entities']['3:'+str(other['entity_id'])]
        check(avatar['name']==other['name'] and avatar['status']!=1,'peer')
        mobs = [r for r in world['entities'].values() if r['kind']==4]
        check(len(mobs)==1 and mobs[0]['cell']==[38,163] and mobs[0]['target']==[36,157],'moving monster')
        if actor=='C':
            for i,resource in enumerate((341,327,254)):
                pet = world['entities'][str(i)+':'+str(other['entity_id'])]
                own = states[peer]['world']['pets']['0:'+str(i)]
                check(pet['owner_entry_generation']==avatar['entry_generation']
                      and pet['level']==own['level'] and pet['resource']==own['resource']==resource
                      and pet['cell']==[30,178],'observer pet')


def audit():
    first()
    for tag in ('8x-01/B-hold','8bn-03/B-final'):
        gauges(snapshot(tag)['world'])
    pages = timeline('8bn-03')
    check({r['seat'] for r in pages}==set(BASE),'two roles')
    idle = {}
    for actor in BASE:
        seat = [r for r in pages if r['seat']==actor]
        route(actor,seat,events(actor))
        idle[actor]=saves(actor,seat)
    encounter(idle)
    b = idle['B']['world']
    c = idle['C']['world']
    peer = str(b['player']['entity_id'])
    for obj,key,bad in [(b['pets']['0:0']['stats'],11,62),(b['pets']['0:1']['stats'],11,55),
                        (b['pets']['0:0'],'hp',85),(b['pets']['0:2']['stats'],12,41),
                        (c['entities']['1:'+peer],'owner_entry_generation',0),
                        (c['entities']['2:'+peer],'resource',341),
                        (c['entities']['3:'+peer],'status',1),
                        (next(r for r in b['entities'].values() if r['kind']==4),'target',[38,163])]:
        old = obj[key]
        try:
            obj[key] = bad
            encounter(idle)
        except Mismatch:
            continue
        else:
            raise Mismatch('accepted stale peer/target')
        finally:
            obj[key] = old
    print('Two entrances and returns, 28 walks, one position refresh. No cast or MP debit.')
    print('Eight observer controls rejected. Both independent saves agree.')


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit()
    if sys.argv[1:]:
        landings()
        delivery()
        runtime(ENDS)
