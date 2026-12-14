"""Owner-only founding request for the original 1707 gateway.

No player-supplied names or target IDs go on the wire. The configured
cohort is checked against independent, visible actors on each connection.
"""
import asyncio
from dataclasses import dataclass
import re
import secrets
from time import monotonic
from types import SimpleNamespace

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from guild_receipt import _candidate
from region_travel import _contact, _integer

FEE = 1_000_000
CLERK = SimpleNamespace(resource=70, npc_cell=(121, 95))
REJECTED = b'\xc8\x00\x05'


def require(test):
    if not test:
        raise ValueError('请核对四位发起人、兵斌的位置和本次提案。')


@dataclass(frozen=True)
class Charter:
    name: str
    founders: tuple
    consent: bool = False

    def __post_init__(self):
        require(type(self.consent) is bool)
        require(type(self.name) is str and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}', self.name))
        require(type(self.founders) is tuple and len(self.founders) == 4
                and all(type(n) is str and re.fullmatch('[A-Za-z0-9]{1,12}', n) for n in self.founders)
                and len({n.lower() for n in self.founders}) == 4)

    def invitation(self):
        return b'\xc8\x01' + (self.founders[0]+'\0'+self.name+'\0').encode('ascii')

    def request(self, action):
        if action == 'agree' and self.consent:
            return b'\xc8\x01\x01'
        if action == 'decline':
            return b'\xc8\x01\x02'
        require(action == 'propose')
        # Guild_Make reads three promoters, name, introduction and certificate.
        fields = (*self.founders[1:], self.name, 'Private', '')
        return b'\xc8\x00' + b''.join(v.encode('ascii') + b'\0' for v in fields)


def ledger(rows):
    require(type(rows) is list and 1 <= len(rows) <= 8)
    seen = set()
    for index, r in enumerate(rows):
        require(type(r) is dict and set(r)-{'evidence'} == {'owner','slot','epoch','entry','name','founders',
                                                'gold','level','status','intent','token'})
        require(type(r['founders']) is list)
        draft = Charter(r['name'], tuple(r['founders']))
        leader = r['owner'] == draft.founders[0]
        if 'evidence' in r:
            proof = r['evidence']
            require(type(proof) is dict and set(proof)=={'guild','paid'}
                    and _integer(proof['guild'],0,65535) and type(proof['paid']) is bool
                    and (leader or not proof['paid']) and r['intent'] in ('propose','agree')
                    and (proof['guild'] or proof['paid'])
                    and r['status'] in ('pending','unconfirmed','result','verified'))
        if r['status'] in ('result','verified'):
            require('evidence' in r and r['evidence']['guild'] and r['evidence']['paid']==leader)
        require(r['owner'] in draft.founders and _integer(r['slot'],0,2)
                and _integer(r['epoch']) and _integer(r['entry'])
                and _integer(r['gold'], FEE if leader else 0, 0xffffffff)
                and _integer(r['level'], 30 if leader else 20, 1000)
                and type(r['token']) is str and re.fullmatch('[0-9a-f]{32}',r['token'])
                and r['intent'] in (('propose',) if leader else ('invited','decline','agree'))
                and (r['status']=='rechecked' or index==len(rows)-1
                     and r['status'] in ('pending','declined','unconfirmed','result','verified'))
                and draft.name.lower() not in seen)
        seen.add(draft.name.lower())
    return rows


