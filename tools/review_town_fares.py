"""Replay 9x-01 with private, local records. No login or writes."""
from collections import Counter
import hashlib
import json
import re
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_trial_menus import RUNTIME, anchor, check_pages, reconcile, reference


RUN = ROOT/'multi-9x-01'
# D025.0.2 and D025.0.6, independent of gateway configuration.
ROUTES = {
    229: (('057',162,96), '067', (88,95,178,185),
          '4fbf50b2246f77c5f869fd37d60a40f136077b581b87beb73a1644ccab0e6b0e'),
    233: (('067',93,169), '057', (155,158,99,104),
          'ef003c5fdb3bd6dad2252329f911aeeaf5f99e76ae709327f64c264046a3c7a6'),
}


def events():
    kinds = {'protocol','npc_session','fare_state','gold','map_leave','phase'}
    with (RUNTIME/'standalone-events.ndjson').open('rb') as stream:
        # Skip earlier sessions in this append-only private journal.
        stream.seek(2680000000)  # Known lower bound before the first 9x event.
        stream.readline()
        for line in stream:
            if not re.search(rb'"epoch":17(?:8[4-9]|90)[,}]',line[:155]):
                continue
            event=json.loads(line)
            if event['epoch']==1790 and event['type']=='phase':
                check(event.get('phase')=='offline','gateway shutdown')
                return
            if event['type'] in kinds:
                yield event
    raise Mismatch('missing shutdown')


def paid(before, landing, rid):
    old, new = persistent(before), persistent(landing)
    site, dest, (left,right,top,bottom), _ = ROUTES[rid]
    check(before['epoch']+1==landing['epoch'] and
          before['entry_generation']+1==landing['entry_generation'],'handoff generation')
    check(old['map']==site[0] and new['map']==dest,'destination')
    x,y=new['player']['cell']
    check(left<=x<=right and top<=y<=bottom,'landing bounds')
    old['player'].update(cell=[x,y],gold=old['player']['gold']-500)
    old['map']=dest
    check(old==new,'unexpected asset change')
    for k in ('synthesis_techniques','synthesis_techniques_complete'):
        check(before['world'][k]==landing['world'][k],k)


def trace(rows, receipt, previous):
    b, op=receipt['before'],receipt['operation']
    epoch=b['epoch']
    site,_,_,_=ROUTES[b['resource']]
    gold=b['gold']-500
    check(op==dict(epoch=epoch,request_id=op['request_id'],resource=b['resource'],status='confirmed',
                   before_gold=b['gold'],after_gold=gold,landed=True,charged=True,ring_unchanged=True),
          'journal confirmation')
    fees=[e for e in rows if e['type']=='fare_state']
    check(len(fees)==4 and fees[0]['fare_candidate']==b and
          fees[0]['fare_operation']==previous['operation'],'price or earlier receipt')
    for event,status in zip(fees[1:],('pending','transitioning','confirmed'),strict=True):
        done=status=='confirmed'
        check(event['fare_candidate'] is None and event['epoch']==epoch+int(done) and
              event['fare_operation']==dict(op,status=status,landed=done,ring_unchanged=done),
              'payment progression')
    seq=[]
    for e in rows:
        kind=e['type']
        if kind=='protocol':
            if e['opcode'] not in (166,167,176,177):
                continue
            seq.append((e['epoch'],e['direction'],e['opcode']))
        elif kind=='gold':
            seq.append((e['epoch'],kind,e['gold']))
        elif kind=='map_leave':
            check(e['previous_epoch']==epoch,'previous epoch')
            seq.append((e['epoch'],kind,e['from_map']))
        elif kind=='fare_state':
            seq.append((e['epoch'],kind,'offer' if e['fare_candidate'] else e['fare_operation']['status']))
        elif kind=='phase':
            seq.append((e['epoch'],kind,e['phase']))
    check(seq==[(epoch,'send',166),(epoch,'receive',167),(epoch,'fare_state','offer'),
                (epoch,'send',166),(epoch,'gold',gold),(epoch,'fare_state','pending'),
                (epoch,'receive',176),(epoch,'fare_state','transitioning'),
                (epoch+1,'phase','transitioning'),(epoch+1,'map_leave',site[0]),
                (epoch+1,'receive',177),(epoch+1,'gold',gold),(epoch+1,'fare_state','confirmed'),
                (epoch+1,'phase','online')],'charge or handoff sequence')


