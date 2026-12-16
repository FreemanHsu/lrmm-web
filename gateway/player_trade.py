"""1707 two-player exchange: public offers and exact local reconciliation only."""
from copy import deepcopy
import re
import struct

from entry import Reader
from gameplay import item_record, inventory_delta
from ordinary_pickup import strict_equal
from pet_revive_scroll import _inventory
from shop import gold_update


# Pinned S_Data.s_item ordinary subset. Restrict bit 2 set means NOT tradable.
# See docs/evidence/client-phase-7/trade.md. Never infer this from shop prices.
ITEM_LIMITS = {**dict.fromkeys((311, 319, 4370, 8127, 8143, 8144, 8205, 9391), 999),
               **dict.fromkeys((189, 806, 5904, 5905, 5917), 1)}
MAX_OFFER = 1000  # Local small-GP test scope.
MAX_BALANCE = 4_200_000_000
ATTRS = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')
NOTICES = {0: 'outgoing', 1: 'open', 3: 'incoming', 4: 'both_ready',
           5: 'rejected', 7: 'cancelled', 8: 'rejected', 9: 'settled', 10: 'rejected'}
STATIC = {'accept': b'\xa9\x01', 'reject': b'\xa9\x00', 'ready': b'\xad',
          'confirm': b'\xae', 'cancel': b'\xaf'}
TERMINALS = {'idle', 'rejected', 'cancel_sent', 'reject_sent', 'cancelled', 'confirmed'}


class FullPocket(ValueError):
    """The recipient has no free slot. Never expose their inventory to the peer."""
    def __init__(self):
        super().__init__('背包已满，请取消交易后整理')


def require(condition, message='交易资料已变更，请重新核对'):
    if not condition:
        raise ValueError(message)


def number(n, maximum=2**53-1, minimum=0):
    return type(n) is int and minimum <= n <= maximum


def plain(item):
    return (type(item) is dict and set(item) == {'item', 'count', *ATTRS}
            and number(item['item'], 65535, 1)
            and number(item['count'], ITEM_LIMITS.get(item['item'], 0), 1)
            and all(number(item[k], 0) for k in ATTRS))


def public_item(item):
    return {k: v for k, v in item.items() if k != 'slot'}


def parse_trade(body):
    """AA status references the peer. AC references the player making this offer."""
    require(type(body) is bytes and len(body) >= 4)
    r = Reader(body)
    op, mode, actor = r.u8(), r.u8(), r.u16()
    require(actor < 1024)
    if op == 0xaa and mode in NOTICES:
        result = (NOTICES[mode], actor, mode)
    elif op == 0xac and mode == 0:
        item = item_record(r)
        require(plain(item), '该物品未开放交易')
        result = ('item', actor, item)
    elif op == 0xac and mode == 2:
        amount = r.u32()
        require(number(amount, MAX_OFFER, 1), '金币超出本次交易范围')
        result = ('gold', actor, amount)
    else:
        raise ValueError('未支持的交易通知')
    r.finish()
    return result


def peer_binding(e):
    require(type(e) is dict and e.get('kind') == 3 and number(e.get('id'), 1023)
            and e.get('key') == '3:' + str(e['id'])
            and type(e.get('name')) is str and e['name']
            and number(e.get('entry_generation'), minimum=1))
    return {k: e[k] for k in ('key', 'name', 'entry_generation')}


def validate_request(obj, epoch, entry, revision):
    require(type(obj) is dict and type(obj.get('action')) is str)
    action = obj['action']
    extra = {'gold': {'gold', 'expected_gold'}, 'item': {'slot', 'count', 'expected_item'},
             'ready': {'expected'}, 'confirm': {'expected'}}
    require(action in STATIC or action in ('invite', 'item', 'gold'))
    require(set(obj) == {'action', 'request_id', 'epoch', 'entry_generation', 'revision', 'peer'}
            | extra.get(action, set()))
    require(type(obj['request_id']) is str and re.fullmatch('[a-zA-Z0-9_-]{1,80}', obj['request_id']))
    require(strict_equal([obj['epoch'], obj['entry_generation'], obj['revision']], [epoch, entry, revision]))
    require(type(obj['peer']) is dict and type(obj['peer'].get('key')) is str)


def assets(world):
    inventory, gold = world['inventory'], world['player']['gold']
    _inventory(inventory)
    require(number(gold, MAX_BALANCE))
    return {'inventory': inventory, 'gold': gold}


def empty_offer():
    return {'items': [], 'gold': 0}


