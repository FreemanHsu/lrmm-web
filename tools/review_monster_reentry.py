"""Private 7c-03 dual view. Audit identity boundaries before interpreting reward events.

This reads page snapshots and projected historical events, never packet bodies.
The current gateway projection is a separate in-memory comparison.
"""
from copy import deepcopy
from itertools import groupby
import sys

from review_client_saves import ROOT, Mismatch, check
from review_party_rewards import SOURCES, TAGS, audit, load, paired_page

KEY = '4:168'
# A temporary loss of visibility on A splits the middle monster in A's view.
# Keep the local generations distinct. The two histories do not share IDs.
LIVES = {
    'A': [(13,197,55,[55,0]),(46,197,52,[52]),(53,197,52,[52,8,0]),(89,247,55,[55])],
    'B': [(35,197,55,[55,0]),(78,197,52,[52,8,0]),(119,247,55,[55])],
}
SNAPS = {'A':[13,13,None,46,53,53,89], 'B':[35,35,None,78,78,78,119]}
DISPATCH = {'A':[0,1,1,2,3,4,4], 'B':[0,1,1,2,2,2,3]}
DEATHS = ((198,151),(208,143))


def interval(seat,states,rows):
    _,_,_,epochs,_,_,_,_ = SOURCES[seat]
    return [r for r in rows if r['epoch']==epochs[1] and r['id']<=states['solo']['last_event_id']]


def inspect(seat,states,rows):
    current = None
    segments, deaths, attacks, hits, removed = [],[],[],[],[]
    snapshots = {states[tag]['last_event_id']:tag for tag in TAGS[3:10]}
    seen = []
    for r in interval(seat,states,rows):
        kind = r['type']
        if kind=='entity' and r['entity']['key']==KEY:
            e = r['entity']
            check(e['id']==168 and e['kind']==4 and e['level']==11 and
                  e['status']==int(e['hp']==0) and 0<=e['hp']<=e['max_hp'],'monster')
            if current is None:
                check(e['hp']==e['max_hp'] and e['motion_revision']==0,'full entry')
                segments.append([])
            else:
                check(all(e[k]==current[k] for k in ('entry_generation','resource','max_hp')),'unannounced change')
            segments[-1].append(r)
            current = e
        elif kind=='entity_state' and r['key']==KEY:
            check(current is not None and r['status']==current['status']==1 and
                  current['hp']==0 and r['cell']==current['cell'],'death')
            deaths.append(r)
        elif kind=='entity_removed' and r['key']==KEY:
            check(current is not None,'duplicate removal')
            removed.append(r)
            current = None
        elif kind=='attack_requested' and r['target']==KEY:
            check(current and current['status']==0 and r['actor']==3,'command')
            attacks.append((r['id'],current['entry_generation']))
        elif kind=='combat' and KEY in (r['source'],r['target']):
            check(current is not None,'orphan hit')
            hits.append((r,current['entry_generation'],current['hp']))
        if r['id'] in snapshots:
            tag = snapshots[r['id']]
            seen.append(tag)
            s = states[tag]
            expected = s['world']['entities'].get(KEY)
            check((expected is None)==(current is None) and (expected is None or
                  all(expected[k]==current[k] for k in ('entry_generation','resource','hp','max_hp',
                                                        'status','cell','motion_revision'))),'snapshot')
    check(seen==TAGS[3:10],'coverage')
    check([(states[t]['world']['entities'].get(KEY) or {}).get('entry_generation') for t in seen]
          ==SNAPS[seat],'appearances')
    check([states[t]['packet_counts'].get('zone:send:122',0) for t in seen]==DISPATCH[seat],'attack counts')
    sequence = []
    for part in segments:
        e = part[0]['entity']
        hp = [v for v,_ in groupby(r['entity']['hp'] for r in part)]
        sequence.append((e['entry_generation'],e['resource'],e['max_hp'],hp))
    check(sequence==LIVES[seat] and len(removed)==len(segments)-1,'life history')
    check([tuple(r['cell']) for r in deaths]==list(DEATHS),'death count or position')
    check([tuple(seg[0]['entity']['cell']) for seg in (segments[1],segments[-1])]==
          [(208,155),(204,153)],'new arrivals')
    first,second = segments[0][0]['entity']['entry_generation'],segments[-2][0]['entity']['entry_generation']
    check([(r['source'],r['target'],r['damage'],r['opcode'],g,hp) for r,g,hp in hits]==[
        ('3:22',KEY,62,124 if seat=='A' else 123,first,0),
        ('3:23',KEY,44,123 if seat=='A' else 124,second,8),
        (KEY,'3:23',1,124,second,8),
        ('3:23',KEY,43,123 if seat=='A' else 124,second,0)],'observed combat')
    check([g for _,g in attacks]==([53,53] if seat=='A' else [35]),'command binding')
    if seat=='A':
        check(attacks[0][0]<states['stop']['last_event_id']<attacks[1][0]<hits[1][0]['id'] and
              any(r['type']=='attack_stopped' and r['id']==states['stop']['last_event_id'] for r in rows)
              and not states['stop']['world']['combat']['target'],'explicit stop')
    for death,hit,depart,part in zip(deaths,(hits[0],hits[-1]),(removed[0],removed[-1]),
                                     (segments[1],segments[-1]),strict=True):
        check(death['id']<hit[0]['id']<depart['id']<part[0]['id'],'death then tail')
        check(0<=hit[0]['bridge_ms']-death['bridge_ms']<50 and
              4990<=depart['bridge_ms']-death['bridge_ms']<=5050,'observed delay')
    for lo,hi,death,hit in [('near1','near2',deaths[0],hits[0]),('stop','switched',deaths[-1],hits[-1])]:
        start,end = states[lo]['last_event_id'],states[hi]['last_event_id']
        growth, = [r for r in rows if start<r['id']<=end and r['type']=='player_growth']
        check(start<death['id']<hit[0]['id']<growth['id']<=end,'growth order')
    return segments,removed


