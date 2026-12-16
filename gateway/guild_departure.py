"""One voluntary exit or leader removal. Keep the private guild in existence."""
import asyncio
import re
import secrets
import struct
from time import monotonic

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from guild_duty import contact
from region_travel import _integer, _character


def require(ok):
    if not ok:
        raise ValueError('请核对会籍与退出记录，并在马吉利塔会合。')


def validate(r):
    require(type(r) is dict and set(r)=={'epoch','entry','slot','owner','guild','name','before',
            'leader','target','action','token','receipt','verified'}
            and _integer(r['epoch']) and _integer(r['entry']) and _integer(r['slot'],0,2)
            and _integer(r['guild'],1,65535) and type(r['name']) is str
            and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',r['name'])
            and type(r['token']) is str and re.fullmatch('[0-9a-f]{32}',r['token'])
            and type(r['verified']) is type(r['receipt']) is bool
            and r['action'] in ('leave','remove') and type(r['before']) is list)
    rows = r['before']
    size = 5 if r['action']=='leave' else 4
    require(len(rows)==size)
    for row in rows:
        require(type(row) is list and len(row)==3 and _integer(row[0],1,65535)
                and _integer(row[1],10,12) and type(row[2]) is str
                and re.fullmatch('[A-Za-z0-9]{1,12}',row[2]))
    require(len({n.lower() for i,g,n in rows})==len({i for i,g,n in rows})==size
            and [n for i,g,n in rows if g==12]==[r['leader']]
            and any(g==10 and n==r['target'] for i,g,n in rows)
            and r['owner']==(r['target'] if r['action']=='leave' else r['leader']))
    return r


class Departure:
    def __init__(self,path):
        self.store = AtomicJSONStore(path,validate)
        self.record = self.store.value
        self.plan = self.offer = None

    @property
    def unresolved(self):
        return self.store.faulted or bool(self.record and not self.record['verified'])

    def _write(self,r):
        self.store.write(r)
        self.record = r

    def configure(self,value,config,allowed):
        require(config)
        guild,name,leader,candidate = config
        fields = value.split(',')
        require(len(fields)==2)
        action,target = fields
        require((action=='leave' and target==candidate) or
                (action=='remove' and target in allowed-{leader,candidate}))
        self.plan = guild,name,leader,action,target

    def surviving(self,group,scope,rows,allowed):
        if not self.plan or self.plan[3]!='remove' or scope[4:6]!=self.plan[:2]:
            return False
        expected = allowed-{self.plan[4],group.admission.config[3]}
        return (len(expected)==3 and {n for i,g,n,on in rows}==expected
                and [n for i,g,n,on in rows if g==12]==[self.plan[2]] and not self.unresolved)

    def view(self,host,group):
        if not self.plan or not host.ready or not host.world or host.phase!='online':
            return None
        guild,name,leader,action,target = self.plan
        p = host.party_context
        if not p or p.name!=(target if action=='leave' else leader) or not host._party_current(p):
            return None
        if self.unresolved:
            status = 'checking'
        elif self.record or not group.rows or not group.model or host.world['map']!='057':
            return None
        else:
            s = group._scope(host)
            expected = set(host.social_allowed_names)
            if action=='remove':
                expected.discard(group.admission.config[3])
            if (not s or s!=group.context or s[4:]!=(guild,name,10 if action=='leave' else 12)
                    or group.admission.unresolved or group.transfer.unresolved or group.duty.pending
                    or group.duty.store.faulted or not group.admission.matches(p.name,p.owner[1])
                    or {n for _,_,n,_ in group.rows}!=expected
                    or not any(n==leader and g==12 and on for _,g,n,on in group.rows)
                    or not any(n==target and i and g==10 and on for i,g,n,on in group.rows)):
                return None
            status = action
        return dict(epoch=host.epoch,entry_generation=host.entry_generation,revision=group.revision,
                    owner=p.name,name=name,leader=leader,target=target,status=status)

    def observe(self,host,group,body):
        r = self.record
        try:
            if (r and not r['receipt'] and not r['verified']
                    and (host.epoch,host.entry_generation)==(r['epoch'],r['entry'])):
                prefix = b'\xc8\x08' if r['action']=='leave' else b'\xc8\x0a\0'
                if body==prefix+r['target'].encode()+b'\0':
                    self._write(dict(r,receipt=True))
        finally:
            group.invalidate(host)

    def recheck_leave(self,host,login):
        r = self.record
        if not r or r['verified'] or r['action']!='leave' or login<=r['epoch']:
            return
        g = host.world['player'].get('guild')
        # This deployment retains the prior guild at grade 4 after a leave.
        left = r['receipt'] and g==dict(id=r['guild'],rank=4,name=r['name'])
        if (_character(host)[1]==r['owner'] and host.client.character['slot']==r['slot']
                and (left or g==dict(id=0,rank=0,name=''))):
            self._write(dict(r,verified=True))

    def recheck_remove(self,scope,rows,login):
        r = self.record
        if not r or r['verified'] or r['action']!='remove' or login<=r['epoch']:
            return
        if scope[3:]!=(r['owner'],r['guild'],r['name'],12) or scope[2].owner[1]!=r['slot']:
            return
        expected = sorted(row for row in r['before'] if row[2]!=r['target'])
        if expected==sorted([i,g,n] for i,g,n,on in rows):
            self._write(dict(r,verified=True))

    def _capture(self,host,group,v):
        require(self.view(host,group)==v and not host.charter.config and not group.transfer.pair
                and not group.duty.enabled)
        peer = v['leader'] if v['status']=='leave' else v['target']
        return contact(host,group,group.context,peer)

    async def action(self,host,group,obj):
        async with host.request_lock:
            require(type(obj) is dict and set(obj)=={'view','token'} and type(obj['view']) is dict)
            v,token = obj['view'],obj['token']
            require(v.get('status') in ('leave','remove')
                    and all(_integer(v.get(k)) for k in ('epoch','entry_generation','revision')))
            context = self._capture(host,group,v)
            if token is None:
                token = secrets.token_hex(16)
                self.offer = (v,context,token,monotonic()+30)
                return dict(token=token)
            offer,self.offer = self.offer,None
            require(offer and offer[:3]==(v,context,token) and monotonic()<=offer[3])
            scope,_,rows,*_ = context
            number = next(i for i,g,n,on in rows if n==v['target'])
            request = b'\xc8\x08' if v['status']=='leave' else struct.pack('<BBH',200,10,number)
            def guard():
                try:
                    require(monotonic()<=offer[3] and context==self._capture(host,group,v))
                    self._write(dict(epoch=scope[0],entry=scope[1],slot=scope[2].owner[1],
                        owner=scope[3],guild=scope[4],name=scope[5],before=[list(row[:3]) for row in rows],
                        leader=v['leader'],target=v['target'],action=v['status'],token=token,
                        receipt=False,verified=False))
                    group.invalidate(host)
                    return True
                except (ValueError,KeyError,TypeError,AttributeError,OSError):
                    return False
            try:
                await asyncio.wait_for(host.client.send_guarded(request,guard),3)
            except (OSError,TimeoutError,ProtocolError) as exc:
                raise ValueError('会籍变更待核，请重新登录，勿重发。') from exc
            return dict(status='pending')
