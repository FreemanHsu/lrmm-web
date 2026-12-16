"""Bounded replay for 10az. All identity and asset evidence stays on this machine."""
from copy import deepcopy
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_guild_store_round_trip import FILES, assets, digest, ledger, matching, one, strict_equal
from review_town_returns import RUNTIME, LOGIN, difference
from guild_delivery import fingerprint, released, validate_private, validate_progress

# Stage, actor, login, pocket before/after, private account-log offset.
VISITS = (
    ('walka','A',2131,10,10,3348334342),
    ('verifya','A',2134,10,10,3355204157),
    ('walkc','C',339,5,5,622863479),
    ('reserve','C',342,5,5,629143771),
    ('give','A',2137,10,9,3360742456),
    ('stored','A',2140,9,9,3366281058),
    ('take','C',345,5,6,634365143),
    ('received','C',348,6,6,639586822),
    ('reviewed','A',2143,9,9,3371819331),
    ('delivered','C',351,6,6,644808162),
    ('finish','A',2146,9,9,3377357630),
)
BASE = {'A':'9bp-01/A-saved','C':'9bo-01/C-saved'}
WRITES = ('give','take')
PREVIEWS = ('reserve',*WRITES)
READS = ('stored','received','reviewed','delivered')
POSITION = [117,99]
PATH = 'api/guild/store'
TAILS = dict(A=2148,B=781,C=353,D=279,E=171)


def load(path):
    return json.loads(path.read_bytes())


