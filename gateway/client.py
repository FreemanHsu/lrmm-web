"""Independent login -> manager -> zone client. Credentials/tickets stay in memory."""
import asyncio, contextlib, copy, secrets, struct, time
from pathlib import Path
from protocol import TABLE,frame,crypt,MAX_FRAME
from entry import servers,characters
from settings import account
from area_skill import area_stun_request
from area_heal_codec import area_heal_request
from area_damage_codec import area_damage_request
from skill_cast import self_heal_request,self_evasion_request,self_effect_request,fireball_request,monster_stun_request,owner_weaken_request,owner_bind_request
from pet_heal_intent import pet_heal_request
from pet_target_skill import pet_target_request

PORTS={22005:34005,21286:33286,20167:33167,20168:33168}
CLOSE_TIMEOUT_SECONDS=2
SELECTION_TEMPLATE_TIMEOUT_SECONDS=15
SELECTION_CREATION_TIMEOUT_SECONDS=15
ZONE_RECEIVE_TIMEOUT_SECONDS=90
HEARTBEAT_INTERVAL_SECONDS=30
HEARTBEAT_SEND_TIMEOUT_SECONDS=3
now=lambda:time.monotonic_ns()/1e6
class ProtocolError(Exception): pass
class LoginRejected(ProtocolError): pass
class AccountRejected(LoginRejected): pass


class Connection:
    def __init__(self,reader,writer,index,role,trace):
        self.reader,self.writer,self.mix,self.role,self.trace=reader,writer,TABLE[index*2],role,trace
        self.lock=asyncio.Lock();self.chain=None;self.envelope=b'';self.last_rx=now()
    @classmethod
    async def open(cls,port,index,role,trace):
        if port not in PORTS:raise ProtocolError('Unrecognized server endpoint')
        r,w=await asyncio.wait_for(asyncio.open_connection('127.0.0.1',PORTS[port]),5)
        return cls(r,w,index,role,trace)
    async def send(self,payload,wrapped=False,guard=None):
        async with self.lock:
            # Ownership can change while queued behind another drain. Keep
            # this synchronous check before all framing state and write work.
            if guard is not None and not guard():raise ProtocolError('Send context is no longer current')
            body=payload
            if wrapped and payload:
                prefix=b''
                if self.role=='zone':
                    fresh=secrets.token_bytes(4)
                    prefix=bytes([fresh[0],self.chain[3],self.chain[0],fresh[3]]) if self.chain else fresh
                    self.chain=prefix
                body=prefix+self.envelope+payload
            self.writer.write(frame(body,secrets.randbelow(255)+1,self.mix));await self.writer.drain()
            self.trace('send',self.role,payload[0]if payload else None,len(payload))
    async def recv(self,timeout=15,*,idle=False):
        # An online peer may be silent: its empty keepalive has no pong.
        # Once any byte arrives, the remaining header and body share one bound.
        first=await self.reader.readexactly(1) if idle else b''
        async def read():
            header=first+await self.reader.readexactly(3-len(first));size=int.from_bytes(header[:2],'little')
            if size>MAX_FRAME:raise ProtocolError('Oversized frame')
            return crypt(await self.reader.readexactly(size),header[2],self.mix)
        b=await asyncio.wait_for(read(),timeout);self.last_rx=now()
        self.trace('receive',self.role,b[0]if b else None,len(b));return b,self.last_rx
    async def close(self):
        self.writer.close()
        with contextlib.suppress(OSError):await self.writer.wait_closed()

