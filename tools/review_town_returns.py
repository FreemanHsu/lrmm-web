"""Bounded, local-only 9bn / 9bo / 9bp replay. Never copy raw packets or character names."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_moving_peer import ROOTS, rows
from review_tree_survey import versions
from review_return_positions import difference

VERSION = '0b0200f0'
RUNS = {
    '9bn-01': {'A':(3307836520,2114,2116)},
    '9bn-02': {'A':(3311797614,2117,2121)},
    '9bo-01': {'B':(1600312253,773,775), 'C':(614301375,333,338)},
    '9bo-02': {'B':(1601267722,776,781)},
    '9bp-01': {'A':(3322876917,2122,2130)},
}
HOME = ROOTS['A']
RUNTIME = dict(ROOTS, B=HOME/'expansion/account/runtime', C=HOME/'client-7-10/observer/runtime')
LOGIN = ['api/login','api/characters/select','api/logout']
SCROLL = 'api/inventory/use-return-scroll'
FARE = 'api/npc/fare'


def read(run, seat):
    folder = ROOT/('multi-'+run)
    pages = [e for e in map(json.loads,(folder/'timeline.ndjson').read_text().splitlines()) if e['seat']==seat]
    start, = rows(pages,'start')
    versions(start,VERSION)
    for file in ('web/return-scroll-ui.js','web/fare-ui.js','gateway/return_scroll_session.py'):
        area, name = file.split('/')
        content = subprocess.check_output(['git','show',VERSION+':'+file],cwd=ROOT.parent)
        check(sha256(content).hexdigest()==start[area][name],'version')
    offset,first,last = RUNS[run][seat]
    events = []
    with (RUNTIME[seat]/'standalone-events.ndjson').open('rb') as f:
        f.seek(offset)
        for line in f:
            event=json.loads(line)
            check(first<=event['epoch']<=last,'log range')
            events.append(event)
            if event['epoch']==last and event.get('phase')=='offline':
                break
    check(events[0]['epoch']==first and events[-1]['epoch']==last and events[-1]['phase']=='offline','range')
    release, = rows(pages,'released')
    check(release['epoch']==last-1,'release')
    if run!='9bp-01':
        safe, = rows(pages,'safety')
        check(safe['same_journals'],'history')
    check(not any(r['kind'] in ('denied','halt','failure','error','pageerror','consoleerror') for r in pages),'page')
    check(not any(r['type'] in ('combat','attack_requested','pickup_requested') for r in events),'action')
    for r in rows(pages,'audit'):
        check(not r['pending'] and (r['phase']=='online' or r['phase']=='offline' and not r['connections']),'audit')
    requests=[e['path'] for e in rows(pages,'request')]
    failure=['api/move'] if run=='9bn-02' else []
    check([e['path'] for e in rows(pages,'requestfailed')]==failure,'response loss')
    check([(e['path'],e['status']) for e in rows(pages,'response')]==[(p,200) for p in requests if p not in failure],'HTTP')
    states={r['tag']:snapshot(f'{run}/{seat}-'+r['tag']) for r in rows(pages,'audit') if r['phase']=='online'}
    return requests,pages,events,states


def town():
    baseline=snapshot('10ax-01/A-final')
    requests,_,_,st=read('9bn-01','A')
    check(requests==LOGIN and not st['initial']['social']['friends_known'],'no list')
    difference(baseline,st['initial'])
    requests,pages,events,st=read('9bn-02','A')
    check(requests==LOGIN[:2]+['api/move']+LOGIN[2:]+LOGIN,'one walk')
    loss,=rows(pages,'lost')
    check(loss['status']==200 and len(rows(events,'wire_update'))==len(rows(events,'update'))==4,'lost response')
    check([(r['tag'],r['enabled'],r['warning'],r['preview'],r['confirmed']) for r in rows(pages,'scroll')]==[
        ('initial',True,False,True,False),('lost',False,True,False,False),
        ('refresh',False,True,False,False),('final',True,False,True,False)],'cancel')
    for key,state in st.items():
        expected=deepcopy(baseline)
        if key=='final':
            expected['world']['player']['cell']=[118,99]
        compare('A',expected,state)
        check(state['epoch']==(2119 if key=='final' else 2117) and state['world']['inventory']['pocket']['1']['count']==89
              and not state['packet_counts'].get('zone:send:132'),'no use')
    return st['final']


def scroll(seat, st, events):
    old=snapshot('8x-01/'+seat+'-hold')
    start, count, cell = (776,84,[94,113]) if seat=='B' else (333,97,[89,109])
    before,preview,arrival,saved=[st[t] for t in ('before','preview','arrival','saved')]
    difference(old,before)
    difference(before,preview)
    difference(before,arrival,returned=True)
    difference(arrival,saved)
    check([s['epoch'] for s in (before,preview,arrival,saved)]==[start,start,start+1,start+3],'new entry')
    check([s['world']['inventory']['pocket']['1']['count'] for s in (before,preview,arrival,saved)]==
          [count,count,count-1,count-1],'stack')
    check(arrival['world']['player']['cell']==cell and len(rows(events,'map_leave'))==1
          and not rows(events,'update'),'destination')
    check([arrival['packet_counts'][k] for k in ('zone:send:132','zone:receive:133')]==[1,1]
          and not saved['packet_counts'].get('zone:send:132'),'one use')
    ops=[e['operation'] for e in rows(events,'return_scroll_operation') if e.get('operation')]
    check([o['status'] for o in ops]==['pending','transitioning','transitioning','confirmed','confirmed']
          and len({o['request_id'] for o in ops})==1 and ops[-1].get('prior_session') is True,'single receipt')
    check(ops[-2]['observed']==dict(source85=True,transition=True,entry_inventory=True)
          and ops[-2]['to']==dict(map='057',cell=cell,epoch=start+1)
          and ops[-2]['item']==before['world']['inventory']['pocket']['1'],'proof')


def journeys():
    requests,_,_,st=read('9bo-01','B')
    check(requests==LOGIN and difference(snapshot('8x-01/B-hold'),st['before'])==
          {i:[96,97,98,99] for i in range(3)},'halt')
    difference(st['before'],st['halt'])
    for offset in (0, 1, 92, 95, 96, 100, 119):
        altered=deepcopy(st['halt'])
        pet=altered['world']['pets']['0:1']
        raw=bytearray.fromhex(pet['record_hex'])
        raw[offset]^=1
        for target in (pet,pet['origin']):
            target.update(record_hex=raw.hex(),raw_hash=sha256(raw).hexdigest())
        reject(difference,st['before'] if offset==96 else snapshot('8x-01/B-hold'),altered)
    for seat,run in [('B','9bo-02'),('C','9bo-01')]:
        requests,pages,events,st=read(run,seat)
        check(requests==LOGIN[:2]+[SCROLL]+LOGIN[2:]+LOGIN and len(rows(pages,'approved'))==1,'scroll requests')
        scroll(seat,st,events)
        for path,key,value in [('arrival','count',0),('saved','count',0),('before','option',3)]:
            bad=deepcopy(st)
            bad[path]['world']['inventory']['pocket']['1'][key]=value
            reject(scroll,seat,bad,events)


def reject(fn,*args):
    try:
        fn(*args)
    except Mismatch:
        return
    raise Mismatch('negative accepted')


def fares(st,events,pages,ledgers):
    balance=107904677
    base=st['first']
    compare('A',snapshot('9bn-02/A-final'),base)
    route=['057','059','063','060','057','057']
    cells=[[118,99],[84,154],[124,68],[70,78],[158,104],[91,112]]
    epochs=[2122,2123,2124,2125,2126,2128]
    check([(e['epoch'],e['map'],e['cell']) for e in rows(events,'entry')]==list(zip(epochs,route,cells)),'entry')
    check([e['gold'] for e in rows(events,'gold')]==
          [balance]+[balance-500*i for i in range(1,5) for _ in range(2)]+[balance-2000],'balances')
    check([e['id'] for e in rows(events,'protocol') if e['role']=='zone' and e['opcode']==166 and e['direction']=='send']
          ==[240,245,341,393,430,435,518,622,712,717,799,804],'A6')
    check([e['id'] for e in rows(events,'map_leave')]==[260,450,732,819],'exits')
    expected=[(229,4,6),(324,0,5),(332,0,0),(230,4,6),(325,0,5),(333,0,0),(232,4,6),(231,4,6)]
    menus=[r['state']['dialog'] for r in rows(events,'npc_session') if (r.get('result') or {}).get('status')=='received']
    check([(d['resource'],len(d['options'])) for d in menus]==[(n,c) for n,_,c in expected]
          and [(r['resource'],r['enabled'],r['total']) for r in rows(pages,'read')]==expected,'read only')
    fees=rows(events,'fare_state')
    check(len(fees)==16 and len(rows(pages,'authorized'))==len(rows(pages,'receipt'))==4
          and len(rows(pages,'cancel'))==1 and len(rows(pages,'preview'))==5,'four fares')
    check(len({d['operation']['request_id'] for d in ledgers})==5,'request reuse')
    for i,(rid,choice) in enumerate(zip((229,230,232,231),(4,3,2,2))):
        quote,pending,handoff,done=fees[i*4:i*4+4]
        old,d=ledgers[i:i+2]
        q,op=d['before'],d['operation']
        check(quote['fare_operation']==old['operation'] and d['owner']==old['owner']
              and q==quote['fare_alternatives'][choice-2] and done['fare_operation']==op,'receipt chain')
        check((q['resource'],q['choice'],q['price'],q['destination'],q['layer'],q['ring_slot'],q['epoch'])==
              (rid,choice,500,route[i+1],253,8,epochs[i]) and q['ring']==base['world']['inventory']['pocket']['8'],'quote')
        check(op==dict(request_id=op['request_id'],status='confirmed',charged=True,landed=True,
                       ring_unchanged=True,epoch=epochs[i],before_gold=balance-500*i,
                       after_gold=balance-500*(i+1),resource=rid,choice=choice),'settlement')
        for event,status in ((pending,'pending'),(handoff,'transitioning')):
            check(event['fare_operation']==dict(op,status=status,landed=False,ring_unchanged=False),'transition')
        check(st['depart'+str(i)]['epoch']==epochs[i] and st['arrival'+str(i)]['epoch']==epochs[i+1],'order')
    for state in st.values():
        index=epochs.index(state['epoch'])
        ref=deepcopy(base)
        ref['world']['player'].update(cell=cells[index],gold=balance-min(index,4)*500)
        ref['world']['map']=route[index]
        difference(ref,state)
        check(state['world']['synthesis_techniques']==base['world']['synthesis_techniques'],'techniques')
    for tag,idx in (('arrival3',4),('refresh',4),('saved',5),('review4',5)):
        s=st[tag]
        check(s['epoch']==epochs[idx] and len(s['latest'])==4 and
              all(r['cell']==r['target']==cells[idx] and r['position_valid'] for r in s['latest']),'stationary')
    check(st['refresh']['packet_counts']['zone:send:114']==24 and
          not st['saved']['packet_counts'].get('zone:send:114'),'no walk after arrival')


def audit(runtime):
    town()
    journeys()
    requests,pages,events,st=read('9bp-01','A')
    check([r for r in requests if r not in ('api/move','api/npc/open','api/npc/close')]==
          LOGIN[:2]+[FARE]*4+LOGIN[2:]+LOGIN and len(requests)==46,'directions')
    folder=ROOT/'multi-9bp-01'
    prior=folder/'fare-prior.json'
    check(json.loads(prior.read_text())==json.loads((ROOT/'multi-9bk-01/return-receipt.json').read_text()),'prior')
    history=[json.loads((folder/f'fare-{key}.json').read_text()) for key in ('prior',0,1,2,3)]
    fares(st,events,pages,history)
    for obj,key,bad in [(history[2]['operation'],'charged',False),(history[3]['before'],'destination','057'),
                        (st['saved']['world']['player'],'cell',[158,104]),
                        (st['refresh']['world']['inventory']['pocket']['8'],'count',0),
                        (st['review4']['world']['player'],'gold',107902678),(rows(pages,'read')[1],'enabled',1)]:
        old=obj[key]
        obj[key]=bad
        try:
            reject(fares,st,events,pages,history)
        finally:
            obj[key]=old
    print('Two previews cancelled. Two scrolls, four fares. 19 negatives rejected.')
    print('Position discrepancy retained. The last arrival and relog differ.')
    if runtime:
        from review_tree_survey import review
        check(json.loads((HOME/'fare-journal.json').read_text())==history[-1],'current journal')
        review(True,tails=dict(A=2130,B=781,C=338,D=279,E=171))


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit(bool(sys.argv[1:]))