def overlap(a,b):
    left,lost = a
    right,kept = b
    for i,j in ((1,0),(-1,-1)):
        check(abs(left[i][0]['bridge_ms']-right[i][0]['bridge_ms'])<50 and
              abs(lost[j]['bridge_ms']-kept[j]['bridge_ms'])<50,'common boundary')

    def walk(r):
        m = r['entity']
        return m['cell'],m.get('target'),m['hp']

    # The other page supplies the missing 217,149 -> 215,146 step.
    before,after = left[1][-1],left[2][0]
    during, = [r for r in right[1] if lost[1]['bridge_ms']<r['bridge_ms']<after['bridge_ms']]
    i = right[1].index(during)
    check(walk(before)==walk(right[1][i-1])==([215,156],[217,149],52) and
          walk(during)==([217,149],[215,146],52) and walk(after)==([215,146],None,52) and
          walk(left[2][1])==walk(right[1][i+1])==([215,146],[209,141],52),'visibility bridge')
    check(7600<after['bridge_ms']-lost[1]['bridge_ms']<7800,'visibility gap')


def comparison(seat,states,rows):
    # Old combat records do not carry a spawn ID. At a new appearance
    # feed only actual entry fields, not later HP projections from that build.
    sys.path.insert(0,str(ROOT.parent/'gateway'))
    try:
        from gameplay import observe_combat_entry, bind_combat_actor, bind_attack_event
    finally:
        sys.path.pop(0)
    owner = SOURCES[seat][4]
    world = dict(player=dict(entity_id=owner),entities={})
    entries, trace = {}, []
    visible = world['entities']
    for r in interval(seat,states,rows):
        kind = r['type']
        if kind=='entity' and r['entity']['key']==KEY and KEY not in visible:
            old = entries.get(KEY)
            e = visible[KEY] = deepcopy(r['entity'])
            observe_combat_entry(entries,e)
            if old:
                # Even a late acknowledgement for the old generation cannot
                # make a new hit attributable to this local actor.
                bind_combat_actor(entries,KEY,old[0],3)
                stale = dict(opcode=123,source=f'3:{owner}',target=KEY)
                check(bind_attack_event(stale,world,entries) is None and
                      stale.get('target_unresolved') is True,'stale authority')
        elif kind=='entity_removed' and r['key']==KEY:
            del visible[KEY]
        elif kind=='entity_state' and r['key']==KEY:
            visible[KEY].update(hp=0,status=r['status'])
        elif kind=='attack_requested' and r['target']==KEY:
            bind_combat_actor(entries,KEY,visible[KEY]['entry_generation'],r['actor'])
        elif kind=='combat' and KEY in (r['source'],r['target']):
            event = {k:r[k] for k in ('source','target','opcode','damage','flags','extra')}
            hp = bind_attack_event(event,world,entries)
            role = 'target' if r['target']==KEY else 'source'
            if hp is not None:
                check(hp is visible[KEY] and hp['hp']>0 and hp['status']==0,'HP binding')
                hp['hp'] -= event['damage']
                trace.append(('bound',hp['hp']))
            elif event.get('received_after_death'):
                check(event['target_entry_generation']==visible[KEY]['entry_generation'] and
                      visible[KEY]['hp']==0,'tail binding')
                trace.append(('tail',0))
            else:
                check(event[role+'_unresolved'] is True and role+'_entry_generation' not in event,
                      'unresolved identity')
                trace.append(('unknown',visible[KEY]['hp']))
    expected = [('tail',0)]+([('bound',8),('unknown',8),('tail',0)] if seat=='A' else
                             [('unknown',52),('unknown',52),('unknown',0)])
    check(trace==expected and visible[KEY]['resource']==247 and visible[KEY]['hp']==55,'current projection')


