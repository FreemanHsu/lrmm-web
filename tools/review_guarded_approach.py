"""Local 7as evidence for one guarded approach. No calls to a game process."""
import sys

from review_client_saves import check, compare, snapshot
from review_east_coast import (difference, digest, LOGIN, rows, runtime, session,
                               stable, TAILS, timeline)
from review_shore_hints import nearest, peers
from review_east_practice import LAST

END = {'B':(854,1708981192), 'C':(420,730770881)}
VISITS = {
    'B':[(847,4,'057',[173,139]),(848,5,'160',[31,85]),(849,10,'160',[41,90]),
         (850,11,'057',[176,143]),(852,16,'057',[176,143])],
    'C':[(413,4,'057',[176,139]),(414,5,'160',[29,74]),(415,10,'160',[46,88]),
         (416,11,'057',[174,139]),(418,16,'057',[174,139])],
}


def approach(events,pages,states):
    pick, = rows(pages,'near')
    click, = rows(pages,'step')
    notice, = rows(pages,'stepnote')
    legs = rows(pages,'leg')
    check(pick['enabled'] and pick['visible']=='圆圆 · Lv.1 · HP 17/17 · 约 4 格'
          and click['visible']=='圆圆 · Lv.1 · HP 17/17 · 约 5 格','visible choice')
    check(legs[2]['mono']<pick['mono']<click['mono']<legs[3]['mono']<notice['mono']<legs[4]['mono']
          and '不会自动攻击' in notice['message'],'single segment')
    check(states['field']['latest'][0]['target']==[46,88] and legs[3]['legs']==
          [r['target'] for r in states['stopped']['latest']]==[[x,90] for x in range(41,45)],'party')
    start = states['sync']
    check(start['epoch']==849 and start['latest'][1]['target']==[41,90],'caster')
    selection, = rows(pages,'selection')
    first,second = rows(pages,'reported')
    check(not selection['enabled'] and selection['label']=='1' and
          first['text'].startswith('未改选。最近的静止怪物 圆圆（28，100） 距施法宠 13 格') and
          second['text'].startswith('未改选。当前没有已确认静止位置的怪物。'),'selection')
    check([nearest(events,start,1,t) for t in
           (start['bridge_ms'],first['mono']*1000,second['mono']*1000)]==
          [(1,71,205,[42,90]),(13,90,206,[28,100]),None],'stationary')
    motion = next(e for e in events if e['epoch']==849 and e['type']=='entity'
                  and e['id']>start['last_event_id'] and e['entity']['key']=='4:71')
    check(motion['entity']['target']==[39,89] and 359<motion['bridge_ms']-start['bridge_ms']<361
          and motion['bridge_ms']<selection['mono']*1000,'movement before selection')


def verify(actor):
    b = actor=='B'
    route = ['api/move']*4+['api/resync']+['api/move']*(2 if b else 3)
    events,states = session('7as-01',actor,LAST[actor],END[actor],
                            LOGIN[:2]+route+LOGIN[2:]+LOGIN,revision='5e946fbd')
    pages = [r for r in timeline('7as-01') if r['seat']==actor]
    boot, = rows(pages,'start')
    check(boot['web']['combat-approach.js']==digest('5e946fbd','web/combat-approach.js'),'approach')
    visits = VISITS[actor]
    check([(e['epoch'],e['map'],e['cell']) for e in rows(events,'entry')]==
          [(n,m,c) for n,_,m,c in visits],'entries')
    check([(r['epoch'],r['entry'],r['map']) for r in pages if r.get('ready_edge')]==
          [(n,i,m) for n,i,m,_ in visits],'ready')
    check(not any(e['type'] in ('combat','pet_target_operation') for e in events) and
          [r['samples'] for r in rows(pages,'samples')]==[[]],'no combat')
    baseline = snapshot('8bs-01/'+actor+'-final')
    for state in states.values():
        stable(baseline,state)
    difference(states['home'],states['final'])
    compare(actor,states['final'],states['final'])
    if b:
        approach(events,pages,states)
    else:
        check(not rows(pages,'step') and not rows(pages,'selection'),'observer')
    return states


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    peers(verify('B'),verify('C'),'160',[('both',3,1),('stopped',3,1),('ready',6,11),('finish',6,11)])
    print('One approach, 13 walks, 31 updates. No attack or cast. Both saves verified.')
    if sys.argv[1:]:
        runtime(dict(TAILS,A=2153,B=854,C=420))
