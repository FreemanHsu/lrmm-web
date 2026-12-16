"""Read-only review of 8bu dual observations before the joint checkpoint."""
import sys
from review_client_saves import check, compare, snapshot
from review_east_coast import difference, LOGIN, rows, runtime, session, stable, TAILS, timeline
from review_shore_hints import nearest, peers
from review_moving_preview import LAST

END = {'B':(871,1723427099),'C':(436,743702473)}
VISITS = {
    'B':[(863,4,'057',[175,140]),(864,5,'160',[33,79]),(865,10,'160',[36,96]),
         (866,11,'057',[177,143]),(869,19,'057',[177,143])],
    'C':[(429,4,'057',[174,140]),(430,5,'160',[35,91]),(431,10,'160',[35,100]),
         (432,11,'057',[177,143]),(434,16,'057',[177,143])],
}


def verify(actor):
    b = actor=='B'
    route = ['api/move']*(5 if b else 3)+['api/resync']+['api/move']*(2 if b else 1)
    events,states = session('8bu-01',actor,LAST[actor],END[actor],
                            LOGIN[:2]+route+LOGIN[2:]+LOGIN,revision='7e367b62')
    pages = [r for r in timeline('8bu-01') if r['seat']==actor]
    visits = VISITS[actor]
    check([(e['epoch'],e['map'],e['cell']) for e in rows(events,'entry')]==
          [(n,m,c) for n,_,m,c in visits],'entries')
    check([(r['epoch'],r['entry'],r['map']) for r in pages if r.get('ready_edge')]==
          [(n,i,m) for n,i,m,_ in visits],'ready')
    check([e['epoch'] for e in rows(events,'phase') if e.get('reason')=='LoginRejected']==
          ([868] if b else []),'relogin')
    check(not any(e['type'] in ('combat','pet_target_operation') for e in events) and
          [r['samples'] for r in rows(pages,'samples')]==[[]] and not rows(pages,'checked'),'no cast')
    for state in states.values():
        stable(snapshot('8bt-01/'+actor+'-final'),state)
    difference(states['home'],states['final'])
    compare(actor,states['final'],states['final'])
    if b:
        check([r['visible'] for r in pages if r['kind'] in ('near','step')]==
              [f'小泥鳅 · Lv.3 · HP 20/20 · 约 {n} 格' for n in (8,4)],'approach')
        pick, = rows(pages,'selection')
        check(not pick['enabled'] and pick['label']=='2','choice')
        reports = rows(pages,'reported')
        check([nearest(events,states['sync'],2,r['mono']*1000) for r in reports]==
              [(14,137,9,[50,84]),None,None],'ranges')
        check([r['text'].split(' 请')[0] for r in reports]==[
              '未改选。最近的静止怪物 小泥鳅（50，84） 距施法宠 14 格，超过 8 格。']+
              ['未改选。当前没有已确认静止位置的怪物。']*2,'hints')
    return states


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    peers(verify('B'),verify('C'),'160',[('both',5,2),('stopped',15,7),('sync',7,2),('finish',7,2)])
    print('11 walks, 32 updates, no preview. Rejected login and both saved returns verified.')
    if sys.argv[1:]:
        runtime(dict(TAILS,A=2153,B=871,C=436))
