"""One confirmed clerk visit, with a fresh exclusive listing before a transfer."""
import asyncio
from copy import deepcopy
import secrets
import struct
from time import monotonic

from guild_store_item import identity, source, expected
from ordinary_pickup import strict_equal
from player_trade import assets
from region_travel import _integer


def require(ok):
    if not ok:
        raise ValueError('本次存取条件已变化，请重新核对仓库、名单与背包。')


class ClerkVisit:
    """Trades one unit only. No authority comes from a browser-provided slot."""
    def __init__(self,cycle):
        self.cycle = cycle
        self.mode = None
        self.offer = None
        self.ticket = None
        self.done = None

    def action(self,host,group,scope):
        if (not self.mode or not scope or scope[6]!=12 or group.pending or group.failed
                or group.refresh_needed or group.changed==group.login_epoch(host)
                or (self.cycle.status,self.mode) not in (('unused','deposit'),('stored','withdraw'))):
            return None
        try:
            key = identity(scope,group.rows)
            current = assets(host.world)
            if self.mode=='deposit':
                source(current)
            else:
                r = self.cycle.store.value
                require(strict_equal(key,r['key']) and strict_equal(current,expected(r,True))
                        and group.login_epoch(host)>=r['legs'][0]['verified'])
            return self.mode
        except (KeyError,ValueError,TypeError):
            return None

    def preview(self,host,group,context,action,token):
        offer,self.offer = self.offer,None
        scope,_,rows,_ = context
        require(type(action) is str and action==self.action(host,group,scope))
        current = assets(host.world)
        key = identity(scope,rows)
        if token is None:
            stack = source(current) if action=='deposit' else source(self.cycle.store.value['before'])
            bound = dict(token=secrets.token_hex(16),action=action,key=key,
                         before=deepcopy(current),expires=monotonic()+30,context=context,
                         actor=scope[2].owner[0],login=group.login_epoch(host))
            self.offer = bound
            return dict(token=bound['token'],action=action,slot=stack['slot'],
                        count=current['inventory']['pocket'][str(stack['slot'])]['count'])
        require(type(token) is str and offer and offer['token']==token)
        self.check(host,group,context,offer)
        return offer

    def check(self,host,group,context,offer):
        scope,_,rows,_ = context
        require(monotonic()<=offer['expires'] and context==offer['context']
                and self.action(host,group,scope)==offer['action']
                and strict_equal(identity(scope,rows),offer['key'])
                and strict_equal(assets(host.world),offer['before'])
                and _integer(offer['actor'],1,0xffffffff) and scope[2].owner[0]==offer['actor']
                and group.login_epoch(host)==offer['login'])

    async def transfer(self,host,group,offer,listing,guard):
        """Only after the original open reply. No code path calls send twice."""
        action = offer['action']
        if action=='deposit':
            mode,slot = 2,source(offer['before'])['slot']
        else:
            mode,slot = 3,self.cycle.store.value['cell']
        payload = struct.pack('<BBBIBH',0xc8,0x16,mode,offer['actor'],slot,1)
        self.done = asyncio.get_running_loop().create_future()
        def arm():
            require(self.ticket is None and guard())
            self.ticket = self.cycle.begin(action,offer['key'],offer['login'],
                                           host.epoch,host.entry_generation,host.world,listing)
            return True
        await asyncio.wait_for(host.client.send_guarded(payload,arm),3)
        require(await asyncio.wait_for(self.done,8) and self.cycle.status=='relogin')

    def observe(self,host,group,body,current):
        if not self.ticket:
            return False
        try:
            key = identity(group._scope(host),group.rows) if current(host,group) else None
            status = self.cycle.observe(self.ticket,key,host.epoch,host.entry_generation,body,host.world)
            if status=='relogin' and not self.done.done():
                self.done.set_result(True)
        except (OSError,ValueError,TypeError,KeyError):
            if not self.done.done():
                self.done.set_result(False)
        return True

    def finish(self):
        self.cycle.interrupt()
        self.ticket = self.done = None
