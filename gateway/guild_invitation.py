"""Immediate invitation and decline, scoped to former members of a private guild.

The rejection notice carries no peer identity. Allow one invitation per configured
pair, and report receipt observations separately from fresh membership evidence.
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
        raise ValueError('请核对邀请、同城角色和当前名单，勿重复发送。')


def validate(records):
    require(type(records) is list and 1<=len(records)<=2)
    for r in records:
        require(type(r) is dict and set(r)=={'epoch','entry','slot','guild','name','leader','target',
                'action','token','reply'} and _integer(r['epoch']) and _integer(r['entry'])
                and _integer(r['slot'],0,2) and _integer(r['guild'],1,65535)
                and type(r['name']) is str and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',r['name'])
                and all(type(r[k]) is str and re.fullmatch('[A-Za-z0-9]{1,12}',r[k]) for k in ('leader','target'))
                and r['leader']!=r['target'] and r['action'] in ('invite','decline')
                and type(r['token']) is str and re.fullmatch('[0-9a-f]{32}',r['token'])
                and (r['reply'] is None or r['action']=='invite' and _integer(r['reply'],0,255)))
    require(len({r['target'] for r in records})==len(records))
    return records


class Invitation:
    def __init__(self,path):
        self.store = AtomicJSONStore(path,validate)
        self.records = self.store.value or []
        self.config = None
        self.clear()

    def clear(self):
        self.incoming = self.offer = None
        # A durable preimage blocks replay even if this process never got
        # past the writer guard. It cannot certify a completed drain.
        self.sending = self.drained = None

    def configure(self,group,target):
        plan = group.departure.plan
        require(plan and plan[3]=='remove' and target in {group.admission.config[3],plan[4]})
        self.config = (*plan[:3],target)

    def _binding(self,host,group):
        guild,name,leader,target = self.config
        p = host.party_context
        require(host._party_current(p) and p.name in (leader,target)
                and not group.duty.pending and not group.duty.store.faulted
                and not group.admission.unresolved and not group.departure.unresolved
                and not group.transfer.unresolved and not self.store.faulted
                and not any(r['target']==target for r in self.records)
                and group.changed!=group.login_epoch(host))
        s = (host.epoch,host.entry_generation,p,p.name)
        if p.name==leader:
            require(group.context and group._scope(host)==group.context and group.rows and group.model
                    and group.context[4:]==(guild,name,12)
                    and group.departure.record and group.departure.record['verified']
                    and group.departure.surviving(group,group.context,group.rows,host.social_allowed_names))
            return contact(host,group,s,target)
        require(host.world['player'].get('guild')==dict(id=guild,name=name,rank=4))
        return contact(host,group,s,leader,minimum=30)

    def view(self,host,group):
        if not self.config or not host.ready or host.phase!='online' or not host.world:
            return None
        guild,name,leader,target = self.config
        p = host.party_context
        if not p or p.name not in (leader,target) or not host._party_current(p):
            return None
        base = dict(epoch=host.epoch,entry_generation=host.entry_generation,revision=group.revision,
                    name=name,leader=leader,target=target,owner=p.name,map=host.world['map'])
        prior = next((r for r in self.records if r['target']==target),None)
        if prior:
            owner = prior['leader'] if prior['action']=='invite' else prior['target']
            if (prior['guild'],prior['name'],prior['leader'],owner)!=(guild,name,leader,p.name):
                return None
            if (prior['epoch'],prior['entry'],prior['slot'])!=(host.epoch,host.entry_generation,p.owner[1]):
                return None
            if prior['reply'] is None and self.drained!=prior['token']:
                return dict(base,status='invite_sending' if self.sending==prior['token'] else 'invite_uncertain')
            if prior['action']=='decline':
                return dict(base,status='declined')
            return dict(base,status='sent' if prior['reply'] is None else
                        'refused' if prior['reply']==0 else 'unavailable')
        try:
            binding = self._binding(host,group)
        except (ValueError,TypeError,AttributeError,KeyError):
            binding = None
        if p.name==leader and binding:
            return dict(base,status='invite',key='3:'+str(binding[4]),generation=binding[5])
        if p.name==target and self.incoming:
            if binding!=self.incoming[0] or monotonic()>=self.incoming[1]:
                return dict(base,status='expired')
            return dict(base,status='decline',key='3:'+str(binding[4]),generation=binding[5],
                        local_answer_until_ms=int(self.incoming[1]*1000))
        return None

    def _write(self,records):
        self.store.write(records)
        self.records = records

    def observe(self,host,group,body):
        if not self.config or not host.ready or not host.party_context:
            return
        guild,name,leader,target = self.config
        p = host.party_context
        if p.name==target and body[:2]==b'\xc8\x19' and self.incoming is None:
            binding = self._binding(host,group)
            if body!=struct.pack('<BBHI',200,25,binding[4],binding[3][0])+name.encode()+b'\0':
                return
            ticket = self.incoming = (binding,monotonic()+30)
            async def expire():
                while self.incoming is ticket:
                    remaining = ticket[1]-monotonic()
                    if remaining<=0:
                        self.offer = None
                        group.publish(host)
                        return
                    await asyncio.sleep(remaining)
            host.task(expire())
            group.publish(host)
        elif p.name==leader and len(body)==3 and body[:2]==b'\xc8\x15' and self.records:
            r = self.records[-1]
            if (r['action']=='invite' and r['reply'] is None and r['target']==target
                    and (r['epoch'],r['entry'],r['slot'])==(host.epoch,host.entry_generation,p.owner[1])):
                self._write(self.records[:-1]+[dict(r,reply=body[2])])
                group.publish(host)

    def peer_changed(self,host,group,entity):
        if not self.config or entity.get('name') not in self.config[2:]:
            return
        self.offer = None
        if self.incoming:
            self.incoming = (self.incoming[0],0)
        group.publish(host)

    async def action(self,host,group,obj):
        async with host.request_lock:
            require(type(obj) is dict and set(obj)=={'view','token'} and type(obj['view']) is dict)
            v,token = obj['view'],obj['token']
            require(v.get('status') in ('invite','decline') and v==self.view(host,group)
                    and all(_integer(v.get(k)) for k in ('epoch','entry_generation','revision','generation'))
                    and (v['status']!='decline' or _integer(v.get('local_answer_until_ms'))))
            binding = self._binding(host,group)
            if token is None:
                token = secrets.token_hex(16)
                self.offer = (v,binding,token,monotonic()+30)
                return dict(token=token)
            offer,self.offer = self.offer,None
            require(offer and offer[:3]==(v,binding,token) and monotonic()<offer[3])
            prefix = b'\xc8\x19' if v['status']=='invite' else b'\xc8\x1a\0'
            request = prefix+struct.pack('<HI',binding[4],binding[3][0])
            def guard():
                try:
                    require(monotonic()<offer[3] and self.view(host,group)==v
                            and self._binding(host,group)==binding)
                    self._write(self.records+[dict(epoch=host.epoch,entry=host.entry_generation,
                        slot=host.party_context.owner[1],guild=self.config[0],name=v['name'],
                        leader=v['leader'],target=v['target'],action=v['status'],token=token,reply=None)])
                    self.clear()
                    self.sending = token
                    group.publish(host)
                    return True
                except (OSError,ValueError,TypeError,KeyError,AttributeError):
                    return False
            try:
                await asyncio.wait_for(host.client.send_guarded(request,guard),3)
            except (OSError,ProtocolError,TimeoutError) as exc:
                raise ValueError('邀请结果未核实，勿重复发送。') from exc
            else:
                if self.sending==token:
                    self.drained = token
            finally:
                if self.sending==token:
                    self.sending = None
                    group.publish(host)
            return dict(status='sent_unconfirmed')
