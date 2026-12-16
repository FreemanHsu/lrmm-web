"""One private clerk visit. Read-only unless explicitly authorized."""
import asyncio
import os
from pathlib import Path
import re
import struct

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from guild_charter import CLERK
from guild_store_listing import contents
from guild_store_visit import ClerkVisit
from guild_delivery import Delivery, released, validate_private
from guild_store_item import StoreRoundTrip, cell, identity
from region_travel import _integer, _contact


def require(ok):
    if not ok:
        raise ValueError('请结束其他事务，在马吉利塔的兵斌附近停稳并核对会员名单。')


def listing(body):
    rows = contents(body)
    return len(rows['pets']),len(rows['items'])


def validate(r):
    require(type(r) is dict and set(r)=={'epoch','entry','slot','owner','guild','name','status','counts'}
            and _integer(r['epoch']) and _integer(r['entry']) and _integer(r['slot'],0,2)
            and _integer(r['guild'],1,65535) and type(r['name']) is str
            and re.fullmatch('[A-Za-z][A-Za-z0-9]{3,9}',r['name'])
            and type(r['owner']) is str and re.fullmatch('[A-Za-z0-9]{1,12}',r['owner'])
            and r['status'] in ('requested','received','released_request','busy')
            and (r['counts'] is None or (r['status'] in ('received','released_request')
                 and type(r['counts']) is list and len(r['counts'])==2
                 and all(_integer(n,0,20) for n in r['counts']))))
    return r


def ledger(rows):
    require(type(rows) is list and 1<=len(rows)<=128)
    for i,row in enumerate(rows):
        validate(row)
        if i:
            previous = rows[i-1]
            require(previous['status'] in ('released_request','busy') and previous['epoch']<row['epoch'])
    return rows