def reject(action,expected):
    try:
        action()
    except Mismatch as exc:
        check(str(exc)==expected,'unexpected rejection')
        return
    raise Mismatch('accepted changed history')


def main():
    paired = {seat:load(seat) for seat in 'AB'}
    paired_page(paired)
    inputs = {}
    for seat,(states,rows) in paired.items():
        audit(seat,states,rows)
        inputs[seat] = inspect(seat,states,rows)
        comparison(seat,states,rows)
    overlap(inputs['A'],inputs['B'])
    for seat,number,field,value,reason in (
        ('A',4174,'entry_generation',46,'unannounced change'),
        ('A',4174,'hp',8,'full entry'),
        ('A',4345,'cell',[198,151],'death'),
        ('A',4331,'damage',43,'observed combat'),
        ('A',4249,'type','notice','explicit stop'),
        ('A',4353,'opcode',124,'observed combat'),
        ('B',3712,'status',0,'death'),
        ('B',3819,'motion_revision',1,'full entry'),
        ('B',4079,'source','3:22','observed combat'),
        ('B',4113,'resource',197,'unannounced change'),
        ('B',4103,'bridge_ms',0,'observed delay'),
    ):
        states,original = paired[seat]
        rows = deepcopy(original)
        item, = [r for r in rows if r['id']==number]
        item.get('entity',item)[field] = value
        reject(lambda:inspect(seat,states,rows),reason)
    changed = deepcopy(inputs['B'])
    changed[0][1][4]['entity']['target'] = [215,145]
    reject(lambda:overlap(inputs['A'],changed),'visibility bridge')
    print('7c-03: two paired deaths, one single-view gap, later resource change. '
          'Both projections and balances checked, twelve negatives rejected.')


if __name__=='__main__':
    try:
        main()
    except Mismatch as exc:
        sys.exit(f'Monster history mismatch: {exc}')
    except (OSError, KeyError, TypeError, ValueError, IndexError, ImportError):
        sys.exit('Local history unavailable or malformed.')