def events(actor,epoch,offset):
    changes = []
    with (RUNTIME[actor]/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(offset)
        for line in stream:
            row = json.loads(line)
            check(epoch<=row['epoch']<=epoch+2,'epoch range')
            check(row['type'] not in ('combat','attack_requested','pickup_requested'),'action')
            if row['type']=='inventory_delta':
                changes.append(row)
            if row['epoch']==epoch+2 and row.get('phase')=='offline':
                return changes
    raise Mismatch('missing exit')


def verify_page(pages,stage,actor,epoch,start,end):
    walk = stage.startswith('walk')
    preview = stage in PREVIEWS
    queries = 3 if preview else int(stage in READS)
    calls = ['api/move']*4 if walk else ([] if stage=='verifya' else ['api/guild/members'])
    expected = LOGIN[:2]+calls+[PATH]*queries+LOGIN[2:]
    check(all(r['seat']==actor and r['kind'] not in ('denied','failure','pageerror','requestfailed',
              'consoleerror') and 'guild_store_contents' not in r for r in pages),'page')
    check([r['path'] for r in matching(pages,'request')]==expected,'requests')
    check([(r['path'],r['status']) for r in matching(pages,'response')]==[(p,200) for p in expected],'HTTP')
    marks = [r for r in pages if r['kind'] in ('review','received','readback')]
    kinds = ['review','review','received'] if preview else ['readback']*queries
    check([m['kind'] for m in marks]==kinds,'review order')
    if not queries:
        return
    last = one(pages,'response',path='api/guild/members')['mono']
    for req,res,mark in zip(matching(pages,'request',path=PATH),matching(pages,'response',path=PATH),
                            marks,strict=True):
        check(last<req['mono']<res['mono']<=mark['mono'] and mark['epoch']==epoch,'response order')
        if preview:
            check((mark['initial'],mark['expected'])==(start,end),'terms')
        else:
            check(mark['verified']==stage and mark['counts']==[0,int(stage=='stored')],'readback')
        last = mark['mono']
    check(last<one(pages,'audit',tag='result')['mono']<one(pages,'request',path='api/logout')['mono'],
          'result audit')
    return req['mono'],res['mono']


def positions(stage,actor,epoch,states,counts):
    base = snapshot(BASE[actor])
    walk = stage.startswith('walk')
    slot = '21' if actor=='A' else '12'
    for i,(state,count) in enumerate(zip(states,counts,strict=True)):
        ref = deepcopy(base)
        world = ref['world']
        if not walk:
            world['player']['cell'] = POSITION
        world['inventory']['pocket'][slot]['count'] = count
        difference(ref,state)
        compare(actor,state,state)
        check(state['epoch']==epoch and state['entry_generation']==4,'login identity')
        check(state['world']['synthesis_techniques']==world['synthesis_techniques'],'techniques')
        check(strict_equal(assets(world),assets(state['world'])),'asset type')
        motion = state['latest'][0]
        target = world['player']['cell'] if walk and not i else POSITION
        check(motion['position_valid'] and motion['target']==target,'authoritative destination')
        packets = state['packet_counts']
        sent = 4 if stage in WRITES else 3 if stage in READS or stage=='reserve' else int(stage=='finish')
        received = sent-int(sent>=3)
        for key,n in [('send:114',4*walk),('send:200',sent),('receive:200',received),
                      ('receive:133',int(stage in WRITES))]:
            check(packets.get('zone:'+key,0)==i*n,'packet count')
    ref = deepcopy(states[0])
    ref['world']['inventory']['pocket'][slot]['count'] = counts[1]
    difference(ref,states[1])


def receipt(stage,changes,times,states):
    check(len(changes)==int(stage in WRITES),'delta count')
    if not changes:
        return
    event, = changes
    slot,number = (21,131) if stage=='give' else (12,115)
    check(event['epoch']==states[0]['epoch'] and event['slot']==slot and event['id']==number
          and times[0]<event['bridge_ms']/1000<times[1],'personal reply')
    for field,state in zip(('before','item'),states,strict=True):
        check(strict_equal(event[field],state['world']['inventory']['pocket'][str(slot)]),'stack')


def records(progress,private,journals):
    validate_progress(progress)
    check(progress['stage']=='settled' and progress['slot']==0,'not settled')
    prior = load(RUNTIME['A']/'guild-store-item.json')['key']
    recipient = snapshot(BASE['C'])['world']['player']['name']
    for actor in 'AC':
        record = validate_private(private[actor])
        sender = actor=='A'
        world = snapshot(BASE[actor])['world']
        key = dict(prior,leader=prior['owner'],recipient=recipient,
                   owner=world['player']['name'],slot=2 if sender else 0)
        check(strict_equal(record['key'],key) and fingerprint(key)==progress['pair'],'membership')
        check(record['reservation']==progress['reservation'] and record['slot']==progress['slot'],'binding')
        check(released(record) and strict_equal(record['before'],assets(world)),'release or preimage')
        fields = ('prepared','epoch','login','entry','verified','final','closed')
        expected = (None,2137,2137,4,2140,2143,2146) if sender else (342,345,345,4,348,351,351)
        check(tuple(record[k] for k in fields)==expected,'login sequence')
        visits = [dict(epoch=epoch,entry=4,slot=key['slot'],owner=key['owner'],guild=key['guild'],
                       name=key['name'],status='released_request',
                       counts=None if stage in PREVIEWS else [0,int(stage=='stored')])
                  for stage,who,epoch,*_ in VISITS if who==actor and stage in (*PREVIEWS,*READS)]
        rows = ledger(journals[actor])
        check(strict_equal([r for r in rows if expected[1]-3<=r['epoch']<=expected[-1]],visits),
              'clerk leases')


def controls(progress,private,journals):
    cases = [(progress,'stage','delivered'),(progress,'slot',1),(progress,'pair','0'*64),
             (private['A'],'closed',2143),(private['A'],'listing',False),(private['C'],'pocket',False),
             (private['C'],'prepared',341),(private['C'],'reservation','0'*64),
             (private['A']['before']['inventory']['pocket']['21'],'count',9),
             (private['C']['before']['inventory']['pocket']['12'],'count',6),
             (journals['A'][10],'counts',[0,0]),(journals['C'][3],'counts',[0,1])]
    for obj,key,value in cases:
        old = obj[key]
        obj[key] = value
        try:
            records(progress,private,journals)
        except (Mismatch,ValueError):
            continue
        else:
            raise Mismatch('missed negative')
        finally:
            obj[key] = old
    return len(cases)


def audit():
    hashes = {p:digest('2fb1ef3c',p) for p in (*FILES,'gateway/guild_delivery.py')}
    previous = 0
    pids = set()
    for stage,actor,epoch,start,end,offset in VISITS:
        tag = ('10az-01-' if stage=='walka' else '10az-02-')+stage
        pages = list(map(json.loads,(ROOT/('multi-'+tag)/'timeline.ndjson').read_bytes().splitlines()))
        begin = one(pages,'start')
        check(begin['mono']>previous and begin['epoch']==epoch-1 and begin['pid'] not in pids,'isolation')
        pids.add(begin['pid'])
        for path,value in hashes.items():
            area,name = path.split('/')
            check(begin[area][name]==value,'source')
        check(one(pages,'offset')['offset']==offset,'event offset')
        times = verify_page(pages,stage,actor,epoch,start,end)
        labels = ('before','halt' if stage=='walka' else 'result')
        states = [snapshot(f'{tag}/{actor}-{label}') for label in labels]
        positions(stage,actor,epoch,states,(start,end))
        receipt(stage,events(actor,epoch,offset),times,states)
        for label in labels:
            row = one(pages,'audit',tag=label)
            check(row['connections']==1 and row['epoch']==epoch and not row['pending'],'connection')
        off = one(pages,'audit',tag='offline')
        release = one(pages,'released')
        check(off['phase']=='offline' and not off['pending'] and off['connections']==0 and
              off['epoch']==release['epoch']==epoch+1 and off['mono']<release['mono'],'exit')
        previous = release['mono']
    args = (load(ROOT/'10az-02-delivery/guild-delivery-progress.json'),
            {s:load(RUNTIME[s]/'guild-delivery.json') for s in 'AC'},
            {s:load(RUNTIME[s]/'guild-store-journal.json') for s in 'AC'})
    records(*args)
    print('11 independent logins. One handoff, 15 bottles conserved. Both holds released.')
    print(controls(*args),'negative controls rejected.')


def runtime(tails=TAILS):
    from review_trade_history import audit as trade_history, check_runtime, read_record
    check_runtime(RUNTIME['A'],tails,member_delivery=True)
    check(load(RUNTIME['A']/'fare-journal.json')==load(ROOT/'multi-9bp-01/fare-3.json'),'fare')
    for actor,record in zip('AD',trade_history()[3],strict=True):
        check(read_record(RUNTIME[actor]/'player-trade-journal.json')==record,'trade')
    check(not (RUNTIME['E']/'player-trade-journal.json').exists(),'observer')
    check(not any((RUNTIME[s]/'guild-delivery.json').exists() for s in 'BDE'),'other member')


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit()
    if sys.argv[1:]:
        runtime()