class GuildCharter:
    def __init__(self, path):
        self.store = AtomicJSONStore(path, ledger)
        self.rows = self.store.value or []
        self.config = self.offer = self.binding = None
        self.revision = 1

    @property
    def last(self):
        return self.rows[-1] if self.rows else None

    def check_idle(self):
        if self.store.faulted or self.last and self.last['status'] not in ('rechecked','verified'):
            raise ValueError('建会结果待核，请先核对会籍和余额，勿重复办理。')

    def clear(self):
        self.offer = self.binding = None
        self.revision += 1

    def _write(self, row, *, append=False):
        rows = (self.rows if append else self.rows[:-1]) + [row]
        self.store.write(rows)
        self.rows = rows
        self.revision += 1
        self.offer = None

    def _capture(self, host):
        config = self.config
        w, p = host.world, host.party_context
        require(config and host._party_allowed(p) and not p.members and not p.invitation
                and not p.pending() and not p.uncertain and w['map']=='057'
                and p.name in config.founders and p.owner[1]==host.client.character['slot']
                and host.dialog_session.pending is None and not host.dialog_session.uncertain
                and host.dialog_session.dialog is None)
        host.check_shop_idle()
        player = w['player']
        require(player['guild']=={'id':0,'name':'','rank':0}
                and _integer(player['guild']['id'],0,0) and _integer(player['guild']['rank'],0,0))
        clerks = [v for v in w['entities'].values() if v['kind']==5 and v.get('resource')==70]
        require(len(clerks)==1)
        clerk = clerks[0]
        near = _contact(host, CLERK, clerk['key'], clerk['entry_generation'])
        actors = {p.name:(p.owner, p.actor, p.generation, player['level'])}
        for key in p.peers:
            peer = host._party_peer(p,key)
            if peer and peer[0]['name'] in config.founders:
                e, identity = peer
                require(e['name'] not in actors)
                actors[e['name']] = (identity,e['id'],e['entry_generation'],e['level'])
        require(set(actors)==set(config.founders)
                and len({a[0][0] for a in actors.values()})==4
                and len({a[1] for a in actors.values()})==4
                and all(_integer(actors[n][3],20 if i else 30,1000)
                        for i,n in enumerate(config.founders))
                and _integer(player['gold'], FEE if p.name==config.founders[0] else 0,0xffffffff))
        return config, near, actors, player['gold']

    def _base(self, host, intent, token):
        player = host.world['player']
        return dict(owner=player['name'], slot=host.client.character['slot'], epoch=host.epoch,
                    entry=host.entry_generation, name=self.config.name, founders=list(self.config.founders),
                    gold=player['gold'], level=player['level'], intent=intent, token=token, status='pending')

    def _fresh(self):
        self.check_idle()
        require(not self.last or self.last['status']=='rechecked')
        require(all(r['name'].lower()!=self.config.name.lower() for r in self.rows))

    def view(self, host):
        if not self.config or not host.ready or not host.world:
            return None
        player = host.world['player']
        owner = player['name']
        if owner not in self.config.founders:
            return None
        status = 'available' if owner==self.config.founders[0] else 'waiting'
        if self.last and (self.last['status']!='rechecked' or self.last['name']==self.config.name):
            r = self.last
            if (r['owner']!=owner or r['name']!=self.config.name
                    or tuple(r['founders'])!=self.config.founders):
                return None
            status = r['status']
            if status=='pending':
                if not self.binding:
                    status = 'unconfirmed'
                elif r['intent']=='invited':
                    status = 'invited'
        if self.store.faulted:
            status = 'unconfirmed'
        return dict(epoch=host.epoch,entry_generation=host.entry_generation,owner=owner,
                    name=self.config.name,founders=list(self.config.founders),revision=self.revision,
                    status=status,fee=FEE,gold=player['gold'],consent=self.config.consent)

    def publish(self, host):
        if host.ready:
            host.emit('guild_charter',entry_generation=host.entry_generation,charter=self.view(host))

    def _bound(self, host):
        r = self.last
        return (self.binding and self.binding[0]==self.config and r and
                r['owner']==host.world['player']['name'] and r['slot']==host.client.character['slot']
                and r['epoch']==host.epoch and r['entry']==host.entry_generation
                and self.binding[1][:3]==(id(host.client),id(host.client.zone),id(host.world)))

    def _record(self, host, *, guild=None, balance=None):
        r = self.last
        leader = r['owner']==self.config.founders[0]
        proof = dict(r.get('evidence',dict(guild=0,paid=False)))
        valid = (self._bound(host) and self.config.consent and r['intent'] in ('propose','agree'))
        if balance is not None:
            valid = valid and leader and balance==r['gold']-FEE
            proof['paid'] = True
        else:
            valid = valid and guild and proof['guild'] in (0,guild)
            proof['guild'] = guild
        status = 'unconfirmed'
        if valid and host.world['player']['gold']==r['gold']-(FEE if proof['paid'] else 0):
            status = 'result' if proof['guild'] and proof['paid']==leader else 'pending'
            r = dict(r,evidence=proof)
        self._write(dict(r,status=status))
        if status=='unconfirmed':
            self.binding = None

    def balance(self, host, amount):
        if self.binding and self.last['status'] in ('pending','result'):
            try:
                self._record(host,balance=amount)
            except (OSError,ValueError):
                self.binding = None
            self.publish(host)

    def observe(self, host, body):
        if not self.config or not host.ready or not host.world:
            return
        owner = host.world['player']['name']
        if owner not in self.config.founders:
            return
        try:
            if body == self.config.invitation() and owner!=self.config.founders[0]:
                if self.binding:
                    return
                self._fresh()
                context = self._capture(host)
                self._write(self._base(host,'invited',secrets.token_hex(16)),append=True)
                self.binding = context
            elif body[:2]==b'\xc8\x00' and self.binding and self.last['status'] in ('pending','result'):
                r = self.last
                if (body==REJECTED and self._bound(host) and 'evidence' not in r
                        and host.world['player']['gold']==r['gold']):
                    self._write(dict(r,status='declined'))
                    self.binding = None
                else:
                    self._record(host,guild=_candidate(bytes(body),r['name'],owner==self.config.founders[0]))
            else:
                return
        except (ValueError,KeyError,TypeError,OSError):
            self.offer = None
        self.publish(host)

    def recheck(self, host):
        r = self.last
        if not r or r['status'] not in ('declined','result') or self.store.faulted:
            return
        p = host.world['player']
        success = r['status']=='result'
        leader = r['owner']==r['founders'][0]
        expected = (dict(id=r['evidence']['guild'],rank=12 if leader else 10,name=r['name'])
                    if success else dict(id=0,rank=0,name=''))
        if (host.epoch>r['epoch'] and host.client.character['slot']==r['slot']
                and p['name']==r['owner'] and p['gold']==r['gold']-(FEE if leader and success else 0)
                and type(p['guild']['id']) is int and type(p['guild']['rank']) is int and p['guild']==expected):
            try:
                self._write(dict(r,status='verified' if success else 'rechecked'))
            except (ValueError,OSError):
                # A storage fault must not prevent the authoritative map entry.
                self.clear()

    async def action(self, host, obj):
        async with host.request_lock:
            require(type(obj) is dict and set(obj)=={'action','view','token'} and self.config)
            v = self.view(host)
            require(v and type(obj['view']) is dict and obj['view']==v
                    and all(type(obj['view'][k]) is type(x) for k,x in v.items()))
            action = obj['action']
            require((action,v['status']) in (('propose','available'),('decline','invited'))
                    or self.config.consent and (action,v['status'])==('agree','invited'))
            if action=='propose':
                self._fresh()
            context = self._capture(host)
            if action!='propose':
                require(self.binding==context)
            if obj['token'] is None:
                token = secrets.token_hex(16)
                self.offer = (action,token,context,monotonic()+30)
                return dict(token=token)
            token = obj['token']
            offer, self.offer = self.offer, None
            require(offer and offer[:3]==(action,token,context) and monotonic()<=offer[3])
            def guard():
                try:
                    if monotonic()>offer[3] or self.view(host)!=v or self._capture(host)!=context:
                        return False
                    if action=='propose':
                        self._fresh()
                        self._write(self._base(host,action,token),append=True)
                    else:
                        require(self.binding==context)
                        self._write(dict(self.last,intent=action,token=token))
                    self.binding = context
                    return True
                except (OSError,ValueError,TypeError,KeyError):
                    return False
            try:
                await asyncio.wait_for(host.client.send_guarded(self.config.request(action),guard),3)
            except (TimeoutError,ProtocolError,OSError,asyncio.CancelledError) as exc:
                if self.last and self.last['token']==token and self.last['status']=='pending':
                    self._write(dict(self.last,status='unconfirmed'))
                    self.binding = None
                self.publish(host)
                if isinstance(exc,asyncio.CancelledError):
                    raise
                raise ValueError('未能核实本次提案。请核对四方状态，勿重发。') from exc
            self.publish(host)
            return dict(charter=self.view(host))
