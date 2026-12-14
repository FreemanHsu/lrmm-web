"""One application and approval for an explicitly pinned private guild."""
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
        raise ValueError('请核对本人、会籍、申请名单和同城目标，勿重复提交。')


def pin(value,allowed):
    fields = value.split(',')
    require(len(fields)==4 and fields[0].isascii() and fields[0].isdigit())
    guild,name,leader,candidate = fields
    require(_integer(int(guild),1,65535) and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',name)
            and len(allowed)==5 and leader!=candidate and {leader,candidate}<=allowed)
    return int(guild),name,leader,candidate


def validate(r):
    require(type(r) is dict and set(r)=={'guild','name','leader','candidate','owner','slot','entry',
            'epoch','number','before','verified','submitted','token'} and _integer(r['epoch'])
            and _integer(r['entry']) and _integer(r['slot'],0,2) and _integer(r['guild'],1,65535)
            and type(r['verified']) is type(r['submitted']) is bool
            and type(r['token']) is str and re.fullmatch('[0-9a-f]{32}',r['token'])
            and type(r['name']) is str and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',r['name'])
            and type(r['before']) is list and len(r['before']) in (0,4))
    for i,g,n in r['before']:
        require(_integer(i,1,65535) and _integer(g,10,12) and (g==12)==(n==r['leader']))
    names = [r['candidate'],r['leader']]+[n for i,g,n in r['before']]
    require(all(type(n) is str and re.fullmatch('[A-Za-z0-9]{1,12}',n) for n in names)
            and len(set(n.lower() for n in names))==(5 if r['before'] else 2)
            and (r['number'] is None or _integer(r['number'],1,65535)))
    if r['before']:
        require(r['owner']==r['leader'] and any(g==12 for _,g,_ in r['before'])
                and r['number'] and len({r['number'],*(i for i,_,_ in r['before'])})==5)
    else:
        require(r['owner']==r['candidate'] and (not r['submitted'] or r['number']))
    return r


def applicant(body,candidate):
    # Single page, exactly one applicant. Discard the server's ancillary fields.
    raw = candidate.encode('ascii')+b'\0'
    require(body[:4]==b'\xc8\x06\0\1' and len(body)==15+len(raw)
            and body[6:6+len(raw)]==raw and body[-2:]==b'\1\0')
    number, = struct.unpack_from('<H',body,4)
    require(number)
    return number