class Trade:
    """One exchange. A changed price after local AD requires a fresh exchange."""
    def __init__(self, peer=None):
        self.peer = deepcopy(peer)
        self.status = 'idle'
        self.reason = ''
        self.mine, self.theirs = empty_offer(), empty_offer()
        self.request_id = self.pending = self.slot = self.before = None
        self.settlement = None

    @property
    def locked(self):
        return self.status not in TERMINALS

    def allowed(self):
        if not self.locked:
            return ['invite']
        result = {'incoming': ['accept', 'reject'], 'outgoing': ['cancel'],
                  'accepting': ['cancel'], 'offering': ['cancel'], 'ready': ['cancel'],
                  'both_ready': ['confirm', 'cancel'], 'requesting': ['cancel']}
        if self.status == 'open':
            actions = ['cancel']
            if not self.mine['items']:
                actions.append('item')
            if self.mine['gold'] < MAX_OFFER:
                actions.append('gold')
            if self.mine != empty_offer() or self.theirs != empty_offer():
                actions.append('ready')
            return actions
        if self.status == 'conflict' and not self.settlement:
            return ['cancel']
        return result.get(self.status, [])

    def payload(self, obj, world, entity, private):
        action = obj['action']
        require(action in self.allowed(), '当前交易阶段不支持这一步')
        require(strict_equal(obj['peer'], self.peer) and self.peer == peer_binding(entity))
        if action == 'invite':
            uid, slot = private
            require(number(uid, 0xffffffff, 1) and number(slot, 2))
            return struct.pack('<BHIB', 0xa8, entity['id'], uid, slot)
        if action in ('cancel', 'reject', 'accept'):
            return STATIC[action]
        require(strict_equal(assets(world), self.before), '交易期间资产变动，请取消后核对')
        if action == 'item':
            slot, count = obj['slot'], obj['count']
            require(number(slot, 79))
            row = world['inventory']['pocket'].get(str(slot))
            require(row and strict_equal(obj['expected_item'], row) and plain(public_item(row))
                    and number(count, row['count'], 1), '请选择当前背包中支持的普通物品')
            require(not self.theirs['items'] or self.theirs['items'][0]['item'] != row['item'],
                    '本次不支持双方交换同种物品')
            return struct.pack('<BBBI', 0xab, 0, slot, count)
        if action == 'gold':
            gold, value = self.before['gold'], obj['gold']
            require(strict_equal(obj['expected_gold'], gold)
                    and number(value, min(gold, MAX_OFFER), self.mine['gold'] + 1),
                    '金币报价只能增加，降低报价请取消后重开')
            return struct.pack('<BBBI', 0xab, 2, 0, value)
        require(strict_equal(obj['expected'], {'mine': self.mine, 'theirs': self.theirs}),
                '报价已变更，请重新核对双方物品和金币')
        self.check_capacity()
        return STATIC[action]

    def check_capacity(self):
        balance = self.before['gold'] - self.mine['gold'] + self.theirs['gold']
        require(0 <= balance <= MAX_BALANCE, '交易后金币将超过上限')
        if not self.theirs['items']:
            return
        incoming = self.theirs['items'][0]
        pocket = self.before['inventory']['pocket']
        if len(pocket) >= 80:
            raise FullPocket()
        same = [public_item(r) for r in pocket.values() if r['item'] == incoming['item']]
        limit = ITEM_LIMITS[incoming['item']]
        if limit > 1:
            require(all(plain(r) for r in same) and sum(r['count'] for r in same) + incoming['count'] <= limit,
                    '同种物品数量或属性不适合交易')
        require(not self.mine['items'] or self.mine['items'][0]['item'] != incoming['item'],
                '本次不支持双方交换同种物品')

    def start(self, obj):
        """Called only by the final synchronous connection guard."""
        action = obj['action']
        self.request_id = obj['request_id']
        self.status = {'invite': 'requesting', 'accept': 'accepting', 'reject': 'rejecting',
                       'item': 'offering', 'gold': 'offering', 'cancel': 'cancelling',
                       'ready': 'ready', 'confirm': 'confirming'}[action]
        self.reason = ''
        if action == 'item':
            self.slot = obj['slot']
            self.pending = ('item', dict(public_item(obj['expected_item']), count=obj['count']))
        elif action == 'gold':
            self.pending = ('gold', obj['gold'])
        elif action == 'confirm':
            self.settlement = Settlement(self)

    def receive(self, message, world):
        kind, actor, value = message
        own = world['player']['entity_id']
        other = int(self.peer['key'][2:])
        if kind in ('gold', 'item'):
            require(actor in (own, other))
            if self.status not in ('open', 'offering', 'ready'):
                raise ValueError('交易阶段已变化，禁止确认')
            if actor == own:
                require(self.status == 'offering' and self.pending == (kind, value))
                self.pending = None
                self.status = 'open'
            offer = self.mine if actor == own else self.theirs
            if kind == 'gold':
                require(value > offer['gold'])
                offer['gold'] = value
            else:
                require(not offer['items'], '本次每方限一格普通物品')
                offer['items'].append(value)
            require(self.status != 'ready', '准备后报价改变，请取消并重新交易')
            self.check_capacity()
            return
        require(actor == other)
        if kind == 'outgoing':
            require(self.status == 'requesting')
        elif kind == 'open':
            require(self.status in ('outgoing', 'accepting'))
            self.before = deepcopy(assets(world))
        elif kind == 'both_ready':
            require(self.status == 'ready')
        elif kind == 'rejected':
            if value == 5:
                require(self.status in ('requesting', 'outgoing'))
                self.reason = '对方忙或拒绝交易'
            else:
                require(self.status == 'confirming' and not self.settlement.changed)
                self.reason = '服务器拒绝结算，请检查容量、数量或余额'
        elif kind == 'cancelled':
            require(not self.settlement or not self.settlement.changed)
            self.reason = '对方已撤销交易'
        elif kind == 'settled':
            require(self.status == 'confirming' and self.settlement.complete(world),
                    '已收到交易通知，但资产未完整核对')
            kind = 'confirmed'
        else:
            raise ValueError('交易回执顺序不符')
        if self.settlement and kind in ('cancelled', 'rejected'):
            require(strict_equal(assets(world), self.before))
        self.status = kind