class GameClient:
    def __init__(self,on_packet,on_phase,trace,character_name=None):
        self.on_packet,self.on_phase,self.trace=on_packet,on_phase,trace
        self.character_name=character_name;self.connections=[];self.zone=None;self.characters=[]
        self.zone_port=None;self.zone_connections=0;self.handoffs=[]
        self._self_heal_identity=None;self._self_heal_zone=None
        self._idle_ready_zone=None
        self._connecting=False;self._closed=False;self._close_wait_incomplete=False
        self.manager_login_result=None;self.on_login_status=lambda data:None
        self.character_selector=None;self._closed_event=asyncio.Event();self._selection_templates=None
        self._selection_create_wake=None;self._selection_creation=None;self._selection_refreshing=False
    async def connect(self):
        if self._connecting:raise ProtocolError('Client connection is already active')
        self._connecting=True;self._closed=False;self._close_wait_incomplete=False;self.manager_login_result=None
        self._self_heal_identity=None;self._self_heal_zone=None
        self._idle_ready_zone=None
        self._closed_event.clear()
        try:
            await self._connect()
        finally:
            self._self_heal_identity=None;self._self_heal_zone=None
            self._idle_ready_zone=None
            self._connecting=False
    async def _open(self,port,index,role):
        if self._closed:raise ProtocolError('Client connection is closed')
        c=await Connection.open(port,index,role,self.trace)
        if self._closed:
            await c.close()
            raise ProtocolError('Client connection is closed')
        self.connections.append(c)
        return c
    async def _authenticate_manager(self):
        # Private authenticated channel, shared by normal entry and read-only
        # creation discovery. UID/account bytes never enter a public result.
        version,user,password,character=account()
        self.character_name=self.character_name or character
        self.on_phase('login')
        login=await self._open(22005,100,'login')
        await login.send(b'\x0a'+struct.pack('<f',version));b,_=await login.recv()
        if b!=b'\x0b':raise LoginRejected('Version handshake rejected')
        await login.send(b'\x15'+user.ljust(21,b'\0')+password.ljust(33,b'\0'))
        b,_=await login.recv()
        if b==b'\x18':raise AccountRejected('Account login rejected')
        if not b or b[0]!=0x16:raise LoginRejected('Account login rejected')
        available=[s for s in servers(b)if s['enabled']]
        if not available:raise ProtocolError('No available game server')
        server=available[0];await login.send(bytes([0x1b,server['id']]));b,_=await login.recv()
        if len(b)!=9 or b[0]!=0x1c:raise LoginRejected('Server selection rejected')
        identity=b[1:];uid=identity[:4];await login.close()
        self.on_phase('characters')
        manager=await self._open(server['port'],29,'manager');manager.envelope=uid+b'\0'
        await manager.send(b'\0'+struct.pack('<I',0x40028f5c)+identity+user.ljust(32,b'\0'),True)
        authenticated=False
        while True:
            b,_=await manager.recv()
            if not b:continue
            if b[0]==0:
                if len(b)!=2:
                    self.on_login_status({'stage':'manager_auth','shape':'invalid','result':None})
                    raise LoginRejected('Malformed manager authentication result')
                # Original1707 and both server ends accept1/2. Result2 replaces
                # an existing login-center record; it is not auth failure.
                code=b[1];self.manager_login_result=code if code in {0,1,2,3,4,*range(101,112)} else 'unknown'
                self.on_login_status({'stage':'manager_auth','shape':'valid','result':self.manager_login_result})
                if code not in (1,2):raise LoginRejected('Manager rejected authentication')
                authenticated=True
                await manager.send(b'\x02',True)
            elif b[0]==2:
                if not authenticated:raise LoginRejected('Character list preceded manager authentication')
                self.characters=characters(b);break
        return manager,uid,user
    async def creation_templates(self):
        """Read current Manager templates/list, closing all owned channels.

        No character selection, creation, Zone connection or retry. Call only
        on a fresh client under the caller's exclusive offline-account lease.
        Server template trailing bytes are discarded by the bounded parser.
        """
        if self._connecting or self.zone is not None:
            raise ProtocolError('Client connection is already active')
        from character_creation import parse_creation_templates
        from manager_notifications import guild_mark_notice
        notices=[]
        self._connecting=True;self._closed=False;self._close_wait_incomplete=False;self.manager_login_result=None
        try:
            async with asyncio.timeout(30):
                manager,_,_=await self._authenticate_manager()
                if self._closed:raise ProtocolError('Client connection is closed')
                await manager.send(b'\x03',True,guard=lambda:not self._closed)
                while True:
                    body,_=await manager.recv()
                    if self._closed:raise ProtocolError('Client connection is closed')
                    if not body:continue
                    if body[0]==9:
                        # DB_Handle_MyGameData queues guild marks after 02.
                        # Validate the entire known notification, retain its
                        # summary, and keep waiting for the separate 03.
                        if len(notices)>=64:raise ProtocolError('Too many Manager notifications')
                        notices.append(guild_mark_notice(body))
                        continue
                    if body[0]!=3:raise ProtocolError('Unexpected creation template response')
                    templates=parse_creation_templates(body)
                    result={'characters':copy.deepcopy(self.characters),'templates':templates,
                            'manager_login_result':self.manager_login_result,'manager_notices':notices}
                    break
        finally:
            try:
                with contextlib.suppress(OSError):await self.close()
            finally:self._connecting=False
        if self._close_wait_incomplete:raise ProtocolError('Template query cleanup incomplete')
        return result
    async def selection_templates(self):
        """Read03 on the current waiting Manager; never opens another login."""
        request=self._selection_templates
        if self._closed or request is None:raise ProtocolError('No active character selection')
        return await request.get()

    def queue_selection_creation(self,intent,*,on_change,guard):
        """Queue once on this waiting Manager; the sole reader owns05/02.

        The session holds its shared request lock while constructing/queuing.
        guard is rechecked synchronously inside Connection's write lock; no
        await separates that check, begin and actual writer.write.
        """
        from manager_creation_command import ManagerCreationCommand
        if (self._closed or self._selection_create_wake is None
                or self._selection_templates is None or self._selection_templates.result is None
                or self._selection_templates.pending or self._selection_creation is not None
                or not callable(guard) or not guard()):
            raise ProtocolError('No available Manager creation context')
        snapshot=intent.public();epoch=snapshot['epoch'];selection_id=snapshot['selection_id']
        command=ManagerCreationCommand(epoch,selection_id,on_change=on_change)
        # Reserve this Manager before publishing: a callback cannot queue twice.
        self._selection_creation=(command,intent,epoch,selection_id,guard)
        try:command.queue(intent,epoch,selection_id)
        finally:self._selection_create_wake.set()
        return command

    async def _select_on_manager(self,manager):
        """One reader for selection,03 and at most one05 followed by fresh02."""
        from manager_notifications import guild_mark_notice
        from manager_template_request import ManagerTemplateRequest
        templates=ManagerTemplateRequest();self._selection_templates=templates
        self._selection_create_wake=asyncio.Event();self._selection_creation=None
        requested=asyncio.create_task(templates.wake.wait())
        creation_requested=asyncio.create_task(self._selection_create_wake.wait())
        choose=asyncio.create_task(self.character_selector(copy.deepcopy(self.characters)))
        closed=asyncio.create_task(self._closed_event.wait())
        deadline=None;receive=None;notifications=0;transferred=False;send=None

        async def send_bounded(payload,guard,timeout):
            nonlocal send
            send=asyncio.create_task(manager.send(payload,True,guard=guard))
            finished,_=await asyncio.wait((send,closed),timeout=timeout,return_when=asyncio.FIRST_COMPLETED)
            if closed in finished or self._closed:raise ProtocolError('Character selection connection closed')
            if send not in finished:raise ProtocolError('Manager command send timed out')
            send.result();send=None

        async def clear_deadline():
            nonlocal deadline
            if deadline is not None:
                deadline.cancel();await asyncio.gather(deadline,return_exceptions=True);deadline=None

        try:
            while True:
                creation=self._selection_creation
                command=creation[0] if creation is not None else None
                if command is not None and not command.active:
                    raise ProtocolError('Character creation command closed')
                if receive is None:receive=asyncio.create_task(manager.recv(90))
                waiters=[closed,receive]
                if not templates.pending and not (command and command.pending):waiters.append(choose)
                if requested is not None:waiters.append(requested)
                if creation_requested is not None:waiters.append(creation_requested)
                if deadline is not None:waiters.append(deadline)
                done,_=await asyncio.wait(waiters,return_when=asyncio.FIRST_COMPLETED)
                if closed in done or self._closed:raise ProtocolError('Character selection connection closed')
                # Queue may have happened while the sole reader was asleep.
                creation=self._selection_creation
                command=creation[0] if creation is not None else None
                if deadline is not None and deadline in done:
                    if command and command.pending:command.timeout()
                    raise ProtocolError('Manager command response timed out')
                if receive in done:
                    body,_=receive.result();receive=None
                    if body:
                        if body[0]==3:
                            templates.accept(body);await clear_deadline()
                        elif body[0] in (5,2):
                            if creation is None:raise ProtocolError('Unsolicited character creation response')
                            command,intent,epoch,selection_id,guard=creation
                            if not guard():raise ProtocolError('Character creation context changed')
                            if body[0]==5:
                                command.accept_result(body,intent,epoch,selection_id)
                                await clear_deadline()
                                if command.needs_list:
                                    await send_bounded(b'\x02',lambda:not self._closed and command.needs_list and guard(),SELECTION_CREATION_TIMEOUT_SECONDS)
                                    deadline=asyncio.create_task(asyncio.sleep(SELECTION_CREATION_TIMEOUT_SECONDS))
                            else:
                                rows=characters(body)
                                self._selection_refreshing=True
                                command.accept_list(rows,intent,epoch,selection_id)
                                await clear_deadline()
                                self.characters=copy.deepcopy(rows)
                                # Old callback owns the old future. Settle its
                                # cleanup before publishing the fresh02 lobby.
                                choose.cancel();await asyncio.gather(choose,return_exceptions=True)
                                choose=asyncio.create_task(self.character_selector(copy.deepcopy(rows)))
                                self._selection_refreshing=False
                        else:
                            if body[0]!=9:raise ProtocolError('Unexpected character selection notification')
                            guild_mark_notice(body);notifications+=1
                            if notifications>64:raise ProtocolError('Too many Manager notifications')
                if requested is not None and requested in done:
                    requested=None
                    if choose.done() or command and command.pending:raise ProtocolError('Character selection already submitted')
                    templates.sent=True
                    await send_bounded(b'\x03',lambda:not self._closed and templates.active and not choose.done(),SELECTION_TEMPLATE_TIMEOUT_SECONDS)
                    deadline=asyncio.create_task(asyncio.sleep(SELECTION_TEMPLATE_TIMEOUT_SECONDS))
                if creation_requested is not None and creation_requested in done:
                    creation_requested=None
                    if creation is None:raise ProtocolError('Missing queued character creation')
                    command,intent,epoch,selection_id,guard=creation
                    def begin_write():
                        if self._closed or choose.done() or templates.pending or not guard():return False
                        command.mark_sending(intent,epoch,selection_id)
                        return True
                    await send_bounded(command.payload,begin_write,SELECTION_CREATION_TIMEOUT_SECONDS)
                    deadline=asyncio.create_task(asyncio.sleep(SELECTION_CREATION_TIMEOUT_SECONDS))
                if choose.done() and not templates.pending and not (command and command.pending):
                    selected=choose.result()
                    if type(selected)is not dict or set(selected)!={'slot','name'} or type(selected['slot'])is not int or type(selected['name'])is not str:
                        raise ProtocolError('Invalid character selection')
                    chosen=next((a for a in self.characters if a['slot']==selected['slot'] and a['name']==selected['name']),None)
                    if chosen is None:raise LoginRejected('Selected character was not found')
                    if not 0<=chosen['slot']<=2 or not chosen['name'] or '\0' in chosen['name'] or '\ufffd' in chosen['name'] or len(chosen['name'].encode('gb18030'))>12:
                        raise ProtocolError('Invalid selected character identity')
                    self.character_name=chosen['name']
                    # Preserve partial frame ownership into the06 response loop.
                    transferred=True
                    return chosen,receive,notifications
        finally:
            templates.close()
            creation=self._selection_creation
            try:
                if creation is not None:creation[0].close()
            finally:
                self._selection_create_wake=None;self._selection_refreshing=False
                if self._selection_templates is templates:self._selection_templates=None
                tasks=[task for task in (choose,closed,requested,creation_requested,deadline,send,None if transferred else receive) if task is not None]
                for task in tasks:task.cancel()
                await asyncio.gather(*tasks,return_exceptions=True)

    async def _connect(self):
        manager,uid,user=await self._authenticate_manager()
        pending_receive=None;notifications=0
        if self.character_selector is not None:
            chosen,pending_receive,notifications=await self._select_on_manager(manager)
        else:chosen=next((a for a in self.characters if a['name']==self.character_name),None)
        try:
            if chosen is None:raise LoginRejected('Configured existing character was not found')
            self.character=chosen;slot=chosen['slot'];manager.envelope=uid+bytes([slot])
            await manager.send(bytes([6,slot])+chosen['name'].encode('gb18030').ljust(13,b'\0'),True,guard=lambda:not self._closed)
            while True:
                if pending_receive is not None:
                    b,_=await pending_receive;pending_receive=None
                else:b,_=await manager.recv()
                if self._closed:raise ProtocolError('Character selection connection closed')
                if b and b[0]==6:break
                if b and self.character_selector is not None:
                    from manager_notifications import guild_mark_notice
                    guild_mark_notice(b);notifications+=1
                    if notifications>64:raise ProtocolError('Too many Manager notifications')
        finally:
            if pending_receive is not None:
                pending_receive.cancel();await asyncio.gather(pending_receive,return_exceptions=True)
        if len(b)!=13 or b[1]!=0:raise LoginRejected('Character entry rejected')
        port=int.from_bytes(b[6:8],'little');index=b[8];ticket=b[9:13];await manager.close()
        async def enter_zone(port,index,ticket):
            self._idle_ready_zone=None
            zone=await self._open(port,index,'zone');self.zone=zone;zone.envelope=uid+bytes([slot])
            self.zone_port=port;self.zone_connections+=1
            b,_=await zone.recv()
            if b!=b'\x65':raise ProtocolError('Missing zone challenge')
            # The original client sends this localized protocol string at 0x402e89.
            await zone.send(b'\x64'+uid+ticket+bytes([slot])+user+b'\0'+bytes.fromhex('bfb5c8f1')+b'\0',True)
        self.on_phase('entering');await enter_zone(port,index,ticket)
        heartbeat=asyncio.create_task(self.heartbeat(self.zone));receive=None
        async def stop_io():
            tasks=[task for task in (receive,heartbeat) if task is not None]
            for task in tasks:task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
        try:
            while True:
                zone=self.zone
                receive=asyncio.create_task(zone.recv(ZONE_RECEIVE_TIMEOUT_SECONDS,idle=self._idle_ready_zone is zone))
                done,_=await asyncio.wait((receive,heartbeat),return_when=asyncio.FIRST_COMPLETED)
                if heartbeat in done:
                    await heartbeat
                    raise ProtocolError('Zone heartbeat stopped')
                b,received=await receive;receive=None
                if self._closed or zone is not self.zone:raise ProtocolError('Zone connection is not ready')
                if not b:continue
                if b[0]==0x66:
                    # Only this authenticated client's selected character may
                    # supply the private 98 tail. Full world readiness is the
                    # gateway's separate barrier, not implied by this packet.
                    self._self_heal_identity=uid+bytes([slot]);self._self_heal_zone=zone
                elif b[0]==0xb1:
                    self._self_heal_zone=None;self._idle_ready_zone=None
                await self.on_packet(b,received)
                if b[0]==0xb1:
                    # 0x404ee0: successful handoff carries endpoint, cipher index and ticket.
                    if len(b)!=13 or b[1]!=1:raise ProtocolError('Map transfer rejected')
                    destination=int.from_bytes(b[6:8],'little')
                    if destination not in (20167,20168):raise ProtocolError('Unrecognized map-server endpoint')
                    handoff={'from_port':self.zone_port,'to_port':destination,'received_ms':received}
                    # No heartbeat may write to the old socket during replacement.
                    await stop_io()
                    await self.zone.close()
                    await enter_zone(destination,b[8],b[9:13])
                    handoff['authenticated_ms']=now();self.handoffs.append(handoff)
                    heartbeat=asyncio.create_task(self.heartbeat(self.zone))
        finally:
            await stop_io()
    async def heartbeat(self,zone):
        while True:
            await asyncio.sleep(HEARTBEAT_INTERVAL_SECONDS)
            await asyncio.wait_for(zone.send(b'',guard=lambda:not self._closed and self.zone is zone),HEARTBEAT_SEND_TIMEOUT_SECONDS)
    async def send(self,payload):
        await self.send_guarded(payload,lambda:True)
    async def send_guarded(self,payload,guard):
        zone=self.zone
        if self._closed or zone is None:raise ProtocolError('Zone connection is not ready')
        await zone.send(payload,True,guard=lambda:not self._closed and self.zone is zone and guard())
        if payload==b'\x69' and not self._closed and self.zone is zone:self._idle_ready_zone=zone
    async def send_self_heal(self,entity_id):
        await self.send_self_heal_guarded(entity_id,lambda:True)
    async def send_self_heal_guarded(self,entity_id,guard):
        """Send fixed skill 6 to self once; the gateway owns intent policy."""
        await self._send_self_skill_guarded(entity_id,guard,self_heal_request,'Self-heal')
    async def send_self_evasion_guarded(self,entity_id,guard):
        """Send fixed skill1 to self; no caller-supplied target or skill ID."""
        await self._send_self_skill_guarded(entity_id,guard,self_evasion_request,'Self-evasion')
    async def send_self_effect_guarded(self,entity_id,skill,guard):
        """Bounded self-only family; current session policy must supply guard."""
        await self._send_self_skill_guarded(entity_id,guard,
            lambda entity,identity:self_effect_request(entity,identity,skill),'Self-effect')
    async def send_pet_heal_guarded(self,entity_id,slot,guard):
        """Fixed character skill6 to an owned active slot; private identity stays here."""
        await self._send_self_skill_guarded(entity_id,guard,
            lambda entity,identity:pet_heal_request(entity,slot,identity),'Pet-heal')
    async def send_pet_target_guarded(self,slot,monster_id,guard,skill=20):
        """Bounded owned-pet20/15/19/21 to monster; permission and slot generation are guarded."""
        await self._send_self_skill_guarded(monster_id,guard,
            lambda target,_identity:pet_target_request(slot,target,skill),'Pet-target')
    async def send_pet_positive(self,entity_id,slot,*,guard,on_write_started):
        """Fixed pet18 to owner; take private identity from this socket only."""
        from pet_positive_skill import pet_positive_request
        await self._send_self_skill_guarded(entity_id,guard,
            lambda owner,identity:pet_positive_request(slot,owner,identity),
            'Pet-positive',on_write_started=on_write_started)
    async def send_pet_positive_self(self,entity_id,slot,*,guard,on_write_started):
        """Fixed pet18 to that same active pet; identity stays in this socket."""
        from pet_positive_skill import pet_positive_self_request
        await self._send_self_skill_guarded(entity_id,guard,
            lambda owner,identity:pet_positive_self_request(slot,owner,identity),
            'Pet-positive-self',on_write_started=on_write_started)
    async def send_pet_positive_other(self,entity_id,slot,target_slot,*,guard,on_write_started):
        """Fixed18 to another active own pet; use this connection's identity."""
        from pet_positive_skill import pet_positive_other_request
        await self._send_self_skill_guarded(entity_id,guard,
            lambda owner,identity:pet_positive_other_request(slot,target_slot,owner,identity),
            'Pet-positive-other',on_write_started=on_write_started)
    async def send_owner_cleanse_guarded(self, entity_id, target_kind, guard):
        """Fixed owner25 to self/owned pet; private identity stays in socket."""
        from owner_cleanse_codec import owner_cleanse_request
        def encode(entity, identity):
            if type(identity) is not bytes or len(identity) != 5:
                raise ValueError('Invalid owner-cleanse identity type or length')
            return owner_cleanse_request(target_kind, entity,
                int.from_bytes(identity[:4], 'little'), identity[4])
        return await self._send_self_skill_guarded(entity_id, guard, encode, 'OwnerCleanse')

    async def send_owner_snatcher_guarded(self, monster_id, guard):
        from owner_snatcher_codec import owner_snatcher_request
        return await self._send_self_skill_guarded(monster_id, guard,
            lambda target, _identity: owner_snatcher_request(target), 'OwnerSnatcher')

    async def send_fireball_guarded(self,monster_id,guard):
        """Fixed8/monster only; kind4 ignores target identity, so never send ours."""
        await self._send_self_skill_guarded(monster_id,guard,
            lambda target,_identity:fireball_request(target),'Fireball')
    async def send_monster_stun_guarded(self,monster_id,guard):
        """Fixed4/monster only; private target identity is always zero."""
        await self._send_self_skill_guarded(monster_id,guard,
            lambda target,_identity:monster_stun_request(target),'Monster-stun')
    async def send_owner_weaken_guarded(self,monster_id,guard):
        """Fixed9/monster only; reuse the owned zone/write guard and zero tail."""
        await self._send_self_skill_guarded(monster_id,guard,
            lambda target,_identity:owner_weaken_request(target),'Owner-weaken')
    async def send_owner_bind_guarded(self,monster_id,guard):
        """Fixed10/monster only, existing owned zone/write guard and zero tail."""
        await self._send_self_skill_guarded(monster_id,guard,
            lambda target,_identity:owner_bind_request(target),'Owner-bind')
    async def send_area_heal_guarded(self,entity_id,kind,guard):
        """Fixed12 own center, private identity from this authenticated socket."""
        await self._send_self_skill_guarded(entity_id,guard,
            lambda entity,identity:area_heal_request(entity,kind,identity),'Area-heal')
    async def send_area_damage_guarded(self,monster_id,guard):
        """Fixed character13/monster center; server owns actual area membership."""
        await self._send_self_skill_guarded(monster_id,guard,
            lambda target,_identity:area_damage_request(target),'Area-damage')
    async def send_area_stun_guarded(self,monster_id,guard):
        """Fixed character11/monster center; no target array or private tail."""
        await self._send_self_skill_guarded(monster_id,guard,
            lambda target,_identity:area_stun_request(target),'Area-stun')
    async def send_owner_pet_positive_guarded(self,entity_id,target_slot,guard,on_write_started=None,*,skill=2,level=7):
        """Closed owner2/lv7 or owner7/lv5; private identity stays here."""
        from owner_pet_positive_intent import owner_pet_positive_request
        await self._send_self_skill_guarded(entity_id,guard,
            lambda entity,identity:owner_pet_positive_request(entity,target_slot,identity,skill=skill,level=level),
            'Owner-pet-positive',on_write_started=on_write_started)

    async def _send_self_skill_guarded(self,entity_id,guard,encode,label,*,on_write_started=None):
        zone,identity=self.zone,self._self_heal_identity
        if self._closed or zone is None or zone is not self._self_heal_zone or identity is None:
            raise ProtocolError(label+' connection is not ready')
        payload=encode(entity_id,identity)
        # Capture both before the first await: a handoff/close must never pair
        # this payload with a replacement socket or another session's identity.
        cancelled=False
        def current_write():
            if not (not self._closed and self.zone is zone and self._self_heal_zone is zone
                    and self._self_heal_identity is identity and guard()):
                return False
            # Connection invokes this under its write lock, with no await
            # before framing/write. A queued reservation is not a debit/CD.
            if on_write_started is not None:on_write_started()
            return True
        try:
            await zone.send(payload,True,guard=current_write)
        except asyncio.CancelledError:
            cancelled=True
        except Exception:
            # A transport exception may include its payload; do not expose it.
            pass
        else:
            return
        # Raise outside the handler so even __context__ holds no raw payload.
        if cancelled:raise asyncio.CancelledError()
        raise ProtocolError(label+' send failed')
    async def close(self):
        self._closed=True;self._closed_event.set();self._self_heal_identity=None;self._self_heal_zone=None;self._idle_ready_zone=None
        # Revoke every writer before awaiting any shutdown. One stalled login
        # transport must not retain the Manager/Zone connection or its account.
        failed=False
        for c in tuple(self.connections):
            try:c.writer.close()
            except Exception:failed=True
        try:
            async with asyncio.timeout(CLOSE_TIMEOUT_SECONDS):
                results=await asyncio.gather(*(c.close() for c in tuple(self.connections)),return_exceptions=True)
            failed=failed or any(isinstance(r,BaseException) for r in results)
        except TimeoutError:
            self._close_wait_incomplete=True
            return
        except asyncio.CancelledError:
            self._close_wait_incomplete=True
            raise
        if failed:
            self._close_wait_incomplete=True
            raise OSError('Owned connection cleanup failed')
