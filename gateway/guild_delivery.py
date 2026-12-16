"""Private, one-shot guild delivery. No API, account lookup, socket or retry.

One account per runtime, only the clerk's current holder online. Each participant
keeps its own private preimage. A dedicated directory shared by the two trusted
gateways carries only opaque commitments and the single guild slot. It is never
a source of identity, inventory or a substitute for a fresh clerk read.
"""
from copy import deepcopy
from hashlib import sha256
import json
import re
import secrets

from durable_json_store import AtomicJSONStore
from gameplay import inventory_delta
from guild_store_item import cell, check_identity, require, source
from ordinary_pickup import strict_equal
from player_trade import assets
from region_travel import _integer


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',',':')).encode()).hexdigest()


def validate_key(key):
    require(type(key) is dict and set(key)=={'owner','slot','guild','name','members','leader','recipient'})
    common = {k:v for k,v in key.items() if k not in ('leader','recipient')}
    check_identity(dict(common,owner=key['leader']))
    require(key['owner'] in (key['leader'],key['recipient'])
            and any(n==key['recipient'] and g==10 for i,g,n in key['members']))
    return key


def participant(scope, rows, recipient):
    _,_,party,owner,guild,name,rank = scope
    leaders = [n for i,g,n,on in rows if g==12]
    require(len(leaders)==1 and party.name==owner and type(rank) is int
            and all(type(on) is bool and on==(n==owner) for i,g,n,on in rows)
            and any(n==owner and g==rank for i,g,n,on in rows))
    return validate_key(dict(owner=owner,slot=party.owner[1],guild=guild,name=name,
                             members=sorted([i,g,n] for i,g,n,on in rows),
                             leader=leaders[0],recipient=recipient))


def fingerprint(key):
    return digest({k:v for k,v in validate_key(key).items() if k not in ('owner','slot')})


def validate_progress(p):
    require(type(p) is dict and set(p)=={'pair','reservation','stage','slot'})
    require(all(type(p[k]) is str and re.fullmatch('[0-9a-f]{64}',p[k]) for k in ('pair','reservation')))
    # Legacy "delivered" could mean that only the sender finished checking.
    # Keep it readable, but never use it as a joint receipt.
    require(p['stage'] in ('ready','giving','stored','taking','received','delivered','reviewed','settled'))
    require(p['slot'] is None if p['stage'] in ('ready','giving') else _integer(p['slot'],0,19))
    return p


def direction(key):
    return 'give' if key['owner']==key['leader'] else 'take'


def validate_private(r):
    require(type(r) is dict and set(r)=={'key','before','reservation','phase','login','epoch',
            'entry','slot','pocket','listing','verified','prepared','final','closed'})
    give = direction(validate_key(r['key']))=='give'
    source(r['before'])
    require(type(r['reservation']) is str and re.fullmatch('[0-9a-f]{64}',r['reservation']))
    require(_integer(r['login']) and _integer(r['epoch'],r['login']) and _integer(r['entry'])
            and all(type(r[k]) is bool for k in ('listing','pocket')))
    require(r['phase'] in ('ready','pending','verified','hold'))
    if give:
        require(r['prepared'] is None and r['phase']!='ready')
    elif r['phase']=='ready':
        require(strict_equal(r['prepared'],r['epoch']) and not r['listing'] and not r['pocket'])
    else:
        require(_integer(r['prepared'],1,r['login']-1))
    needs_slot = r['listing'] if give else r['phase']!='ready'
    require(_integer(r['slot'],0,19) if needs_slot else r['slot'] is None)
    if r['phase']=='verified':
        require(r['listing'] and r['pocket'] and _integer(r['verified'],r['epoch']+1))
    else:
        require(r['verified'] is None)
    if r['final'] is not None:
        require(r['phase']=='verified' and _integer(r['final'],r['verified']+1))
    if r['closed'] is not None:
        require(r['final'] is not None and (_integer(r['closed'],r['final']) if give
                else strict_equal(r['final'],r['closed'])))
    return r


def released(r):
    # An older sender file may have been unlocked at the first empty read.
    return bool(r['closed'] and (direction(r['key'])=='take' or r['closed']>r['final']))


def after(r):
    result = deepcopy(r['before'])
    source(result)['count'] += -1 if direction(r['key'])=='give' else 1
    return result