def leg(rows, before, landing, rid, receipt, previous, seen):
    paid(before,landing,rid)
    b,op=receipt['before'],receipt['operation']
    site,dest,_,digest=ROUTES[rid]
    npc,gen=anchor(before,rid,site)
    w=before['world']
    hero=w['player']
    check(receipt['owner']==previous['owner']==[2,hero['name'],hero['type']],'passenger')
    ring=dict(slot=8,item=170,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    check(w['inventory']['pocket']['8']==ring,'ring')
    sent,received,closed=[e for e in rows if e['type']=='npc_session']
    result=sent['result']
    d=received['state']['dialog']
    check(result==dict(request_id=d['request_id'],npc=npc,resource=rid,choice=1,
                       requested_revision=None,status='pending') and received['result']==dict(result,status='received')
          and closed['result'] is None and not any(closed['state'].values()),'open or close')
    check(b==dict(epoch=before['epoch'],entry_generation=before['entry_generation'],
                  resource=rid,npc_key=f'5:{npc}',revision=d['revision'],choice=5,price=500,
                  destination=dest,layer=253,gold=hero['gold'],ring_slot=8,ring=ring,
                  speaker_generation=gen,menu_id=d['request_id']),'price binding')
    for key in (b['menu_id'],op['request_id']):
        check(key and key not in seen,'reused request')
        seen.add(key)
    prefix=hero['name']+'：'
    check(d['npc']==npc and d['resource']==rid and d['text'].startswith(prefix)
          and d['items'][0]['text']==d['text'] and d['items'][1:]==d['options']
          and all(i['text_encoding_valid'] for i in d['items']),'speaker')
    content=tuple((i['id'],i['text'] if n else i['text'][len(prefix):]) for n,i in enumerate(d['items']))
    check(hashlib.sha256(repr(content).encode()).hexdigest()==digest,'menu digest')
    offer,=[e for e in rows if e.get('fare_candidate')]
    opened,payment=[e for e in rows if e.get('opcode')==166]
    check(sent['id']<opened['id']<received['id']<offer['id']<=before['last_event_id']
          <payment['id']<closed['id'],'preview boundary')
    trace(rows,receipt,previous)

def timeline(rows):
    check(rows[0]['kind']=='start' and rows[0]['epoch']==1783 and rows[-1]['kind']=='released'
          and rows[-1]['epoch']==1789 and all(r['seat']=='A' for r in rows),'lifetime')
    check(not any(r['kind'] in ('pageerror','requestfailed') for r in rows),'page error')
    check([(r['epoch'],r['map']) for r in rows if r.get('ready_edge')]==
          [(1784,'057'),(1785,'067'),(1786,'057'),(1788,'057')],'ready edges')
    check([(r['choice'],r['count'],r['readonly']) for r in rows if r['kind']=='category']
          ==[(1,8,True),(2,6,True),(3,6,True)],'gift buttons')
    order=['api/login','api/characters/select','api/npc/open','preview','cancel','preview',
           'pay','api/npc/fare','receipt']+['api/npc/open','api/npc/select','api/npc/close']*3+[
           'api/npc/open','preview','pay','api/npc/fare','receipt','api/logout',
           'api/login','api/characters/select','api/logout']
    check([r.get('path',r['kind']) for r in rows if r['kind'] in ('request','preview','pay','cancel','receipt')
           and r.get('path')!='api/move']==order,'cancel or order')
    expected=Counter(k for k in order if k.startswith('api/'))
    expected['api/move']=36
    for kind in ('request','response'):
        check(Counter(r['path'] for r in rows if r['kind']==kind)==expected,'unexpected action')
    check(all(r['status']==200 for r in rows if r['kind']=='response'),'request failure')
    audits={}
    for r in rows:
        if r['kind']!='audit':
            continue
        tag=r['tag']
        check(tag not in audits and re.fullmatch('[a-z0-9-]+',tag),'audit tag')
        a=audits[tag]=snapshot('9x-01/A-'+tag)
        check((r['epoch'],r['entry'],r['map'],r['phase'],r['pending'])==
              (a['epoch'],a['entry_generation'],a['world']['map'],a['phase'],False)
              and a['pending'] is None,'audit binding')
        if tag in ('out','last'):
            check(a['epoch']==(1787 if tag=='out' else 1789) and a['phase']=='offline'
                  and r['connections']==0,'logout')
        else:
            check(a['phase']=='online' and a['operations']['fare_operation']=='confirmed','pending fee')
    check(list(audits)=='start before cancelled arrival trial1 trial2 trial3 reverse town out saved last'.split(),
          'checkpoints')
    return audits


def review():
    a=timeline(list(map(json.loads,(RUN/'timeline.ndjson').read_text().splitlines())))
    prior,out,home=[json.loads((RUN/f'receipt-{k}.json').read_text()) for k in ('prior','out','home')]
    reconcile(snapshot('10s-01/A-final'),a['start'],saved=True)
    check(a['start']['world']['map']=='057' and a['start']['epoch']==1784,'origin')
    reconcile(a['start'],a['before'])
    reconcile(a['before'],a['cancelled'],saved=True)
    check(a['before']['last_event_id']==a['cancelled']['last_event_id'],'cancel event')
    rows=list(events())
    check(all(l['id']<r['id'] for l,r in zip(rows,rows[1:])),'event order')
    check(sum(e['type']=='protocol' and e['opcode']==166 for e in rows)==10,'wire request count')
    check(sum(e['type']=='fare_state' for e in rows)==8,'fare evidence')
    seen={prior['operation']['request_id']}
    def segment(first,last):
        return [e for e in rows if a[first]['last_event_id']<e['id']<=a[last]['last_event_id']]
    leg(segment('start','arrival'),a['cancelled'],a['arrival'],229,out,prior,seen)
    trial=segment('arrival','trial3')
    # Last close occurs after the third category snapshot.
    ds=[e for e in rows if e['type']=='npc_session' and e['epoch']==1785]
    check([e for e in trial if e['type']=='npc_session']==ds[:14],'three live categories')
    for k in ('trial1','trial2','trial3','reverse'):
        reconcile(a['arrival'],a[k])
    speakers={anchor(a[k],294,('067',212,142)) for k in ('trial1','trial2','trial3')}
    check(len(speakers)==1,'merchant change')
    check_pages(ds[:15],reference(),294,*speakers.pop(),seen)
    leg([e for e in segment('trial3','town') if e['id']>ds[14]['id']],a['reverse'],a['town'],233,home,out,seen)
    check(a['saved']['epoch']==1788 and a['town']['epoch']==1786,'new login')
    reconcile(a['town'],a['saved'],saved=True)
    check(a['saved']['world']['player']['gold']==107905178,'saved balance')


if __name__=='__main__':
    try:
        review()
    except Mismatch as error:
        sys.exit(f'9x-01 mismatch: {error}')
    except (OSError,ValueError,KeyError,TypeError,IndexError):
        sys.exit('9x-01 missing or malformed private records')
    print('9x-01 OK: cancel, two paid handoffs, three read-only categories, saved login and logout')
