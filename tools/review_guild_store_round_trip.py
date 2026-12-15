"""Audit the five independent 10al clerk visits offline. Only print aggregates."""
from copy import deepcopy
import json

from review_client_saves import ROOT, check, compare, snapshot
from review_guild_store_reads import LOG_ROOT, ledger, matching, one, digest
from guild_store_item import validate
from ordinary_pickup import strict_equal
from player_trade import assets

BUILD = 'ee88d345'
STAGES = ('visit','deposit','stored','withdraw','returned')
FILES = ('gateway/standalone.py','gateway/guild_members.py','gateway/guild_store.py',
         'gateway/guild_store_listing.py','gateway/guild_store_visit.py',
         'gateway/guild_store_item.py','web/social-ui.js')
COUNTS = (10,10,9,9,10,10)
CELLS = ([139,186],[125,99])


def store_calls(rows,stage,epoch):
    write = stage in ('deposit','withdraw')
    expected = ['api/login','api/characters/select']+['api/move']*(11 if stage=='visit' else 0)
    expected += ['api/guild/members']+['api/guild/store']*(3 if write else 1)+['api/logout']
    check(all(e['seat']=='A' and e['kind'] not in ('denied','pageerror','requestfailed')
              and 'guild_store_contents' not in e for e in rows),'visibility or transport')
    for kind in ('request','response'):
        events = matching(rows,kind)
        check([e['path'] for e in events]==expected,'request count or order')
        if kind=='response':
            check(all(e['status']==200 for e in events),'response')
    req = matching(rows,'request',path='api/guild/store')
    ack = matching(rows,'response',path='api/guild/store')
    marks = matching(rows,'review')+matching(rows,'received' if write else 'readback')
    check(len(marks)==len(req) and len(matching(rows,'review'))==(2 if write else 0),'reviews')
    check(not matching(rows,'readback' if write else 'received'),'unexpected outcome')
    last = one(rows,'response',path='api/guild/members')['mono']
    i = STAGES.index(stage)
    for a,b,m in zip(req,ack,marks):
        check(last<a['mono']<b['mono']<=m['mono'] and m['epoch']==epoch,'reply order')
        if write:
            check((m['initial'],m['expected'])==COUNTS[i:i+2],'preview quantity')
        else:
            check(m['counts']==[0,int(stage=='stored')] and
                  m['verified']==(stage if i else None),'private query result')
        last = m['mono']
    check(last<one(rows,'audit',tag='result')['mono']<one(rows,'request',path='api/logout')['mono'],
          'snapshot outside transaction')
    return req[-1]['mono'],ack[-1]['mono']


def journal(record,reads,world):
    validate(record)
    key = record['key']
    guild = world['player']['guild']
    check(key['owner']==world['player']['name'] and key['slot']==2 and
          (key['guild'],key['name'])==(guild['id'],guild['name']),'holder')
    check(strict_equal(record['before'],assets(world)) and record['cell']==0,'before or guild slot')
    check(len(record['legs'])==2,'two directions')
    for leg,epoch in zip(record['legs'],(1931,1937)):
        check(leg==dict(epoch=epoch,entry=4,login=epoch,verified=epoch+3,
                        hold=False,pocket=True,listing=True),'receipts or independent login')
    rows = [r for r in ledger(reads) if 1928<=r['epoch']<=1940]
    check(len(rows)==5,'five distinct leases')
    for i,(row,counts) in enumerate(zip(rows,([0,0],None,[0,1],None,[0,0]))):
        check(row==dict(epoch=1928+3*i,entry=4,slot=2,owner=key['owner'],guild=key['guild'],
                        name=key['name'],status='released_request',counts=counts),'listing or release')


def delta(event,epoch,start,end,before,after):
    check(event['epoch']==epoch and event['type']=='inventory_delta' and event['id']==119
          and event['slot']==21 and start<event['bridge_ms']/1000<end,'personal reply')
    for field,world in [('before',before),('item',after)]:
        check(strict_equal(event[field],world['inventory']['pocket']['21']),'pocket image')


def review():
    base = snapshot('8an-01/A-final')
    journal(json.loads((LOG_ROOT/'guild-store-item.json').read_bytes()),
            json.loads((LOG_ROOT/'guild-store-journal.json').read_bytes()),base['world'])
    hashes = {p:digest(BUILD,p) for p in FILES}
    pids = set()
    last = 0
    for i,stage in enumerate(STAGES):
        tag = '10al-01-'+stage
        rows = list(map(json.loads,(ROOT/('multi-'+tag)/'timeline.ndjson').read_bytes().splitlines()))
        epoch = 1928+3*i
        begin = one(rows,'start')
        check(begin['mono']>last and begin['epoch']==epoch-1 and begin['pid'] not in pids,'new gateway')
        pids.add(begin['pid'])
        for path,value in hashes.items():
            folder,name = path.split('/')
            check(begin[folder][name]==value,'wrong build')
        start,end = store_calls(rows,stage,epoch)
        write = stage in ('deposit','withdraw')
        worlds = []
        for j,label in enumerate(('before','result')):
            state = snapshot(tag+'/A-'+label)
            ref = deepcopy(base)
            ref['world']['player']['cell'] = CELLS[int(i>0)]
            ref['world']['inventory']['pocket']['21']['count'] = COUNTS[i+j]
            compare('A',ref,state)
            check(strict_equal(assets(ref['world']),assets(state['world'])),'asset types')
            worlds.append(state['world'])
            check(state['epoch']==epoch and state['entry_generation']==4 and
                  one(rows,'audit',tag=label)['connections']==1,'login')
            counts = state['packet_counts']
            check(counts.get('zone:send:200',0)==j*(3+int(write))
                  and counts.get('zone:receive:200',0)==j*(2+int(write))
                  and counts.get('zone:receive:133',0)==j*int(write),'unexpected traffic')
        check(state['latest'][0]['target']==CELLS[1],'clerk position')
        if not i:
            check(one(rows,'arrival')['segments']==11,'route')
        if write:
            # Private append-only account log, direct offsets for these two
            # events only. The id, generation, time and both images must match.
            with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
                stream.seek(2949368299 if i==1 else 2957289635)
                delta(json.loads(stream.readline()),epoch,start,end,*worlds)
        out = one(rows,'audit',tag='offline')
        release = one(rows,'released')
        check(out['phase']=='offline' and not out['pending'] and out['connections']==0 and
              out['epoch']==release['epoch']==epoch+1 and out['mono']<release['mono'],'release')
        last = release['mono']
    return len(pids)


if __name__=='__main__':
    print(review(),'independent sessions, one deposit and return, all assets reconciled')
