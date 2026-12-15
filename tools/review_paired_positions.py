"""Replay the paired 160 samples, including conflicting reports of a single monster."""
import sys

from review_client_saves import check, compare, snapshot
from review_december_checkpoint import WINDOWS
from review_east_coast import difference, LOGIN, rows, runtime, session, stable, timeline
from review_shore_hints import nearest, peers

PREV = {s: values[1] for s, values in WINDOWS.items()}
BV = dict(PREV, B=(886,1733908172), C=(453,762149621))
BW = dict(BV, B=(895,1741951907), C=(462,768084597))
ROUTES = {
    ('8bv-01','B'): [(878,8,177,143),(879,9,33,77),(881,17,34,102),(882,18,175,143),(884,23,175,143)],
    ('8bv-01','C'): [(446,4,177,143),(447,5,30,91),(448,10,35,100),(449,11,174,140),(451,16,174,140)],
    ('8bw-01','B'): [(887,4,175,143),(888,5,36,75),(889,10,39,106),(890,11,175,142),(893,20,175,142)],
    ('8bw-01','C'): [(454,4,174,140),(455,5,30,91),(457,13,35,100),(458,14,177,139),(460,19,177,139)],
}


def trip(run, actor):
    first, owner = run=='8bv-01', actor=='B'
    prior,start,end = ('joint-audit-04',PREV,BV) if first else ('8bv-01',BV,BW)
    route = ['api/move']*((5 if first else 6) if owner else 3)
    route += ['api/resync']+['api/move']*(2 if owner else 1)
    events,states = session(run,actor,start[actor],end[actor],LOGIN[:2]+route+LOGIN[2:]+LOGIN,
                            revision='55aa12d3')
    pages = [p for p in timeline(run) if p['seat']==actor]
    visits = ROUTES[run,actor]
    maps = ['057','160','160','057','057']
    check([(r['epoch'],r['entry'],r['map']) for r in pages if r.get('ready_edge')]==
          [(n,i,m) for (n,i,_,_),m in zip(visits,maps)],'browser entries')
    check([(e['epoch'],e['map'],e['cell']) for e in rows(events,'entry')]==
          [(n,m,[x,y]) for (n,_,x,y),m in zip(visits,maps)],'server entries')
    check([e['epoch'] for e in rows(events,'phase') if e.get('reason')=='LoginRejected']==
          ([880] if first and owner else [456] if not first and not owner else []),'login')
    check(not any(e['type'] in ('combat','pet_target_operation') for e in events) and
          [p['samples'] for p in rows(pages,'samples')]==[[]],'no skill')
    base = snapshot(prior+'/'+actor+'-final')
    difference(base, states['before'])
    for state in states.values():
        stable(base,state)
    difference(states['home'],states['relog'])
    compare(actor,states['relog'],states['final'])
    if not owner:
        check(not rows(pages,'selection') and not rows(pages,'checked'),'observer')
    else:
        pick, = rows(pages,'selection')
        check(pick['enabled'] is first and pick['label']==('1' if first else '2'),'selection')
        origin = states['sync']
        if first:
            check(nearest(events,origin,1,pick['mono']*1000)==(2,58,4,[34,100]),'selection range')
            offer, = rows(pages,'checked')
            check(offer['confirmed'] and offer['word']=='大地之力' and
                  pick['mono']<=offer['mono']<states['cast0']['bridge_ms']/1000,'preview')
            report, = rows(pages,'reported')
            check(report['text'].startswith('目标已开始移动，预览已取消。'),'cancel')
        else:
            check(not rows(pages,'checked') and 'cast0' not in states,'no preview')
            hints = rows(pages,'reported')
            check([nearest(events,origin,2,r['mono']*1000) for r in hints]==
                  [None,(18,115,206,[28,88]),None],'ranges')
            check('圆圆（28，88） 距施法宠 18 格' in hints[1]['text'],'distance')
    return states,events


def conflict(left,right,events):
    times = []
    for seat,data in [('B',left),('C',right)]:
        state = data['cast0']
        m = state['world']['entities']['4:58']
        check(m==data['sync']['world']['entities']['4:58'] and
              [m[k] for k in ('resource','level','status','hp','max_hp','motion_revision')]==
              [4,1,0,17,17,0],'target')
        if seat=='B':
            check(m['cell']==[34,100] and 'target' not in m and 'deadline' not in m,'owner')
        else:
            check(m['cell']==[34,101] and m['target']==[34,100] and 'deadline' in m,'observer')
        times.append(m['received_ms'])
        next_event = next(e for e in events[seat] if e['epoch']==state['epoch'] and
                          e['id']>state['last_event_id'] and e['type'] in ('entity','entity_removed')
                          and e.get('entity',e).get('key')=='4:58')
        new = next_event['entity']
        check(new['cell']==[34,100] and new['target']==[32,107] and new['motion_revision']==1
              and new['entry_generation']==m['entry_generation'] and
              660<next_event['bridge_ms']-state['bridge_ms']<665,'new movement')
    check(2242<times[0]-times[1]<2244,'report separation')


def audit():
    for run in ('8bv-01','8bw-01'):
        left,one = trip(run,'B')
        right,two = trip(run,'C')
        if run=='8bv-01':
            observations = [('both',4,6),('field',15,9),('sync',9,5),('cast0',9,5),('finish',9,5)]
            conflict(left,right,{'B':one,'C':two})
        else:
            observations = [('both',8,8),('field',14,11),('sync',8,8),('finish',8,8)]
        peers(left,right,'160',observations)
        for tag,_,_ in observations:
            check(abs(left[tag]['bridge_ms']-right[tag]['bridge_ms'])<2,'sample separation')
    print('Nine pairs, one conflicting movement, no confirmed input. Four saves verified.')


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit()
    if sys.argv[1:]:
        runtime({s:end[0] for s,end in BW.items()})
