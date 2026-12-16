"""Founding leader handoff within one private guild on original 1707.

The invitation has no embedded names or request id. Bind it to one explicitly
configured pair, a verified roster and a currently visible peer. No retries.
"""
import asyncio
import re
import secrets
import struct
from time import monotonic

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from guild_duty import contact
from region_travel import _integer


def require(ok):
    if not ok:
        raise ValueError('请先核对双方身份、会员名单和转让记录。')


def validate(r):
    require(type(r) is dict and set(r)=={'guild','name','owner','slot','epoch','entry','before',
            'leader','successor','result','intent','verified','token'}
            and _integer(r['guild'],1,65535) and _integer(r['slot'],0,2)
            and _integer(r['epoch']) and _integer(r['entry'])
            and type(r['verified']) is bool and type(r['result']) in (int,type(None))
            and (r['result'] is None or _integer(r['result'],0,255))
            and type(r['name']) is str and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',r['name'])
            and type(r['token']) is str and re.fullmatch('[0-9a-f]{32}',r['token']))
    rows = r['before']
    require(type(rows) is list and len(rows)==4)
    for row in rows:
        require(type(row) is list and len(row)==3 and _integer(row[0],1,65535)
                and _integer(row[1],10,12) and type(row[2]) is str
                and re.fullmatch('[A-Za-z0-9]{1,12}',row[2]))
    require(len({i for i,g,n in rows})==len({n.lower() for i,g,n in rows})==4
            and [n for i,g,n in rows if g==12]==[r['leader']]
            and any(g!=12 and n==r['successor'] for i,g,n in rows)
            and (r['intent'],r['owner']) in (('propose',r['leader']),('accept',r['successor']))
            and (not r['verified'] or r['result'] in (None,0)))
    return r


class GuildTransfer:
    def __init__(self,path):
        self.store = AtomicJSONStore(path,validate)
        self.record = self.store.value
        self.pair = ()
        self.clear()

    def clear(self):
        self.offer = self.invitation = None

    @property
    def unresolved(self):
        return self.store.faulted or bool(self.record and not self.record['verified'])

    def _write(self,r):
        self.store.write(r)
        self.record = r

    def _capture(self,host,group):
        scope = group._scope(host)
        require(scope and scope==group.context and group.rows and group.model and not self.record
                and not group.admission.unresolved and not group.departure.unresolved
                and not self.store.faulted and not group.duty.pending and not group.duty.store.faulted
                and len(self.pair)==2 and len(set(self.pair))==2 and scope[3] in self.pair
                and len(group.rows)==4 and set(group.founders)=={n for _,_,n,_ in group.rows}
                and set(self.pair)<=set(group.founders) and self.pair[0]==group.founders[0])
        leader,successor = self.pair
        owner = scope[3]
        peer = successor if owner==leader else leader
        require(all(on and i and (g==12)==(n==leader) for i,g,n,on in group.rows if n in self.pair))
        require(_integer(host.world['player']['level'],30,1000))
        return self.pair,contact(host,group,scope,peer,minimum=30)

    def view(self,host,group,scope):
        if self.unresolved:
            return dict(status='pending')
        if not self.pair or self.record or not scope or not group.rows:
            return None
        try:
            context = self._capture(host,group)
        except (ValueError,TypeError,KeyError,AttributeError):
            return None
        leader,successor = self.pair
        if scope[3]==leader:
            status = 'propose'
        elif self.invitation:
            status = ('accept' if self.invitation[0]==context and monotonic()<self.invitation[1]
                      else 'expired')
        else:
            status = 'waiting'
        result = dict(status=status,leader=leader,successor=successor)
        if status=='accept':
            result['local_answer_until_ms'] = int(self.invitation[1]*1000)
        return result

    def observe(self,host,group,body):
        # A direct C8 10 can only offer confirmation. Never infer new powers.
        scope = group._scope(host)
        if body==b'\xc8\x10' and scope and self.pair and scope[3]==self.pair[1]:
            if self.invitation is None:
                try:
                    self.invitation = (self._capture(host,group),monotonic()+30)
                except (ValueError,TypeError,KeyError,AttributeError):
                    return
                self.offer = None
                ticket = self.invitation
                async def expire():
                    while self.invitation is ticket:
                        remaining = ticket[1]-monotonic()
                        if remaining<=0:
                            self.offer = None
                            group.publish(host)
                            return
                        await asyncio.sleep(remaining)
                host.task(expire())
                group.publish(host)
            return
        r = self.record
        if body[:2]==b'\xc8\x0f' and r and not r['verified'] and scope and (
                scope[:2]==(r['epoch'],r['entry']) and scope[3:6]==(r['owner'],r['guild'],r['name'])):
            try:
                if len(body)==3 and r['result'] is None:
                    self._write(dict(r,result=body[2]))
            finally:
                group.invalidate(host)

    def recheck(self,scope,rows,login):
        r = self.record
        if not r or r['verified'] or r['result'] not in (None,0) or login<=r['epoch']:
            return
        if (scope[3:6]!=(r['owner'],r['guild'],r['name']) or scope[2].owner[1]!=r['slot']):
            return
        expected = sorted((i,12 if n==r['successor'] else 10 if n==r['leader'] else g,n)
                          for i,g,n in r['before'])
        if expected==sorted(row[:3] for row in rows):
            self._write(dict(r,verified=True))

    async def action(self,host,group,obj):
        async with host.request_lock:
            require(type(obj) is dict and set(obj)=={'epoch','entry_generation','revision','transfer','token'}
                    and all(_integer(obj[k]) for k in ('epoch','entry_generation','revision'))
                    and (obj['epoch'],obj['entry_generation'],obj['revision'])==
                        (host.epoch,host.entry_generation,group.revision))
            context = self._capture(host,group)
            scope = group.context
            view = self.view(host,group,scope)
            require(view and view==obj['transfer'] and view['status'] in ('propose','accept'))
            intent = view['status']
            if intent=='accept':
                require(_integer(obj['transfer'].get('local_answer_until_ms')))
            leader,successor = self.pair
            if obj['token'] is None:
                token = secrets.token_hex(16)
                self.offer = (context,token,monotonic()+30)
                return dict(token=token)
            offer,self.offer = self.offer,None
            token = obj['token']
            require(offer and offer[:2]==(context,token) and monotonic()<offer[2])
            number = next(i for i,g,n,on in group.rows if n==successor)
            # Change_Master reads the target member word and an unused byte.
            request = struct.pack('<BBHB',200,15,number,0) if intent=='propose' else b'\xc8\x10\x01'
            def guard():
                try:
                    require(context==self._capture(host,group) and monotonic()<offer[2]
                            and self.view(host,group,scope)==view)
                    self._write(dict(guild=scope[4],name=scope[5],owner=scope[3],slot=scope[2].owner[1],
                        epoch=scope[0],entry=scope[1],before=[list(row[:3]) for row in group.rows],
                        leader=leader,successor=successor,intent=intent,token=token,result=None,verified=False))
                    group.invalidate(host)
                    return True
                except (ValueError,TypeError,KeyError,OSError):
                    return False
            try:
                await asyncio.wait_for(host.client.send_guarded(request,guard),3)
            except (OSError,TimeoutError,ProtocolError) as exc:
                raise ValueError('转让未确认，请先核对两端会籍，勿重复操作。') from exc
            return dict(status='pending')
