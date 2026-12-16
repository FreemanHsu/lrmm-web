"""Bounded local receipts for the 8bt held preview. No live API."""
import sys

from review_client_saves import check, compare, snapshot
from review_east_coast import difference, LOGIN, rows, runtime, session, stable, TAILS, timeline
from review_shore_hints import nearest, peers
from review_guarded_approach import END

LAST = {'B':(862,1716473561), 'C':(428,737768844)}
VISITS = {
    'B':[(855,4,'057',[176,143]),(856,5,'160',[32,81]),(857,10,'160',[35,100]),
         (858,11,'057',[175,140]),(860,16,'057',[175,140])],
    'C':[(421,4,'057',[174,139]),(422,5,'160',[33,92]),(423,10,'160',[35,100]),
         (424,11,'057',[174,140]),(426,16,'057',[174,140])],
}


def verify(actor):
    b = actor=='B'
    route = ['api/move']*(4 if b else 2)+['api/resync','api/move']
    events,states = session('8bt-01',actor,END[actor],LAST[actor],
                            LOGIN[:2]+route+LOGIN[2:]+LOGIN,revision='9f1cc4a7')
    pages = [r for r in timeline('8bt-01') if r['seat']==actor]
    visits = VISITS[actor]
    check([(e['epoch'],e['map'],e['cell']) for e in rows(events,'entry')]==
          [(n,m,c) for n,_,m,c in visits],'entries')
    check([(r['epoch'],r['entry'],r['map']) for r in pages if r.get('ready_edge')]==
          [(n,i,m) for n,i,m,_ in visits],'ready')
    check(not any(e['type'] in ('combat','pet_target_operation') for e in events) and
          [r['samples'] for r in rows(pages,'samples')]==[[]],'no cast')
    baseline = snapshot('7as-01/'+actor+'-final')
    for state in states.values():
        stable(baseline,state)
    difference(states['home'],states['final'])
    compare(actor,states['final'],states['final'])
    src = states['sync']
    monster = src['world']['entities']['4:62']
    check([monster[k] for k in ('kind','resource','level','hp','max_hp','cell','entry_generation',
                                'motion_revision')]==[4,205,1,17,17,[35,93],3,0],'shared target')
    movement = next(e for e in rows(events,'entity') if e['epoch']==src['epoch']
                    and e['id']>src['last_event_id'] and e['entity']['key']=='4:62')
    m = movement['entity']
    check((movement['id'],m['cell'],m['target'],m['motion_revision'],m['entry_generation'])==
          (415 if b else 346,[35,93],[39,96],1,3),'start')
    if b:
        pick, = rows(pages,'selection')
        preview, = rows(pages,'checked')
        check(pick['enabled'] and pick['label']=='1' and preview['confirmed'] and
              preview['word']=='大地之力' and pick['mono']<=preview['mono'],'offer only')
        check(nearest(events,src,1,pick['mono']*1000)==(7,62,205,[35,93]),'pick')
        check(116<movement['bridge_ms']-preview['mono']*1000<119,'observation interval')
    else:
        check(not rows(pages,'checked') and not rows(pages,'selection'),'observer')
    return states


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    peers(verify('B'),verify('C'),'160',[('both',8,7),('field',8,7),('sync',8,5),('finish',8,5)])
    print('Both clients saw the target move. One preview, no cast. Two relogs and 22 updates verified.')
    if sys.argv[1:]:
        runtime(dict(TAILS,A=2153,B=862,C=428))
