"""Monas travel. A6 is not a receipt. One durable reservation per payment."""
import asyncio
from copy import deepcopy
from dataclasses import dataclass, replace
import hashlib
import re

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from npc import npc_request
from ordinary_pickup import strict_equal
from region_travel import _cell, _character, _contact, _integer


@dataclass(frozen=True)
class FareRoute:
    source: str
    resource: int
    npc_cell: tuple
    destination: str
    bounds: tuple
    menu: str
    layer: int = 253


# The legacy single quote and receipt are choice 5. City choices 2–4
# share its menu and fee, but have independent destinations and landings.
TRIP = FareRoute('111',281,(133,89),'057',(155,158,99,104),
                 '1c24764a9c4e3a6e621a93e515c62aa4b63868f12eb391f926cdff2f6b49ef73')
FARES = {281:TRIP,
         229:FareRoute('057',229,(162,96),'067',(88,95,178,185),
                       '4fbf50b2246f77c5f869fd37d60a40f136077b581b87beb73a1644ccab0e6b0e'),
         230:FareRoute('059',230,(91,153),'067',(88,95,178,185),
                       '82dd8f4ad63aab9191b310197cedbb7944b63530274793639e91fbaf7881c706'),
         231:FareRoute('060',231,(75,74),'067',(88,95,178,185),
                       '28d19b84aa1cfd9ae892e41f863361be1ee6cb6c7b1afc30775b97a5b0ebd662'),
         232:FareRoute('063',232,(130,64),'067',(88,95,178,185),
                       '205f1b8444586b3ac935bbcbf02df291847a533f74a8f85ef532bf183dd349b1'),
         233:FareRoute('067',233,(93,169),'057',(155,158,99,104),
                       'ef003c5fdb3bd6dad2252329f911aeeaf5f99e76ae709327f64c264046a3c7a6')}
# D025.0.2–6, in request order. Neither 6 (PK) nor 7 (field) is a fare.
TOWN_CHOICES = {229:('060','063','059'), 230:('060','063','057'),
                231:('057','063','059'), 232:('060','057','059'),
                233:('060','063','059')}
ARRIVALS = {'057':TRIP.bounds, '059':(83,86,154,162), '060':(68,70,76,83),
            '063':(123,126,65,72)}
ACTIVE = ('pending', 'transitioning')
FROZEN = ('unconfirmed', 'conflict')
INVALID = (ValueError, KeyError, TypeError, AttributeError, IndexError)


def require(condition):
    if not condition:
        raise ValueError('收费旅行条件已变化，请核对角色、位置、背包和菜单')


def route_for(resource, choice):
    require(type(resource) is int and resource in FARES and type(choice) is int)
    route = FARES[resource]
    if choice == 5:
        return route
    require(resource in TOWN_CHOICES and 2 <= choice <= 4)
    target = TOWN_CHOICES[resource][choice-2]
    return replace(route, destination=target, bounds=ARRIVALS[target])


