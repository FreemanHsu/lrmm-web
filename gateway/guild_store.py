"""Read one private guild store listing at the clerk and release its lock."""
import asyncio
import re
import struct

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from guild_charter import CLERK
from region_travel import _integer, _contact


def require(ok):
    if not ok:
        raise ValueError('请结束其他事务，在马吉利塔的兵斌附近停稳并核对会员名单。')


def contents(body):
    """Project only guild-visible slots, catalog IDs, base levels and counts."""
    require(type(body) is bytes and body[:3]==b'\xc8\x16\0' and 5<=len(body)<=1024)
    result = dict(pets=[], items=[])
    pets = body[3]
    require(pets<=20)
    cursor = 4
    slots = set()
    for _ in range(pets):
        require(cursor+3<len(body))
        slot, resource = struct.unpack_from('<BH',body,cursor)
        require(slot<20 and slot not in slots and resource)
        slots.add(slot)
        end = body.find(b'\0',cursor+3,cursor+3+13)
        require(end>=0 and end+6<len(body))
        # The manager's fixed name buffer is 13 bytes. Do not export aliases
        # or the three flag bytes following baselevel.
        level, = struct.unpack_from('<H',body,end+1)
        result['pets'].append(dict(slot=slot,resource=resource,level=level))
        cursor = end+6
    require(cursor<len(body))
    items = body[cursor]
    cursor+=1
    require(items<=20 and cursor+5*items==len(body))
    slots.clear()
    for slot,item,count in struct.iter_unpack('<BHH',body[cursor:]):
        require(slot<20 and slot not in slots and item and count)
        slots.add(slot)
        result['items'].append(dict(slot=slot,item=item,count=count))
    return result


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
    """Open and close only. No inventory commands, auto-reopen or retry."""
    def __init__(self,path):
        self.store = AtomicJSONStore(path,ledger)
        self.rows = self.store.value or []
        self.record = self.rows[-1] if self.rows else None
        self.enabled = False
        self.waiter = None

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

    def _capture(self,host,group):
        s = group._scope(host)
        require(self.view(host,group,s)==dict(status='available') and not self.waiter)
        p = s[2]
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
        if reply.done() or self.record['status']!='requested':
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
        reply.set_result(details)

    async def inspect(self,host,group,obj):
        async with host.request_lock:
            require(type(obj) is dict and set(obj)=={'epoch','entry_generation','revision'}
                    and all(_integer(i) for i in obj.values())
                    and (obj['epoch'],obj['entry_generation'],obj['revision'])==
                        (host.epoch,host.entry_generation,group.revision))
            context = self._capture(host,group)
            s,_,rows,_ = context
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
                self._write(dict(epoch=s[0],entry=s[1],slot=s[2].owner[1],owner=s[3],
                    guild=s[4],name=s[5],status='requested',counts=None))
                self.waiter = ticket
                return True
            def same_session():
                return current(host,group) and self.record['status']=='received'
            try:
                await asyncio.wait_for(client.send_guarded(b'\xc8\x16\0'+suffix,open_once),3)
                details = await asyncio.wait_for(reply,8)
                require(self.record['status'] in ('received','busy'))
                if self.record['status']=='received':
                    # Closing uses the same authenticated actor, never a slot from the page.
                    await asyncio.wait_for(client.send_guarded(b'\xc8\x16\1'+suffix,same_session),3)
                    self._write(dict(self.record,status='released_request'))
                # The listing belongs only to this caller. Never put it in
                # the replayable event stream, state snapshots or journal.
                result = group.view(host)
                members = result.get('guild_members')
                if (details and any(details.values()) and current(host,group)
                        and members and members['status']=='available' and result.get('guild_view')
                        and members.get('vault')==dict(status='closed',counts=self.record['counts'])):
                    result['guild_store_contents'] = details
                return result
            except (ProtocolError,TimeoutError,OSError) as exc:
                raise ValueError('未能核对公会仓库，请保留记录，勿重复操作。') from exc
            finally:
                if self.waiter is ticket:
                    self.waiter = None
                    group.publish(host)
