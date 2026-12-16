"""One private guild-store round trip. No transport, retries or public snapshots.

The adapter must hold the asset lock, authenticate the clerk, actor, isolated
roster and live store lease, and supply fresh frames on that same connection.
A new process may reconcile an attempt but cannot resume receipt collection.
"""
from copy import deepcopy
import re

from durable_json_store import AtomicJSONStore
from gameplay import inventory_delta
from guild_store_listing import contents
from ordinary_pickup import strict_equal
from player_trade import assets, plain, public_item
from region_travel import _integer


def require(ok):
    if not ok:
        raise ValueError('公会仓库与背包尚未对清，请保留记录，勿重复操作。')


def identity(scope, rows):
    """Pin all three membership numbers and ranks. Online flags may change."""
    _,_,party,owner,guild,name,rank = scope
    require(_integer(rank,12,12) and party.name==owner and
            any(n==owner and on is True for _,_,n,on in rows))
    key = dict(slot=party.owner[1],owner=owner,guild=guild,name=name,
               members=sorted([i,g,n] for i,g,n,_ in rows))
    check_identity(key)
    return key


def check_identity(key):
    require(type(key) is dict and set(key)=={'slot','owner','guild','name','members'}
            and _integer(key['slot'],0,2) and _integer(key['guild'],1,65535)
            and type(key['name']) is str and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',key['name']))
    rows = key['members']
    require(type(rows) is list and len(rows)==3)
    for row in rows:
        require(type(row) is list and len(row)==3 and _integer(row[0],1,65535)
                and _integer(row[1],10,12) and type(row[2]) is str
                and re.fullmatch('[A-Za-z0-9]{1,12}',row[2]))
    require(rows==sorted(rows) and len({i for i,g,n in rows})==len({n.lower() for i,g,n in rows})==3
            and [n for i,g,n in rows if g==12]==[key['owner']])


def source(before):
    require(type(before) is dict and set(before)=={'inventory','gold'})
    assets(dict(inventory=before['inventory'],player={'gold':before['gold']}))
    pocket = before['inventory']['pocket']
    stacks = [v for v in pocket.values() if v['item']==4370]
    require(len(pocket)<80 and len(stacks)==1 and plain(public_item(stacks[0]))
            and 2<=stacks[0]['count']<999)
    return stacks[0]


def expected(record, stored):
    result = deepcopy(record['before'])
    if stored:
        source(result)['count'] -= 1
    return result


def cell(body, stored):
    rows = contents(body)
    require(not rows['pets'] and len(rows['items'])==int(stored))
    if stored:
        item, = rows['items']
        require(item['item']==4370 and item['count']==1)
        return item['slot']
    return None


def validate(r):
    require(type(r) is dict and set(r)=={'key','before','cell','legs'})
    check_identity(r['key'])
    source(r['before'])
    require(type(r['legs']) is list and 1<=len(r['legs'])<=2)
    for i,leg in enumerate(r['legs']):
        require(type(leg) is dict and set(leg)=={'login','epoch','entry','pocket','listing','hold','verified'}
                and _integer(leg['login']) and _integer(leg['epoch'],leg['login'])
                and _integer(leg['entry']) and all(type(leg[k]) is bool for k in ('pocket','listing','hold')))
        if i:
            previous = r['legs'][0]['verified']
            require(previous is not None and leg['login']>=previous)
        if leg['verified'] is not None:
            require(leg['pocket'] and leg['listing'] and not leg['hold']
                    and _integer(leg['verified'],leg['epoch']+1))
    require(_integer(r['cell'],0,19) if r['legs'][0]['listing'] else r['cell'] is None)
    return r


class StoreRoundTrip:
    def __init__(self,path):
        self.store = AtomicJSONStore(path,validate)
        self.live = None

    @property
    def status(self):
        if self.store.faulted:
            return 'unknown'
        r = self.store.value
        if not r:
            return 'unused'
        leg = r['legs'][-1]
        if leg['verified'] is not None:
            return 'stored' if len(r['legs'])==1 else 'returned'
        if leg['hold']:
            return 'unknown'
        if leg['pocket'] and leg['listing']:
            return 'relogin'
        if self.live is None:
            return 'unknown'
        return 'partial' if leg['pocket'] or leg['listing'] else 'waiting'

    def begin(self,action,key,login,epoch,entry,world,listing):
        """Call once in the final send guard, after confirming the fresh listing."""
        require((self.status,action) in (('unused','deposit'),('stored','withdraw')))
        current = assets(world)
        if action=='deposit':
            require(cell(listing,False) is None)
            r = dict(key=key,before=current,cell=None,legs=[])
        else:
            r = self.store.value
            require(strict_equal(key,r['key']) and strict_equal(current,expected(r,True))
                    and cell(listing,True)==r['cell'])
        r['legs'].append(dict(login=login,epoch=epoch,entry=entry,pocket=False,listing=False,
                              verified=None,hold=False))
        self.store.write(r)
        self.live = object()
        return self.live

    def interrupt(self):
        self.live = None

    def check_idle(self):
        if self.status not in ('unused','returned'):
            raise ValueError('公会仓库存取待核，已暂停其他操作。请重新登录并在兵斌附近核对仓库。')

    def observe(self,ticket,key,epoch,entry,body,world):
        """Feed each current owner 85 or C8/16 frame after application."""
        require(ticket is not None and ticket is self.live and not self.store.faulted)
        r = self.store.value
        leg = r['legs'][-1]
        deposit = len(r['legs'])==1
        try:
            require(strict_equal(key,r['key']) and strict_equal((epoch,entry),(leg['epoch'],leg['entry']))
                    and type(body) is bytes)
            if body[:1]==b'\x85':
                slot,item = inventory_delta(body)
                require(not leg['pocket'] and slot==source(r['before'])['slot']
                        and strict_equal(item,expected(r,deposit)['inventory']['pocket'][str(slot)]))
                leg['pocket'] = True
            else:
                require(not leg['listing'])
                position = cell(body,deposit)
                if deposit:
                    r['cell'] = position
                leg['listing'] = True
            stored = deposit if leg['pocket'] else not deposit
            require(strict_equal(assets(world),expected(r,stored)))
        except (ValueError,KeyError,TypeError):
            self.interrupt()
            leg['hold'] = True
            self.store.write(r)
            raise ValueError('公会仓库回执不一致，请保留记录。') from None
        self.store.write(r)
        return self.status

    def verify(self,key,login,world,listing):
        """Require both observed receipts and a separate login and clerk read."""
        require(self.status=='relogin')
        r = self.store.value
        leg = r['legs'][-1]
        require(_integer(login,leg['epoch']+1) and strict_equal(key,r['key']))
        deposit = len(r['legs'])==1
        self.interrupt()
        try:
            require(strict_equal(assets(world),expected(r,deposit))
                    and cell(listing,deposit)==(r['cell'] if deposit else None))
        except (ValueError,KeyError,TypeError):
            leg['hold'] = True
            self.store.write(r)
            raise ValueError('公会仓库重登核对不一致，请保留记录。') from None
        leg['verified'] = login
        self.store.write(r)
        return self.status