class GuildStore:
    """One open per login. No auto-reopen or retry."""
    def __init__(self,path):
        self.store = AtomicJSONStore(path,ledger)
        self.cycle = StoreRoundTrip(path.with_name('guild-store-item.json'))
        self.private = path.with_name('guild-delivery.json')
        self.prior = AtomicJSONStore(self.private,validate_private).value
        self.visit = ClerkVisit(self.cycle)
        self.reconciled = None
        self.rows = self.store.value or []
        self.record = self.rows[-1] if self.rows else None
        self.enabled = False
        self.waiter = None
        self.ambiguous = False

    def check_idle(self):
        self.cycle.check_idle()
        if self.visit.recipient:
            self.visit.cycle.check_idle()
        elif self.prior and not released(self.prior):
            raise ValueError('公会仓库交接待核，请保留记录并重新登录核对。')

    def recheck_sender(self,host,group,scope):
        visit = self.visit
        if not visit.recipient or visit.mode!='check' or visit.cycle.status!='waiting':
            return
        progress = visit.cycle.progress.value
        if not progress or progress['stage']!='settled':
            return
        current,revision,rows,_ = self._capture(host,group)
        require(current==scope)
        visit.cycle.release_sender(visit.key(current,rows),group.login_epoch(host),host.world)
        self.reconciled = current,revision

    def configure_delivery(self,mode,recipient,directory):
        """Only a local launch can select this independent, one-use operation."""
        self.cycle.check_idle()
        require(self.enabled and not self.visit.mode and mode in ('reserve','give','take','check')
                and type(recipient) is str and re.fullmatch('[A-Za-z0-9]{1,12}',recipient))
        folder = Path(directory)
        require(folder.is_absolute() and folder.resolve()==folder and folder.is_dir()
                and folder.stat().st_uid==os.getuid() and not folder.stat().st_mode & 0o077
                and folder!=self.private.parent.resolve())
        self.visit = ClerkVisit(Delivery(self.private,folder/'guild-delivery-progress.json'))
        self.visit.mode,self.visit.recipient = mode,recipient

    def _write(self,r):
        rows = self.rows+[r] if r['status']=='requested' else self.rows[:-1]+[r]
        self.store.write(rows)
        self.rows = rows
        self.record = r

    def view(self,host,group,scope):
        if (not self.enabled or not scope or scope!=group.context or not group.model or not group.rows
                or host.world['map']!='057' or group.admission.unresolved or group.transfer.unresolved
                or group.duty.pending or group.duty.store.faulted or group.invitation.config
                or not group.departure.surviving(group,scope,group.rows,host.social_allowed_names)):
            return None
        r = self.record
        if self.store.faulted:
            return dict(status='unknown')
        if not r:
            return dict(status='available')
        if scope[3:6]!=(r['owner'],r['guild'],r['name']) or scope[2].owner[1]!=r['slot']:
            return None
        if (r['epoch'],r['entry'])!=scope[:2]:
            if r['status'] not in ('released_request','busy'):
                return dict(status='unknown')
            return dict(status='available' if group.login_epoch(host)>r['epoch'] and len(self.rows)<128 else 'prior')
        if r['status']=='busy':
            return dict(status='busy')
        if r['status']=='released_request':
            return dict(status='closed',counts=r['counts'])
        return dict(status='reading' if self.waiter else 'unknown')

    def _capture(self,host,group,*,opened=False):
        s = group._scope(host)
        view = self.view(host,group,s)
        if opened:
            require(self.waiter and not self.ambiguous and view==dict(status='reading')
                    and self.record['status']=='received')
        else:
            require(view==dict(status='available') and not self.waiter)
        p = s[2]
        if self.visit.recipient:
            self.cycle.check_idle()
            require(not group.pending and not group.failed and not group.refresh_needed
                    and group.changed!=group.login_epoch(host))
            self.visit.key(s,group.rows)
        elif self.prior and not released(self.prior):
            raise ValueError('公会仓库交接尚未核对。')
        require(host._party_allowed(p) and not p.members and not p.pending() and not p.invitation
                and not p.uncertain and p.owner[1]==host.client.character['slot']
                and not host.dialog_session.dialog and not host.dialog_session.pending
                and not host.dialog_session.uncertain)
        host.check_shop_idle()
        host.charter.check_idle()
        clerks = [v for v in host.world['entities'].values() if v['kind']==5 and v.get('resource')==70]
        require(len(clerks)==1)
        npc = clerks[0]
        near = _contact(host,CLERK,npc['key'],npc['entry_generation'])
        return s,group.revision,group.rows,near

    def observe(self,host,group,body):
        if not self.waiter:
            return
        current,reply = self.waiter
        if self.visit.observe(host,group,body,current):
            return
        if body[:1]==b'\x85':
            return
        if reply.done() or self.record['status']!='requested':
            self.ambiguous = True
            return
        # A surviving player identity is insufficient after a zone replacement
        # or a revoked roster. Keep the durable preimage unresolved.
        if not current(host,group):
            reply.set_result(None)
            return
        details = None
        if (body.startswith(b'\xc8\x16\x06\x02') and 6<=len(body)<=17
                and body.find(b'\0',4)==len(body)-1):
            self._write(dict(self.record,status='busy'))
        elif body.startswith(b'\xc8\x16\0'):
            try:
                details = contents(body)
                counts = [len(details['pets']),len(details['items'])]
            except ValueError:
                counts = None
            self._write(dict(self.record,status='received',counts=counts))
        else:
            return
        reply.set_result((details,body))

    async def inspect(self,host,group,obj):
        async with host.request_lock:
            fields = {'epoch','entry_generation','revision'}
            require(type(obj) is dict and set(obj) in (fields,fields|{'action','token'})
                    and all(_integer(obj[k]) for k in fields)
                    and (obj['epoch'],obj['entry_generation'],obj['revision'])==
                        (host.epoch,host.entry_generation,group.revision))
            context = self._capture(host,group)
            s,_,rows,_ = context
            offer = None
            if 'action' in obj:
                result = self.visit.preview(host,group,context,obj['action'],obj['token'])
                if obj['token'] is None:
                    return dict(guild_store_preview=result)
                offer = result
            else:
                self.visit.offer = None
            reply = asyncio.get_running_loop().create_future()
            def current(source,roster):
                return (source is host and roster is group and self.waiter is ticket
                        and host.client is client and client.zone is zone
                        and group._scope(host)==s and group.rows==rows and group.context==s
                        and group.revision==context[1])
            ticket = (current,reply)
            client,zone = host.client,host.client.zone
            suffix = struct.pack('<I',s[2].owner[0])
            def open_once():
                require(context==self._capture(host,group))
                if offer:
                    self.visit.check(host,group,context,offer)
                self._write(dict(epoch=s[0],entry=s[1],slot=s[2].owner[1],owner=s[3],
                    guild=s[4],name=s[5],status='requested',counts=None))
                self.waiter = ticket
                self.ambiguous = False
                return True
            def same_session():
                return current(host,group) and self.record['status']=='received'
            try:
                await asyncio.wait_for(client.send_guarded(b'\xc8\x16\0'+suffix,open_once),3)
                response = await asyncio.wait_for(reply,8)
                require(response is not None and self.record['status'] in ('received','busy'))
                details,body = response
                if self.record['status']=='received':
                    try:
                        if offer:
                            def guard():
                                require(same_session() and not self.ambiguous)
                                self.visit.check(host,group,self._capture(host,group,opened=True),offer)
                                return True
                            require(details and guard())
                            deposit = offer['action'] in ('deposit','reserve','give')
                            try:
                                position = cell(body,not deposit)
                            except ValueError:
                                return dict(guild_store_result='mismatch')
                            if not deposit and position!=self.visit.location():
                                return dict(guild_store_result='mismatch')
                            if offer['action']!='reserve':
                                await self.visit.transfer(host,group,offer,body,guard)
                    finally:
                        # Close only our own lease. Never publish pre-transfer counts
                        # as a post-transfer listing, even if the item reply was lost.
                        if same_session():
                            await asyncio.wait_for(client.send_guarded(b'\xc8\x16\1'+suffix,same_session),3)
                            self._write(dict(self.record,status='released_request',
                                             counts=None if offer or self.ambiguous else self.record['counts']))
                        else:
                            raise ValueError('仓库连接已变化，请保留原记录。')
                    if offer:
                        require(current(host,group) and not self.ambiguous)
                        if offer['action']=='reserve':
                            self.visit.check(host,group,context,offer)
                            self.visit.cycle.prepare(offer['key'],offer['login'],s[0],s[1],host.world,body)
                            return dict(guild_store_result='reserved')
                        require(self.visit.cycle.status=='relogin')
                        return dict(guild_store_result='relogin')
                # The listing belongs only to this caller. Never put it in
                # the replayable event stream, state snapshots or journal.
                result = group.view(host)
                members = result.get('guild_members')
                if (details and not self.ambiguous and current(host,group)
                        and members and members['status']=='available' and result.get('guild_view')
                        and members.get('vault')==dict(status='closed',counts=self.record['counts'])):
                    if any(details.values()):
                        result['guild_store_contents'] = details
                    # Only the original holder can reconcile. Neither an old
                    # listing nor a zone handoff counts as an independent login.
                    if self.visit.recipient:
                        if self.visit.mode=='check' and self.visit.cycle.status in ('relogin','verified'):
                            key = self.visit.key(s,rows)
                            result['guild_delivery_check'] = self.visit.cycle.verify(
                                key,group.login_epoch(host),host.world,body)
                    elif s[6]==12 and self.cycle.status=='relogin':
                        key = identity(s,rows)
                        r = self.cycle.store.value
                        login = group.login_epoch(host)
                        if key==r['key'] and login>r['legs'][-1]['epoch']:
                            result['guild_store_check'] = self.cycle.verify(key,login,host.world,body)
                return result
            except (ProtocolError,TimeoutError,OSError) as exc:
                raise ValueError('未能核对公会仓库，请保留记录，勿重复操作。') from exc
            finally:
                if self.waiter is ticket:
                    self.visit.finish()
                    self.waiter = None
                    group.publish(host)