class Admission:
    def __init__(self,path):
        self.store = AtomicJSONStore(path,validate)
        self.record = self.store.value
        self.config = None
        self.clear()

    def clear(self):
        self.pending = self.offer = self.number = None
        self.failed = False

    @property
    def unresolved(self):
        return self.store.faulted or bool(self.record and not self.record['verified'])

    def _write(self,r):
        self.store.write(r)
        self.record = r

    def matches(self,owner,slot):
        r = self.record
        return (r and self.config==(r['guild'],r['name'],r['leader'],r['candidate'])
                and (owner,slot)==(r['owner'],r['slot']) and not self.store.faulted)

    def joined(self,host,player,g):
        p = host.party_context
        return (p and self.matches(p.name,p.owner[1]) and p.name==self.config[3]
                and g and (g.get('id'),g.get('name'),g.get('rank'))==(*self.config[:2],10)
                and player.get('name')==p.name and getattr(host.client,'login_epoch',host.epoch)>self.record['epoch'])

    def recheck(self,scope,rows,login):
        r = self.record
        if not self.matches(scope[3],scope[2].owner[1]) or r['verified'] or login<=r['epoch']:
            return
        if scope[4:6]!=self.config[:2] or len(rows)!=5:
            return
        if [n for i,g,n,on in rows if g==12]!=[r['leader']]:
            return
        if not any(n==r['candidate'] and g==10 and r['number'] in (None,i) for i,g,n,on in rows):
            return
        before = sorted([i,g,n] for i,g,n,on in rows if n!=r['candidate'])
        if not r['before'] or before==sorted(r['before']):
            self._write(dict(r,verified=True))

    def view(self,host,group):
        if group.departure.plan or group.departure.unresolved:
            return None
        if not self.config or not host.ready or host.phase!='online' or not host.world:
            return None
        guild,name,leader,candidate = self.config
        p = host.party_context
        if not p or p.name not in (leader,candidate) or not host._party_current(p):
            return None
        if self.store.faulted or self.record:
            if self.matches(p.name,p.owner[1]) and self.record['verified']:
                return None
            if self.matches(p.name,p.owner[1]) and group.login_epoch(host)>self.record['epoch'] and group._scope(host):
                status = 'recheck'
            elif self.matches(p.name,p.owner[1]) and p.name==candidate and self.record['submitted']:
                status = 'submitted'
            else:
                status = 'unconfirmed'

        elif group.changed==group.login_epoch(host) or host.world['map']!='057':
            return None
        elif p.name==candidate:
            if host.world['player'].get('guild')!=dict(id=0,rank=0,name='') or host.charter.last:
                return None
            status = 'apply'
        else:
            s = group._scope(host)
            if (not s or s!=group.context or s[4:]!=(guild,name,12) or not group.rows
                    or not group.model or len(group.rows)!=4
                    or set(group.founders)!={n for _,_,n,_ in group.rows}
                    or candidate in group.founders):
                return None
            status = ('unknown' if self.failed else 'loading' if self.pending else
                      'empty' if self.number==0 else 'approve' if self.number else 'list')
        return dict(owner=p.name,epoch=host.epoch,entry_generation=host.entry_generation,
                    revision=group.revision,name=name,leader=leader,candidate=candidate,status=status)

    def _capture(self,host,group,v):
        require(self.view(host,group)==v and not group.duty.pending and not group.duty.store.faulted
                and not group.transfer.unresolved and not group.transfer.pair
                and not host.charter.config and len(host.social_allowed_names)==5
                and set(self.config[2:])<=host.social_allowed_names)
        p = host.party_context
        s = (host.epoch,host.entry_generation,p,p.name)
        peer = v['leader'] if v['status']=='apply' else v['candidate']
        return contact(host,group,s,peer),self.number

    def observe(self,host,group,body):
        if not self.config:
            return
        if body[:2]==b'\xc8\x06' and self.pending:
            ticket,self.pending = self.pending,None
            try:
                require(self.view(host,group)==ticket[0] and self._capture(host,group,ticket[0])==ticket[1])
                self.number = 0 if body==b'\xc8\x06\0\0\0\0' else applicant(body,self.config[3])
                require(not self.number or all(i!=self.number for i,g,n,on in group.rows))
            except (ValueError,TypeError,KeyError,AttributeError):
                self.failed = True
            group.publish(host)
        r = self.record
        if not r or r['verified'] or (host.epoch,host.entry_generation)!=(r['epoch'],r['entry']):
            return
        if body[:2]==b'\xc8\x03' and r['owner']==r['candidate'] and not r['submitted']:
            prefix = struct.pack('<BBBHB',200,3,0,r['guild'],1)+r['name'].encode()+b'\0'
            if body.startswith(prefix) and len(body)==len(prefix)+2:
                number, = struct.unpack_from('<H',body,len(prefix))
                if number:
                    self._write(dict(r,submitted=True,number=number))
                    group.publish(host)
        if body[:2]==b'\xc8\x07':
            group.invalidate(host)

    async def action(self,host,group,obj):
        async with host.request_lock:
            require(type(obj) is dict and set(obj)=={'view','token'} and type(obj['view']) is dict)
            v,token = obj['view'],obj['token']
            require(v.get('status') in ('list','apply','approve')
                    and all(_integer(v.get(k)) for k in ('epoch','entry_generation','revision')))
            context = self._capture(host,group,v)
            reading = v['status']=='list'
            if reading:
                require(token is None)
                ticket = (v,context)
                request = b'\xc8\x06\1\0'
            elif token is None:
                token = secrets.token_hex(16)
                self.offer = (v,context,token,monotonic()+30)
                return dict(token=token)
            else:
                offer,self.offer = self.offer,None
                require(offer and offer[:3]==(v,context,token) and monotonic()<=offer[3])
                request = (struct.pack('<BBH',200,3,self.config[0])+b'Hello\0' if v['status']=='apply'
                           else struct.pack('<BBHB',200,7,self.number,1))
            def guard():
                try:
                    require(context==self._capture(host,group,v))
                    if reading:
                        self.pending = ticket
                    else:
                        require(monotonic()<=offer[3])
                        self._write(dict(guild=self.config[0],name=v['name'],leader=v['leader'],
                            candidate=v['candidate'],owner=v['owner'],slot=host.party_context.owner[1],
                            entry=host.entry_generation,epoch=host.epoch,number=self.number,
                            before=[list(row[:3]) for row in group.rows or ()],token=token,
                            submitted=False,verified=False))
                        group.invalidate(host)
                    return True
                except (OSError,ValueError,KeyError,TypeError,AttributeError):
                    return False
            async def timeout():
                await asyncio.sleep(8)
                if self.pending is ticket:
                    self.pending = None
                    self.failed = True
                    group.publish(host)
            try:
                await asyncio.wait_for(host.client.send_guarded(request,guard),3)
            except (ProtocolError,OSError,TimeoutError) as exc:
                raise ValueError('入会操作未核实，请重新登录核对。') from exc
            finally:
                if reading and self.pending is ticket:
                    host.task(timeout())
                    group.publish(host)
            return dict(status='pending')
