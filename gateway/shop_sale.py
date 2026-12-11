"""Bounded ordinary NPC sale codecs and authoritative evidence window.

T372: 9B mode1 -> 9C offer; one 9E row -> exact source 85 -> absolute BE.
No transport, optimistic assets, retry, refund, or durable-save guarantee.
The adapter owns current trusted prices/offers, NPC identity/range, owner
connection/entry, complete pet continuity, locking and request deduplication.
"""
import copy

from equipment import equipment_event
from gameplay import inventory_delta, inventory_entry
from pet_revive_intent import _equal, _integer, _request_id
from pet_revive_scroll import _inventory, _put
from shop import gold_update


_GOLD_CAP = 4200000000
_SEQUENCE_CAP = 2 ** 53 - 1
_PRICES = {5904: 550, 5905: 550, 5906: 550, 5907: 550,
           5908: 825, 5909: 825, 5910: 825, 5917: 2750}
_ZERO = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def sale_offer_request(npc):
    """Encode 9B npc 01; the NPC is a map index, not resource ID."""
    _integer(npc, 63, 'sale NPC index')
    return bytes((0x9b, npc, 1))


def sale_offer(payload):
    """Parse exact mode-one 9C; unknown sell_type remains non-permission data."""
    if not isinstance(payload, (bytes, bytearray)) or len(payload) != 5:
        raise ValueError('Invalid sale offer type or length')
    payload = bytes(payload)
    if payload[0] != 0x9c or payload[2] != 1:
        raise ValueError('Invalid sale offer opcode or mode')
    _integer(payload[1], 63, 'sale NPC index')
    return dict(npc=payload[1], mode=1, sell_type=payload[3], sell_ratio=payload[4])


def sell_one_request(npc, item_slot):
    """Encode 9E npc line_count=1 pocket_slot quantityLE16=1."""
    _integer(npc, 63, 'sale NPC index')
    _integer(item_slot, 79, 'sale item slot')
    return bytes((0x9e, npc, 1, item_slot, 1, 0))


def _offer(value):
    if type(value) is not dict or set(value) != {'npc', 'mode', 'sell_type', 'sell_ratio'}:
        raise ValueError('Invalid sale offer fields')
    for name, maximum in (('npc', 63), ('mode', 1), ('sell_type', 255), ('sell_ratio', 255)):
        _integer(value[name], maximum, 'sale ' + name)
    if value['mode'] != 1 or value['sell_type'] != 2:
        raise ValueError('Sale requires ordinary item service')