def ring(slot):
    return dict(slot=slot, item=170, count=1, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def _record(r):
    require(type(r) is dict and set(r) == {'owner', 'before', 'operation'}
            and type(r['owner']) is list and len(r['owner']) == 3
            and _integer(r['owner'][0], 0, 2) and type(r['owner'][1]) is str
            and r['owner'][1] and _integer(r['owner'][2], 0, 255))
    before, op = r['before'], r['operation']
    require(type(before) is dict and type(op) is dict and type(before.get('resource')) is int
            and before['resource'] in FARES)
    route = route_for(before['resource'], before.get('choice'))
    extra = before['choice'] != 5
    if extra:
        require(strict_equal(op.get('choice'), before['choice']))
    # Preserve the existing 111 journal on disk. Town records also pin the
    # exact open request and the incarnation of the speaker within that entry.
    town = route is not TRIP
    if town:
        require(_integer(before.get('speaker_generation')) and type(before.get('menu_id')) is str
                and re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',before['menu_id'])
                and strict_equal(op.get('resource'),route.resource))
    require(type(before) is dict and set(before) == {
        'epoch','entry_generation','npc_key','resource','revision','choice',
        'gold','ring_slot','ring','price','destination','layer'} | ({'speaker_generation','menu_id'} if town else set())
        and type(op) is dict and set(op) == {
        'request_id','epoch','status','before_gold','after_gold','charged','landed','ring_unchanged'} | ({'resource'} if town else set()) | ({'choice'} if extra else set())
        and type(op['request_id']) is str and re.fullmatch(r'[a-zA-Z0-9_-]{1,80}', op['request_id'])
        and type(before['npc_key']) is str and re.fullmatch(r'5:(?:[0-9]|[1-5][0-9]|6[0-3])', before['npc_key'])
        and all(_integer(before[k]) for k in ('epoch','entry_generation','revision'))
        and strict_equal([before[k] for k in ('resource','choice','price','layer')], [route.resource,before['choice'],500,route.layer])
        and _integer(op['epoch']) and _integer(op['before_gold'],500,0xffffffff)
        and (op['after_gold'] is None or _integer(op['after_gold'],0,0xffffffff)))
    require(_integer(before['ring_slot'], 0, 79) and strict_equal(before['ring'], ring(before['ring_slot']))
            and _integer(before['gold'], 500, 0xffffffff) and before['price'] == 500
            and before['destination'] == route.destination
            and before['epoch'] == op['epoch'] and op['before_gold'] == before['gold']
            and op['status'] in ACTIVE + FROZEN + ('confirmed',)
            and all(type(op[k]) is bool for k in ('landed', 'charged', 'ring_unchanged')))
    if op['status'] == 'confirmed':
        require(op['landed'] and op['charged'] and op['ring_unchanged']
                and op['after_gold'] == before['gold'] - 500)
    return r


def check_page(flow, name, key, route):
    d = flow.dialog
    require(d and not flow.uncertain and flow.pending is None and d['resource'] == route.resource
            and d['revision'] == flow.revision and key == f"5:{d['npc']}"
            and d['items'][1:] == d['options'] and d['text_encoding_valid'] is True
            and d['text'] == d['items'][0]['text'] and d['text'].startswith(name+'：')
            and all(i['text_encoding_valid'] is True for i in d['items']))
    original = tuple((i['id'], i['text'][len(name)+1:] if n == 0 else i['text'])
                     for n, i in enumerate(d['items']))
    require(hashlib.sha256(repr(original).encode()).hexdigest() == route.menu)
    prior = flow.requests[d['request_id']]
    require(prior['choice'] == 1 and prior['status'] == 'received'
            and prior['resource'] == route.resource and prior['npc'] == d['npc'])


class FareSession:
    def __init__(self, path):
        self.store = AtomicJSONStore(path, _record)
        self.record = self.store.value
        self.active = None
        if self.record and self.record['operation']['status'] in ACTIVE:
            # Process loss is never permission to retry.
            self.record['operation']['status'] = 'unconfirmed'

    def check_idle(self):
        if self.store.faulted or self.record and self.record['operation']['status'] != 'confirmed':
            raise ValueError('请先核对收费旅行的扣款与落地，未确认前暂停操作')

    def prepare(self, host, choice=5):
        self.check_idle()
        identity = _character(host)
        w, flow = host.world, host.dialog_session
        require(type(flow.dialog) is dict and type(flow.dialog.get('resource')) is int
                and flow.dialog['resource'] in FARES and getattr(flow, 'fare_speaker', None) is not None)
        route = route_for(flow.dialog['resource'], choice)
        require(w['map'] == route.source and host._owner_pet_current() and 0x68 in host.seen
                and w['pets_snapshot_complete'] and w['skills_snapshot_complete'])
        key = f"5:{flow.dialog['npc']}"
        check_page(flow, identity[1], key, route)
        request, generation = flow.fare_speaker
        require(request == flow.dialog['request_id'])
        contact = _contact(host, route, key, generation)
        pocket = w['inventory']['pocket']
        slots = [s for s, v in pocket.items() if v['item'] == 170]
        require(len(slots) == 1)
        slot = int(slots[0])
        require(0 <= slot < 80 and strict_equal(pocket[str(slot)], ring(slot)))
        gold = w['player']['gold']
        require(_integer(gold, 500, 0xffffffff))
        offer = dict(epoch=host.epoch, entry_generation=host.entry_generation, npc_key=key,
                     resource=route.resource, revision=flow.revision, choice=choice, gold=gold, price=500,
                     ring_slot=slot, ring=ring(slot), destination=route.destination, layer=route.layer)
        if route is not TRIP:
            offer.update(speaker_generation=generation,menu_id=request)
        return offer, contact

    def view(self, host):
        candidate = operation = None
        if host.ready and host.world:
            if (host.dialog_session.dialog or {}).get('resource') in FARES:
                try:
                    candidate = self.prepare(host)[0]
                except INVALID:
                    pass
            if self.record:
                try:
                    if list(_character(host)) == self.record['owner']:
                        operation = deepcopy(self.record['operation'])
                except INVALID:
                    pass
        result = dict(fare_candidate=candidate, fare_operation=operation)
        if candidate and candidate['resource'] in TOWN_CHOICES:
            result['fare_alternatives'] = [
                dict(candidate, choice=i, destination=dest)
                for i,dest in enumerate(TOWN_CHOICES[candidate['resource']], 2)]
        return result

    def publish(self, host):
        host.emit('fare_state', **self.view(host))

    def update(self, host, status, **changes):
        if not self.active:
            return
        op = self.record['operation']
        op.update(status=status, **changes)
        try:
            self.store.write(self.record)
        except (ValueError, OSError):
            op['status'] = 'unconfirmed'
        if op['status'] not in ACTIVE:
            self.active = None
        if host.ready:
            self.publish(host)

    def phase(self, host, phase):
        if self.active and phase != 'online' and not (
                phase == 'transitioning' and self.record['operation']['status'] == 'transitioning'):
            self.update(host, 'unconfirmed')

    def transition(self, host, packet):
        if self.active:
            status = self.record['operation']['status']
            valid = self.active[0] is host.client and self.active[2] is host.client.zone
            leave = packet == b'\xb0'
            handoff = len(packet) == 13 and packet[:2] == b'\xb1\x01'
            if valid and (leave or handoff) and self.active[1] is host.world and status == 'pending':
                self.await_handoff = leave
                self.update(host, 'transitioning')
            elif (valid and handoff and status == 'transitioning' and self.await_handoff
                    and host.world is None and host.phase == 'transitioning'
                    and host.epoch == self.record['before']['epoch'] + 1
                    and (host.transition or {}).get('previous_epoch') == host.epoch - 1
                    and host.transition.get('from_map') == FARES[self.record['before']['resource']].source):
                # Crossing server boundaries adds one B1 after B0 on the old socket.
                self.await_handoff = False
            else:
                self.update(host, 'conflict')

    def balance(self, host, gold):
        if not self.active:
            return
        op = self.record['operation']
        charged = gold == op['before_gold'] - 500
        self.update(host, op['status'] if charged else 'conflict', after_gold=gold, charged=charged)

    def arrived(self, host):
        if not self.active:
            return
        b = self.record['before']
        route = route_for(b['resource'], b['choice'])
        try:
            t = host.transition
            require(self.record['operation']['status'] == 'transitioning'
                    and self.active[0] is host.client and self.active[1] is not host.world
                    and list(_character(host)) == self.record['owner']
                    and host.epoch == b['epoch'] + 1 and host.entry_generation == b['entry_generation'] + 1
                    and strict_equal(t['previous_epoch'], b['epoch']) and strict_equal(t['epoch'], host.epoch)
                    and t['from_map'] == route.source and t['to_map'] == host.world['map'] == route.destination
                    and _cell(t['cell']) and strict_equal(t['cell'], host.world['player']['cell']))
            x, y = t['cell']
            gold = host.world['player']['gold']
            require(_integer(gold,0,0xffffffff))
            xmin,xmax,ymin,ymax = route.bounds
            landed = xmin <= x <= xmax and ymin <= y <= ymax
            charged = gold == b['gold'] - 500
            unchanged = strict_equal(host.world['inventory'], self.active[3])
            self.update(host, 'confirmed' if landed and charged and unchanged else 'conflict',
                        after_gold=gold, landed=landed, charged=charged, ring_unchanged=unchanged)
        except INVALID:
            self.update(host, 'conflict')

    async def submit(self, host, obj):
        async with host.request_lock:
            require(type(obj) is dict and set(obj) == {'request_id', 'epoch', 'expected'}
                    and _integer(obj['epoch']) and obj['epoch'] == host.epoch)
            rid = obj['request_id']
            require(type(rid) is str and re.fullmatch(r'[a-zA-Z0-9_-]{1,80}', rid))
            if self.record and self.record['operation']['request_id'] == rid:
                require(strict_equal(obj['expected'], self.record['before'])
                        and list(_character(host)) == self.record['owner'])
                return deepcopy(self.record['operation'])
            host.check_skill_idle()
            host.check_shop_idle()
            try:
                require(type(obj['expected']) is dict)
                offer, contact = self.prepare(host, obj['expected']['choice'])
            except INVALID as exc:
                raise ValueError('当前传送预览已失效，未发出收费请求') from exc
            require(strict_equal(offer, obj['expected']))
            owner = list(_character(host))
            inv = deepcopy(host.world['inventory'])
            flow, client, world = host.dialog_session, host.client, host.world
            require(rid not in flow.requests)
            npc = flow.dialog['npc']
            menu = deepcopy(flow.dialog)
            op = dict(request_id=rid, epoch=host.epoch, status='pending', before_gold=offer['gold'],
                      after_gold=None, landed=False, charged=False, ring_unchanged=False)
            if offer['resource'] != TRIP.resource:
                op['resource'] = offer['resource']
            if offer['choice'] != 5:
                op['choice'] = offer['choice']
            record = dict(owner=owner, before=offer, operation=op)

            def guard():
                try:
                    host.check_skill_idle()
                    host.check_shop_idle()
                    current, stamp = self.prepare(host, offer['choice'])
                    require(host.client is client and host.world is world and host.dialog_session is flow
                            and stamp == contact and strict_equal(offer, current)
                            and strict_equal(world['inventory'], inv) and strict_equal(flow.dialog, menu))
                    self.store.write(record)
                    self.record = record
                    self.active = (client, world, client.zone, inv)
                    return True
                except (OSError, *INVALID):
                    return False

            try:
                await asyncio.wait_for(client.send_guarded(npc_request(npc, offer['choice']), guard), 3)
            except (ProtocolError, OSError, TimeoutError, asyncio.CancelledError) as exc:
                if self.record is not record:
                    if isinstance(exc, asyncio.CancelledError):
                        raise
                    raise ValueError('传送未提交，请重新核对对话和余额') from exc
                self.update(host, 'unconfirmed')
                if isinstance(exc, asyncio.CancelledError):
                    raise
            require(self.record is record)
            if self.active:
                if host.dialog_session is flow:
                    flow.close()
                    host.publish_dialog()
                async def expire():
                    await asyncio.sleep(15)
                    if self.record is record and self.active:
                        self.update(host, 'unconfirmed')
                host.task(expire())
            return deepcopy(op)