class Delivery:
    def __init__(self,private,shared):
        require(private.parent!=shared.parent)
        self.store = AtomicJSONStore(private,validate_private)
        self.shared = shared
        self.progress = AtomicJSONStore(shared,validate_progress)
        self.live = None

    @property
    def status(self):
        r = self.store.value
        if self.store.faulted or self.progress.faulted:
            return 'unknown'
        if not r:
            return 'unused'
        if r['phase']=='pending':
            return 'relogin' if r['listing'] and r['pocket'] else 'unknown'
        if r['final'] and not released(r):
            return 'waiting' if direction(r['key'])=='give' and not r['closed'] else 'unknown'
        return 'closed' if r['closed'] else r['phase']

    def _match(self,key,stage):
        require(not self.store.faulted and not self.progress.faulted)
        p,r = self.progress.value,self.store.value
        require(p and p['stage']==stage and fingerprint(key)==p['pair'])
        if r:
            require(strict_equal(r['key'],key) and r['reservation']==p['reservation'])
            if stage in ('taking','received','reviewed','settled'):
                require(r['slot']==p['slot'])
        return p

    def prepare(self,key,login,epoch,entry,world,listing):
        """Reserve an eligible receiver after a private empty read. No item write."""
        require(not self.store.value and not self.progress.value and not self.progress.faulted
                and direction(validate_key(key))=='take' and cell(listing,False) is None)
        r = dict(key=key,before=assets(world),reservation=secrets.token_hex(32),phase='ready',
                 login=login,epoch=epoch,entry=entry,slot=None,pocket=False,listing=False,
                 prepared=epoch,verified=None,final=None,closed=None)
        self.store.write(r)
        self.progress.write(dict(reservation=r['reservation'],pair=fingerprint(key),stage='ready',slot=None))

    def candidate(self,key,login,world):
        """A preview is informational. Check everything again under the send lock."""
        give = direction(validate_key(key))=='give'
        p = self._match(key,'ready' if give else 'stored')
        r = self.store.value
        current = assets(world)
        stack = source(current)
        require(_integer(login))
        if give:
            require(not r)
        else:
            require(r and r['phase']=='ready' and login>r['prepared'] and strict_equal(r['before'],current))
        return stack,p['slot']

    def begin(self,action,key,login,epoch,entry,world,listing):
        _,slot = self.candidate(key,login,world)
        give = action=='give'
        require(action==direction(key) and cell(listing,not give)==slot)
        p = self.progress.value
        r = dict(key=key,before=assets(world),reservation=p['reservation'],phase='pending',
                 login=login,epoch=epoch,entry=entry,slot=slot,pocket=False,listing=False,
                 prepared=None if give else self.store.value['prepared'],verified=None,final=None,closed=None)
        # Complete both CAS operations before a caller can send. A failure
        # between writes leaves a local hold, never a reusable authorization.
        self.store.write(r)
        self.progress.write(dict(p,stage='giving' if give else 'taking'))
        self.live = object()
        return self.live

    def interrupt(self):
        self.live = None

    def check_idle(self):
        require(not self.store.faulted and not self.progress.faulted)
        r = self.store.value
        if r:
            require(r['phase']=='verified')
            self._match(r['key'],'settled')
            require(released(r))

    def release_sender(self,key,login,world):
        """After both final reads, acknowledge the receiver on a fresh roster.

        Only close the local hold. Never open the clerk, move an item, or
        recreate a missing shared receipt from the sender's own inventory.
        """
        r = self.store.value
        require(self.status=='waiting' and _integer(login,r['final']+1))
        expected = self._match(key,'settled')
        # This is the only transition that does not write the shared file.
        # Re-read it here rather than trusting the snapshot at gateway startup.
        require(strict_equal(AtomicJSONStore(self.shared,validate_progress).value,expected))
        require(strict_equal(assets(world),after(r)))
        self.store.write(dict(r,closed=login))

    def _hold(self,r):
        self.interrupt()
        self.store.write(dict(r,phase='hold',verified=None,closed=None))
        raise ValueError('公会仓库交接不符，请保留双方记录，勿重发。') from None

    def observe(self,ticket,key,epoch,entry,body,world):
        require(ticket is not None and ticket is self.live and not self.store.faulted)
        r = self.store.value
        give = direction(r['key'])=='give'
        try:
            self._match(key,'giving' if give else 'taking')
            require(type(body) is bytes and strict_equal((epoch,entry),(r['epoch'],r['entry'])))
            if body[:1]==b'\x85':
                slot,item = inventory_delta(body)
                require(not r['pocket'] and slot==source(r['before'])['slot']
                        and strict_equal(item,after(r)['inventory']['pocket'][str(slot)]))
                r['pocket'] = True
            else:
                require(not r['listing'])
                position = cell(body,give)
                if give:
                    r['slot'] = position
                r['listing'] = True
            require(strict_equal(assets(world),after(r) if r['pocket'] else r['before']))
        except (KeyError,TypeError,ValueError):
            self._hold(r)
        self.store.write(r)
        return 'relogin' if r['listing'] and r['pocket'] else 'partial'

    def verify(self,key,login,world,listing):
        r = self.store.value
        require(r and r['listing'] and r['pocket'] and not r['final'])
        give = direction(r['key'])=='give'
        closing = r['phase']=='verified'
        require((r['phase']=='pending' or closing) and _integer(login,(r['verified'] or r['epoch'])+1))
        previous = ('received' if give else 'reviewed') if closing else ('giving' if give else 'taking')
        p = self._match(key,previous)
        stage = ('reviewed' if give else 'settled') if closing else ('stored' if give else 'received')
        self.interrupt()
        try:
            require(strict_equal(assets(world),after(r)))
            stored = stage=='stored'
            require(cell(listing,stored)==(r['slot'] if stored else None))
        except (KeyError,TypeError,ValueError):
            self._hold(r)
        # Never release the next actor before our own evidence is durable.
        # Publishing and unlocking are separate writes. Failure between them
        # leaves the account held, even when restarted without delivery mode.
        if closing:
            r['final'] = login
        else:
            r.update(phase='verified',verified=login)
        self.store.write(r)
        self.progress.write(dict(p,stage=stage,slot=r['slot']))
        if stage=='settled':
            self.store.write(dict(r,closed=login))
            return 'delivered'
        return stage
