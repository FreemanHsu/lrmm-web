"""One confirmed change between two non-master ranks in the isolated guild."""
import asyncio
import re
import secrets
import struct
from time import monotonic

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from region_travel import _integer, _character


def require(ok):
    if not ok:
        raise ValueError('请刷新名单，核对会长、同图成员及职务变更记录。')


def ledger(records):
    require(type(records) is list and 1<=len(records)<=32)
    for i,r in enumerate(records):
        require(type(r) is dict and set(r)=={'epoch','entry','slot','owner','name','guild',
                'before','target','token','status','notice'} and _integer(r['epoch']) and _integer(r['entry'])
                and _integer(r['slot'],0,2) and _integer(r['guild'],1,65535)
                and type(r['token']) is str and re.fullmatch('[0-9a-f]{32}',r['token'])
                and type(r['name']) is str and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',r['name'])
                and type(r['notice']) is bool and (r['status']=='verified'
                    or i==len(records)-1 and r['status']=='pending'))
        rows = r['before']
        require(type(rows) is list and len(rows)==4)
        for row in rows:
            require(type(row) is list and len(row)==3 and _integer(row[0],1,65535)
                    and _integer(row[1],10,12) and type(row[2]) is str
                    and re.fullmatch('[A-Za-z0-9]{1,12}',row[2]))
        require(len({row[0] for row in rows})==len({row[2].lower() for row in rows})==4
                and [n for _,grade,n in rows if grade==12]==[r['owner']]
                and any(n==r['target'] and grade!=12 for _,grade,n in rows))
    return records


def contact(host,group,scope,target,minimum=1):
    require(_character(host)[1]==scope[3] and host.world['map']=='057')
    require(host.client.character['slot']==scope[2].owner[1])
    host.check_shop_idle()
    host.charter.check_idle()
    require(not host.charter.store.faulted)
    p = scope[2]
    require(host._party_allowed(p) and not p.pending() and not p.uncertain and not p.invitation
            and not p.members and not host.dialog_session.pending and not host.dialog_session.dialog
            and not host.dialog_session.uncertain)
    peers = [peer for key in p.peers if (peer:=host._party_peer(p,key)) and peer[0]['name']==target]
    require(len(peers)==1 and peers[0][1][0]!=p.owner[0])
    entity,identity = peers[0]
    if minimum>1:
        require(_integer(entity['level'],minimum,1000))
    return scope,group.revision,group.rows,identity,entity['id'],entity['entry_generation']


class GuildDuty:
    def __init__(self,path):
        self.store = AtomicJSONStore(path,ledger)
        self.records = self.store.value or []
        self.enabled = False
        self.offer = None

    @property
    def pending(self):
        if self.records and self.records[-1]['status']=='pending':
            return self.records[-1]

    def _record(self,r,append=False):
        records = (self.records if append else self.records[:-1])+[r]
        self.store.write(records)
        self.records = records

    def _same(self,scope,r):
        return (scope and scope[3:]==(r['owner'],r['guild'],r['name'],12)
                and scope[2].owner[1]==r['slot'])

    def notice(self,scope,body):
        r = self.pending
        if not r or not self._same(scope,r) or scope[:2]!=(r['epoch'],r['entry']) or r['notice']:
            return
        number,grade,_ = next(row for row in r['before'] if row[2]==r['target'])
        prefix = (struct.pack('<BBHB',200,27,r['guild'],21-grade)+r['name'].encode()+b'\0'
                  +struct.pack('<H',number))
        if body.startswith(prefix) and len(body)==len(prefix)+6:
            self._record(dict(r,notice=True))

    def recheck(self,scope,rows,login_epoch):
        r = self.pending
        if r and self._same(scope,r) and login_epoch>r['epoch']:
            expected = sorted((i,21-g if n==r['target'] else g,n) for i,g,n in r['before'])
            if expected==sorted(row[:3] for row in rows):
                self._record(dict(r,status='verified'))

    def options(self,group,scope):
        if (not self.enabled or self.store.faulted or self.pending or len(self.records)>=32
                or group.admission and group.admission.unresolved or group.departure and group.departure.unresolved
                or group.transfer and (group.transfer.unresolved or group.transfer.pair and not group.transfer.record)
                or not scope or scope[6]!=12 or not group.rows or len(group.rows)!=4
                or {n for _,_,n,_ in group.rows}!=set(group.founders)):
            return []
        return [dict(target=n,grade=g) for i,g,n,on in group.rows if i and g in (10,11) and on]

    def _capture(self,host,group,target,grade):
        scope = group._scope(host)
        require(group.model and scope and scope==group.context and _character(host)[1]==scope[3]
                and host.world['map']=='057' and dict(target=target,grade=grade) in self.options(group,scope))

        return contact(host,group,scope,target)

    async def action(self,host,group,obj):
        async with host.request_lock:
            require(type(obj) is dict and set(obj)=={'epoch','entry_generation','revision','target','grade','token'}
                    and all(_integer(obj[k]) for k in ('epoch','entry_generation','revision'))
                    and (obj['epoch'],obj['entry_generation'],obj['revision'])==
                        (host.epoch,host.entry_generation,group.revision)
                    and type(obj['target']) is str and _integer(obj['grade'],10,11))
            target,grade = obj['target'],obj['grade']
            context = self._capture(host,group,target,grade)
            scope,_,rows,*_ = context
            if obj['token'] is None:
                token = secrets.token_hex(16)
                self.offer = (target,grade,token,context,monotonic()+30)
                return dict(token=token)
            token = obj['token']
            offer,self.offer = self.offer,None
            require(offer and offer[:4]==(target,grade,token,context) and monotonic()<=offer[4])
            number = next(i for i,g,n,on in rows if n==target)
            def guard():
                try:
                    require(monotonic()<=offer[4] and context==self._capture(host,group,target,grade))
                    self._record(dict(epoch=scope[0],entry=scope[1],owner=scope[3],slot=scope[2].owner[1],
                        guild=scope[4],name=scope[5],before=[list(row[:3]) for row in rows],
                        target=target,token=token,status='pending',notice=False),append=True)
                    group.invalidate(host)
                    return True
                except (ValueError,OSError,TypeError,KeyError):
                    return False
            try:
                await asyncio.wait_for(host.client.send_guarded(struct.pack('<BBHB',200,23,number,21-grade),guard),3)
            except (OSError,TimeoutError,ProtocolError) as exc:
                raise ValueError('变更未确认，请重新登录核对名单，勿重发。') from exc
            return dict(status='pending')
