"""Entry-scoped member page for a verified, isolated 1707 guild."""
import asyncio
import json
import re
import struct
from chat import _outgoing_text, _parse
from client import ProtocolError
from guild_duty import GuildDuty
from guild_admission import Admission
from guild_departure import Departure
from guild_invitation import Invitation
from guild_store import GuildStore
from guild_transfer import GuildTransfer
from guild_view import GuildView, Member, Roster, serial, label
from region_travel import _character, _integer


def require(ok):
    if not ok:
        raise ValueError('公会名单未核实，请核对当前角色、入图记录和成员范围。')


def members(body, allowed, owner, current_rank):
    """Read only mode 1, one complete page. Memo and private fields stay private."""
    require(type(body) is bytes and body[:4]==b'\xc8\x05\0\1' and 20<=len(body)<=512)
    pos = 4

    def take(fmt):
        nonlocal pos
        size = struct.calcsize('<'+fmt)
        require(pos+size<=len(body))
        values = struct.unpack_from('<'+fmt,body,pos)
        pos += size
        return values

    def text(limit):
        nonlocal pos
        end = body.find(b'\0',pos)
        require(pos<=end<=pos+limit)
        raw = body[pos:end]
        pos = end+1
        return raw

    def row():
        number,rank = take('HB')
        name = text(12).decode('ascii')
        take('HB')
        require(name in allowed and rank in (10,11,12))
        return number,rank,name

    leader = row()
    count, = take('B')
    require(leader[1]==12 and 1<=count<=6)
    result = []
    for _ in range(count):
        number,rank,name = row()
        text(32)
        _,online = take('HB')
        require(online in (0,1) and (rank!=12 or leader==(number,rank,name)))
        require(name!=owner or online==1 and rank==current_rank)
        result.append((number,rank,name,bool(online)))
    total, = take('H')
    require(total==count and pos==len(body) and sum(r==12 for _,r,_,_ in result)==1
            and len({n for n,_,_,_ in result})==len({n for _,_,n,_ in result})==count
            and any(n==owner for _,_,n,_ in result))
    return tuple(result)


