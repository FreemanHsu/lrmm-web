"""Offline projections from the saved assets. No socket, no live lease or save writes.

The receipt order, inventory deltas, clerk replies, epochs and directories below
are synthetic. Only the three input snapshots and the prior roster are historical.
"""
from copy import deepcopy
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

from review_client_saves import ROOT, check, persistent, snapshot
from review_guild_store_reads import LOG_ROOT
from guild_delivery import Delivery, validate_key
from guild_store_item import source, validate
from ordinary_pickup import strict_equal
from player_trade import assets

SAVES = {'A': '7aj-01/A-final', 'B': '8x-01/B-hold', 'C': '8x-01/C-hold'}
EMPTY = b'\xc8\x16\0\0\0'


def image(world, step):
    copy = deepcopy(world)
    row = source(assets(world))
    copy['inventory']['pocket'][str(row['slot'])]['count'] += step
    return copy, struct.pack('<BBBHH8x',0x85,row['slot'],1,4370,row['count']+step)


def project(folder, roster, worlds, seat, slot):
    for name in ('A',seat,'shared'):
        (folder/name).mkdir(mode=0o700)

    def load(who):
        return Delivery(folder/who/'private.json',folder/'shared'/'progress.json')

    a,b = worlds['A'],worlds[seat]
    other = b['player']['name']
    sender = validate_key(dict(roster,leader=roster['owner'],recipient=other))
    receiver = validate_key(dict(sender,owner=other,slot=0))
    full = struct.pack('<BBBBBBHH',0xc8,0x16,0,0,1,slot,4370,1)
    sent,minus = image(a,-1)
    taken,plus = image(b,1)
    load(seat).prepare(receiver,1,1,1,b,EMPTY)
    for who,key,action,before,after,first,last,delta in (
        ('A',sender,'give',a,sent,EMPTY,full,minus),
        (seat,receiver,'take',b,taken,full,EMPTY,plus),
    ):
        cycle = load(who)
        ticket = cycle.begin(action,key,2,2,1,before,first)
        replies = [(delta,after),(last,after)] if slot%2 else [(last,before),(delta,after)]
        for (body,current),status in zip(replies,('partial','relogin')):
            check(cycle.observe(ticket,key,2,1,body,current)==status,'receipts')
        expected = 'stored' if who=='A' else 'received'
        check(load(who).verify(key,3,after,last)==expected,'verification')
    check(load('A').verify(sender,4,sent,EMPTY)=='reviewed','sender review')
    for who in ('A',seat):
        try:
            load(who).check_idle()
        except ValueError:
            continue
        check(False,'premature release')
    check(load(seat).verify(receiver,4,taken,EMPTY)=='delivered','recipient review')
    load('A').release_sender(sender,5,sent)
    for who in ('A',seat):
        cycle = load(who)
        cycle.check_idle()
        check(cycle.status=='closed' and cycle.store.value['slot']==slot,'slot')
        check(strict_equal(cycle.store.value['before'],assets(worlds[who])),'private preimage')
    return max(path.stat().st_size for path in folder.glob('*/private.json'))


def review():
    prior = LOG_ROOT/'guild-store-item.json'
    files = [prior]+[ROOT/f'multi-{tag}.json' for tag in SAVES.values()]
    original = [path.read_bytes() for path in files]
    record = validate(json.loads(original[0]))
    check([leg['verified'] for leg in record['legs']]==[1934,1940],'prior round trip')
    roster = record['key']
    worlds = {seat:persistent(snapshot(tag)) for seat,tag in SAVES.items()}
    check(worlds['A']['player']['gold']==107905177,'post-trade balance')
    for seat,world in worlds.items():
        player = world['player']
        guild = player['guild']
        check((guild['id'],guild['name'])==(roster['guild'],roster['name']),'guild')
        check(guild['rank']==(12 if seat=='A' else 10),'rank')
        check(any((grade,name)==(guild['rank'],player['name'])
                  for _,grade,name in roster['members']),'member')
        row = source(assets(world))
        check((row['slot'],row['count'])=={'A':(21,10),'B':(6,12),'C':(12,5)}[seat],'saved stack')
    check(len({w['player']['name'] for w in worlds.values()})==3,'distinct roles')
    check(roster['slot']==2 and roster['owner']==worlds['A']['player']['name'],'leader')
    check([w['map'] for w in worlds.values()]==['057','006','006'],'archived locations')
    sizes = []
    for seat in ('B','C'):
        for slot in range(20):
            with TemporaryDirectory() as tmp:
                sizes.append(project(Path(tmp).resolve(),roster,worlds,seat,slot))
    check([path.read_bytes() for path in files]==original,'inputs changed')
    return len(sizes),max(sizes)


if __name__=='__main__':
    count,largest = review()
    print('Archived members in clerk map: 0/2. Synthetic only:',count,
          'cases, both sides held before final member review. Largest private record:',
          largest,'bytes. Four inputs unchanged.')