class SaleIntent:
    """Latch only source 85 followed by exact BE, on a continuous owner stream.

    Feed every actual owner inventory/gold event (including complete 68), and
    unchanged inventory/gold for other packets to check continuity. Remote
    equipment packets must not be passed as owner equipment events. Stale
    epochs/sequences are ignored before parsing. Malformed observations raise
    without any mutation; the adapter must recover, never resend the sale.
    """

    def __init__(self, request_id, epoch, item_slot, *, expected_item, inventory,
                 expected_gold, offer, base_price, sequence):
        _request_id(request_id)
        _integer(epoch, _SEQUENCE_CAP, 'sale epoch')
        _integer(sequence, _SEQUENCE_CAP, 'sale receive floor')
        _integer(expected_gold, _GOLD_CAP, 'sale gold baseline')
        _integer(base_price, 0xffffffff, 'sale trusted base price')
        _offer(offer)
        payload = sell_one_request(offer['npc'], item_slot)
        _inventory(inventory)
        item = inventory['pocket'].get(str(item_slot))
        if (item is None or not _equal(item, expected_item)
                or item['item'] not in _PRICES
                or base_price != _PRICES[item['item']]
                or item['count'] != 1
                or any(item[field] != 0 for field in _ZERO)):
            raise ValueError('Sale requires complete supported ordinary item and trusted price')
        revenue = base_price * offer['sell_ratio'] // 100
        if revenue <= 0 or expected_gold + revenue > _GOLD_CAP:
            raise ValueError('Invalid sale revenue or resulting gold')
        self._payload = payload
        self._public = dict(kind='shop_sell_one', request_id=request_id, epoch=epoch,
                            item_slot=item_slot, item=item['item'], quantity=1,
                            item_count_before=item['count'], offer=copy.deepcopy(offer),
                            base_price=base_price, revenue=revenue, gold_before=expected_gold,
                            expected_gold_after=expected_gold + revenue)
        self._inventory = copy.deepcopy(inventory)
        self._expected_inventory = copy.deepcopy(inventory)
        del self._expected_inventory['pocket'][str(item_slot)]
        self._gold, self._sequence = expected_gold, sequence
        self._inventory_observed = self._gold_received = False
        self._state = 'pending'

    @property
    def payload(self):
        return self._payload

    def public(self):
        return copy.deepcopy(dict(self._public, status=self._state,
                                  inventory_observed=self._inventory_observed,
                                  gold_received=self._gold_received))

    def observe(self, body, epoch, sequence, *, inventory_before, inventory_after,
                gold_before, gold_after):
        if self._state != 'pending':
            return self._state
        _integer(epoch, _SEQUENCE_CAP, 'sale epoch')
        _integer(sequence, _SEQUENCE_CAP, 'sale receive sequence')
        if epoch != self._public['epoch'] or sequence <= self._sequence:
            return None
        _inventory(inventory_before)
        _inventory(inventory_after)
        _integer(gold_before, 0xffffffff, 'sale gold before')
        _integer(gold_after, 0xffffffff, 'sale gold after')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid sale observation packet')
        body = bytes(body)
        opcode, slot = body[0], None
        replay = copy.deepcopy(inventory_before)
        if opcode == 0x85:
            slot, item = inventory_delta(body)
            _put(replay, 'pocket', slot, item)
        elif opcode == 0x68:
            replay = inventory_entry(body)
        elif opcode in (0x8a, 0x8b):
            event = equipment_event(body)
            _put(replay, 'equipment', event['slot'], event['item'])
        elif opcode == 0xbe and gold_update(body) != gold_after:
            raise ValueError('Sale BE does not match applied balance')
        if not _equal(replay, inventory_after):
            raise ValueError('Sale packet does not match inventory transition')
        if opcode != 0xbe and gold_before != gold_after:
            raise ValueError('Sale non-BE packet changed gold')

        result = None
        inventory_observed = self._inventory_observed
        gold_received = self._gold_received or opcode == 0xbe
        if (not _equal(inventory_before, self._inventory) or gold_before != self._gold):
            result = 'conflict'
        elif opcode == 0x68:
            result = 'unconfirmed'  # Recovery snapshots cannot supply receipts.
        elif opcode == 0x85 and slot == self._public['item_slot']:
            mode = 0  # Audited maxCnt=0 profiles require a count-one clear.
            if (_equal(inventory_after, self._expected_inventory) and body[2] == mode
                    and not inventory_observed):
                inventory_observed = True
            elif not _equal(inventory_after, self._inventory) or body[2] == 2:
                result = 'conflict'
        elif not _equal(inventory_after, self._inventory):
            result = 'conflict'
        elif opcode == 0xbe:
            if gold_after == self._public['expected_gold_after']:
                result = 'confirmed' if inventory_observed else 'conflict'
            elif gold_after != self._gold:
                result = 'conflict'

        # Commit only after all packet, shape and context checks completed.
        self._inventory = copy.deepcopy(inventory_after)
        self._gold, self._sequence = gold_after, sequence
        self._inventory_observed, self._gold_received = inventory_observed, gold_received
        if result is not None:
            self._state = result
        return result

    def finish(self, status='unconfirmed'):
        """Close uncertainty/conflict only; callers cannot manufacture success."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid sale finish status')
        self._state = status
        return status

    def finish_unconfirmed(self):
        return self.finish('unconfirmed')