class Settlement:
    """Reduce actual post-AE receipts against a separate working copy."""
    def __init__(self, trade):
        self.expected = deepcopy(trade.before)
        self.slot = trade.slot
        self.outgoing = next(iter(trade.mine['items']), None)
        self.incoming = next(iter(trade.theirs['items']), None)
        self.balance = (trade.before['gold'] - trade.mine['gold'] + trade.theirs['gold']
                        if trade.mine['gold'] or trade.theirs['gold'] else None)
        self.changed = False

    def observe(self, body, world):
        if body[0] == 0xbe:
            require(gold_update(body) == self.balance)
            self.expected['gold'] = self.balance
            self.balance = None
        else:
            slot, row = inventory_delta(body)
            pocket = self.expected['inventory']['pocket']
            previous = pocket.get(str(slot))
            if slot == self.slot and self.outgoing:
                count = previous['count'] - self.outgoing['count']
                require(row == (dict(previous, count=count) if count else None))
                self.outgoing = None
            else:
                require(self.incoming is not None)
                item = dict(self.incoming, slot=slot)
                if previous:
                    require(previous == dict(item, count=previous['count']))
                    item['count'] += previous['count']
                require(row == item)
                self.incoming = None
            if row:
                pocket[str(slot)] = row
            else:
                pocket.pop(str(slot), None)
        require(strict_equal(self.expected, assets(world)))
        self.changed = True

    def complete(self, world):
        return (self.changed and self.balance is self.outgoing is self.incoming is None
                and strict_equal(assets(world), self.expected))


class LateSettlement:
    """Observe one expired AE on a disposable copy. Never finalize the live trade."""
    def __init__(self, trade, world):
        require(trade.status == 'confirming' and trade.settlement is not None)
        self._copy = deepcopy(trade)
        self._notice = None
        self.evidence = None
        self._compare(world)

    def _compare(self, world):
        settlement = self._copy.settlement
        if not strict_equal(assets(world), settlement.expected):
            self.evidence = 'conflict'
        elif settlement.changed:
            self.evidence = 'assets_only' if settlement.complete(world) else 'partial'

    def observe(self, body, world):
        if self.evidence == 'conflict':
            return
        op = body[0]
        if self._notice is not None:
            require((op not in (0xaa, 0xac, 0x85, 0xbe) or body == self._notice)
                    and strict_equal(assets(world), self._copy.settlement.expected))
        elif op in (0xaa, 0xac):
            message = parse_trade(body)
            require(message[0] in ('settled', 'cancelled', 'rejected'))
            self._copy.receive(message, world)
            self._notice = body
            self.evidence = message[0] + '_notice'
        else:
            if op in (0x85, 0xbe):
                self._copy.settlement.observe(body, world)
            self._compare(world)