class GuildMembers:
    def __init__(self,path=None):
        self.duty = GuildDuty(path) if path else None
        self.transfer = GuildTransfer(path.with_name('guild-transfer-journal.json')) if path else None
        self.admission = Admission(path.with_name('guild-admission-journal.json')) if path else None
        self.departure = Departure(path.with_name('guild-departure-journal.json')) if path else None
        self.invitation = Invitation(path.with_name('guild-invite-journal.json')) if path else None
        self.vault = GuildStore(path.with_name('guild-store-journal.json')) if path else None
        self.changed = None
        self.revision = 0
        self.channel = False
        self.audience = None
        self.clear()

    def configure_audience(self,env,allowed):
        """Explicit channel-only pin for the three remaining founders after removal."""
        if 'LRMM_GUILD_AUDIENCE' not in env:
            return
        require(self.channel and self.duty and not any(env.get('LRMM_GUILD_'+key)
                for key in ('NAME','DUTY','ADMISSION','DEPARTURE','TRANSFER','INVITE','STORE')))
        raw = env['LRMM_GUILD_AUDIENCE']
        require(type(raw) is str and len(raw)<=512)
        try:
            data = json.loads(raw)
        except ValueError:
            raise ValueError('公会频道名单格式无效。') from None
        require(type(data) is list and len(data)==3)
        guild,name,rows = data
        require(_integer(guild,1,65535) and type(name) is str
                and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',name)
                and type(rows) is list and len(rows)==3)
        for row in rows:
            require(type(row) is list and len(row)==3 and _integer(row[0],1,65535)
                    and _integer(row[1],10,12) and type(row[2]) is str and row[2] in allowed)
        require(len({i for i,g,n in rows})==len({n.lower() for i,g,n in rows})==3
                and sum(g==12 for i,g,n in rows)==1)
        self.audience = guild,name,frozenset(map(tuple,rows))

    def _channel_allowed(self,scope,rows,founders):
        if not self.channel:
            return False
        if not self.audience:
            return {n for i,g,n,on in rows}==set(founders)
        # Never substitute this list for the charter or administrative targets.
        current = frozenset((i,g,n) for i,g,n,on in rows)
        if (self.audience!=(*scope[4:6],current) or not {n for i,g,n in current}<set(founders)
                or self.duty.pending or self.duty.store.faulted or self.admission.unresolved
                or self.departure.unresolved or self.transfer.unresolved):
            return False
        prior = self.departure.record
        if prior:
            return (prior['action']=='remove' and prior['owner']==scope[3]==prior['leader']
                    and prior['slot']==scope[2].owner[1] and (prior['guild'],prior['name'])==scope[4:6]
                    and current=={tuple(row) for row in prior['before'] if row[2]!=prior['target']})
        return True

    def clear(self):
        if self.duty:
            self.admission.clear()
            self.departure.offer = self.vault.visit.offer = None
            self.invitation.clear()
            self.duty.offer = None
            self.transfer.clear()
        self.founders = ()
        self.refresh_needed = False
        self.used = set()
        self.pending = self.context = self.model = self.rows = None
        self.failed = False
        self.revision += 1

    def _scope(self, host):
        if not host.ready or not host.world or host.phase!='online':
            return None
        if self.admission and self.admission.config and not host.charter.last:
            p = host.party_context
            player = host.world['player']
            g = player.get('guild')
            if host._party_current(p) and self.admission.joined(host,player,g):
                return host.epoch,host.entry_generation,p,p.name,g['id'],g['name'],10
            return None
        r = host.charter.last
        if not r or r['status']!='verified' or host.charter.store.faulted:
            return None
        p = host.party_context
        g = host.world['player'].get('guild')
        if (not host._party_current(p) or p.name!=r['owner'] or p.owner[1]!=r['slot']
                or not g or not serial(g.get('id')) or g['id']!=r['evidence']['guild']
                or g.get('name')!=r['name'] or not _integer(g.get('rank'),10,12)
                or not set(r['founders'])<=host.social_allowed_names):
            return None
        return (host.epoch,host.entry_generation,p,p.name,g['id'],g['name'],g['rank'])

    @staticmethod
    def login_epoch(host):
        # Map handoffs also increment host.epoch, without a new login.
        return getattr(host.client,'login_epoch',host.epoch)

    def invalidate(self,host):
        self.changed = self.login_epoch(host)
        self.clear()
        self.publish(host)

    def view(self,host):
        scope = self._scope(host)
        extra = {'guild_admission':self.admission.view(host,self)} if self.admission and self.admission.config else {}
        if self.invitation and self.invitation.config:
            extra['guild_invite'] = self.invitation.view(host,self)
        if self.departure and self.departure.plan:
            extra['guild_departure'] = self.departure.view(host,self)
        if not scope or self.context and self.context!=scope:
            return dict(guild_members=None,guild_view=None,**extra)
        status = 'pending' if self.pending else 'unknown' if self.failed else 'available'
        meta = dict(epoch=scope[0],entry_generation=scope[1],owner=scope[3],
                    name=scope[5],revision=self.revision,status=status)
        if self.changed==self.login_epoch(host):
            meta.update(status='changed')
        elif self.refresh_needed and status=='available' and self._eligible(host,self.model):
            meta['refresh_needed'] = True
        if self.duty:
            if self.vault.enabled:
                meta['vault'] = self.vault.view(host,self,scope)
                if meta['vault']==dict(status='available'):
                    if self.vault.reconciled==(scope,self.revision):
                        meta['vault_reconciled'] = True
                    action = self.vault.visit.action(host,self,scope)
                    if action:
                        meta['vault_item'] = action
                        if self.vault.visit.recipient:
                            meta['vault_peer'] = (self.vault.visit.recipient if action=='give'
                                                  else self.departure.plan[2])
            pending = self.duty.pending
            meta['duty_pending'] = bool(pending or self.duty.store.faulted)
            meta['transfer'] = self.transfer.view(host,self,scope)
            meta['duties'] = [] if meta['transfer'] else self.duty.options(self,scope)
        if self.rows:
            meta['officers'] = [n for _,g,n,_ in self.rows if g==11]
        visible = self.model
        if visible and visible.permits(visible.binding(),'channel') and not self._eligible(host,visible):
            visible = None
        return dict(guild_members=meta,guild_view=visible.public() if visible else None,**extra)

    def publish(self,host):
        if host.ready:
            host.emit('guild_state',entry_generation=host.entry_generation,**self.view(host))

    def observe(self,host,body):
        if self.vault and body[:2]==b'\xc8\x16':
            try:
                self.vault.observe(host,self,bytes(body))
            except (ValueError,OSError):
                self.invalidate(host)
            return
        if self.invitation and body[:2] in (b'\xc8\x19',b'\xc8\x15'):
            try:
                self.invitation.observe(host,self,bytes(body))
            except (ValueError,OSError,TypeError,KeyError,AttributeError):
                return
            return
        if self.departure and body[:2] in (b'\xc8\x08',b'\xc8\x0a'):
            try:
                self.departure.observe(host,self,bytes(body))
            except (OSError,ValueError):
                pass
            return
        # A channel-only or dedicated clerk session cannot approve admission
        # or succession. Retire the old roster even without a matching operation.
        isolated = self.audience or (self.vault and self.vault.visit.mode)
        if isolated and self.context and body[:2] in (b'\xc8\x07',b'\xc8\x0f'):
            self.invalidate(host)
            return
        if self.admission and body[:2] in (b'\xc8\x03',b'\xc8\x06',b'\xc8\x07'):
            try:
                self.admission.observe(host,self,bytes(body))
            except (OSError,ValueError):
                self.invalidate(host)
            return
        if self.transfer and body[:2] in (b'\xc8\x0f',b'\xc8\x10'):
            try:
                self.transfer.observe(host,self,bytes(body))
            except (OSError,ValueError):
                self.invalidate(host)
            return
        if body[:2]==b'\xc8\x1b':
            try:
                if self.duty:
                    self.duty.notice(self._scope(host),bytes(body))
            except (ValueError, OSError):
                pass
            self.invalidate(host)
            return
        if body[:2]==b'\xc8\x0c':
            self._message(host,body)
            return
        if not self.pending or body[:2]!=b'\xc8\x05':
            return
        self.pending = None
        self.revision += 1
        try:
            scope = self._scope(host)
            require(scope and scope==self.context)
            epoch,entry,_,owner,guild,name,rank = scope
            rows = members(bytes(body),host.social_allowed_names,owner,rank)
            people = tuple(Member(i+1,n,r==12,online) for i,r,n,online in rows)
            key = next(m.key for m in people if m.name==owner)
            model = GuildView(epoch,entry,key,owner)
            founders = host.charter.last['founders'] if host.charter.last else ()
            if self.admission and self.admission.config:
                self.admission.recheck(scope,rows,self.login_epoch(host))
                cfg = self.admission.config
                if len(rows)==5 and cfg[:2]==(guild,name) and any(n==cfg[2] and g==12 for i,g,n,on in rows):
                    require(not self.admission.store.faulted and (not self.admission.record or self.admission.record['verified']))
                    founders = tuple(sorted(host.social_allowed_names))
                elif not founders:
                    raise ValueError('尚未核对入会结果。')
            if self.departure:
                self.departure.recheck_remove(scope,rows,self.login_epoch(host))
                if self.departure.surviving(self,scope,rows,host.social_allowed_names):
                    founders = tuple(n for i,g,n,on in rows)
            grants = frozenset({'channel'}) if self._channel_allowed(scope,rows,founders) else frozenset()
            require(model.replace((epoch,entry,key),self.revision,roster=Roster(guild,name,people,grants)))
            self.founders = tuple(founders)
            if self.duty:
                self.duty.recheck(scope,rows,self.login_epoch(host))
                self.transfer.recheck(scope,rows,self.login_epoch(host))
            self.rows,self.model = rows,model
            if self.vault:
                self.vault.recheck_sender(host,self,scope)
        except (ValueError,TypeError,KeyError,OSError):
            self.failed = True
            self.rows = self.model = None
        self.publish(host)

    def _eligible(self,host,model):
        return (self.channel and model and model is self.model and self.context and self.rows
                and self._scope(host)==self.context
                and model.permits(model.binding(),'channel')
                and self._channel_allowed(self.context,self.rows,self.founders)
                and tuple((m.key,m.name,m.leader,m.online) for m in model.roster.members)==
                    tuple((i+1,n,g==12,on) for i,g,n,on in self.rows))

    def _message(self,host,body):
        model = self.model
        if not self._eligible(host,model):
            return
        try:
            sender,text = _parse(bytes(body),0xc8,(12,127),2)
            match = next((m for m in model.roster.members if m.name==sender),None)
            if not match:
                return
            if not match.online:
                # Never replay or publish the unverified line. Only signal once per list.
                if not self.refresh_needed and label(text):
                    self.refresh_needed = True
                    self.publish(host)
                return
            if model.receive(model.binding(),model.roster.guild,match.key,model.sequence+1,text):
                self.publish(host)
        except ValueError:
            return

    async def send(self,host,obj):
        async with host.request_lock:
            model = self.model
            require(self._eligible(host,model) and type(obj) is dict
                    and set(obj)=={'epoch','entry_generation','revision','request_id','text'}
                    and all(serial(obj[k]) for k in ('epoch','entry_generation','revision'))
                    and (obj['epoch'],obj['entry_generation'],obj['revision'])==
                        (model.epoch,model.entry,model.revision))
            rid = obj['request_id']
            require(type(rid) is str and re.fullmatch('[a-f0-9-]{36}',rid)
                    and rid not in self.used and len(self.used)<128)
            wire = _outgoing_text(obj['text'])
            require(obj['text'].lstrip()[0].isalnum())
            body = b'\xc8\x0c'+model.name.encode('ascii')+b'\0'+wire+b'\0'
            def guard():
                if not self._eligible(host,model) or rid in self.used:
                    return False
                self.used.add(rid)
                return True
            try:
                await asyncio.wait_for(host.client.send_guarded(body,guard),3)
            except (ProtocolError,OSError,TimeoutError) as exc:
                raise ValueError('公会消息发送状态未确认。') from exc
            return dict(status='sent_unconfirmed')

    async def query(self,host,obj):
        async with host.request_lock:
            scope = self._scope(host)
            require(scope and self.changed!=self.login_epoch(host) and not self.pending and not self.failed
                    and not (self.admission and (self.admission.pending or self.admission.failed))
                    and type(obj) is dict and set(obj)=={'epoch','entry_generation','revision'}
                    and all(serial(v) for v in obj.values())
                    and (obj['epoch'],obj['entry_generation'],obj['revision'])==(*scope[:2],self.revision))
            revision = self.revision
            ticket = object()
            def guard():
                if (self._scope(host)!=scope or self.revision!=revision or self.pending
                        or self.failed or _character(host)[1]!=scope[3]):
                    return False
                if self.admission:
                    self.admission.clear()
                    self.departure.offer = None
                if self.transfer:
                    self.transfer.clear()
                self.context,self.pending = scope,ticket
                self.rows = self.model = None
                self.refresh_needed = False
                self.revision += 1
                return True
            def fail():
                if self.pending is ticket:
                    self.pending = None
                    self.failed = True
                    self.revision += 1
                    self.publish(host)
            try:
                # Page one, authenticated member view. No guild or character
                # identifier comes from the request or the UI.
                await asyncio.wait_for(host.client.send_guarded(b'\xc8\x05\x01\0\x01',guard),3)
            except (TimeoutError,OSError,ProtocolError,asyncio.CancelledError) as exc:
                fail()
                if isinstance(exc,asyncio.CancelledError):
                    raise
                raise ValueError('未能核实本次查询，请重新登录核对。') from exc
            if self.pending is ticket:
                async def expire():
                    await asyncio.sleep(8)
                    fail()
                host.task(expire())
                self.publish(host)
            return self.view(host)
