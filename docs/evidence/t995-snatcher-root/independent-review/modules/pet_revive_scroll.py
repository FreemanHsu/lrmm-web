"""Bounded ordinary-8115 revival codec and observation, without sending.

T348: C3 mode1 revives one pocket pet, emits A4, then consumes one scroll.
No NPC, fee calculation, optimistic assets, retry, refund or save guarantee.
The adapter owns complete snapshots, owner attribution, connection/entry,
shared economic locking, request deduplication and uncertain-result recovery.
"""
import copy

from equipment import equipment_event
from gameplay import inventory_delta, inventory_entry
from pet_revive_intent import _equal, _integer, _request_id, _snapshot
from shop import gold_update


_BOUNDS = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
           'option_level': 255, 'duration': 0xffffffff, 'synergy': 255,
           'synergy_level': 255}
_ZERO = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def revive_scroll_request(item_slot, pocket_slot):
    """C3 01 pocket-slot:u8 item-slot:u8; encoding is not sending approval."""
    _integer(item_slot, 79, 'scroll item slot')
    _integer(pocket_slot, 19, 'scroll pocket slot')
    return bytes((0xc3, 1, pocket_slot, item_slot))


def _inventory(value):
    if type(value) is not dict or set(value) != {'pocket', 'equipment'}:
        raise ValueError('Invalid revive scroll inventory')
    for name, maximum in (('pocket', 79), ('equipment', 14)):
        rows = value[name]
        if type(rows) is not dict:
            raise ValueError('Invalid revive scroll inventory container')
        for key, row in rows.items():
            if (type(key) is not str or type(row) is not dict
                    or set(row) != set(_BOUNDS)):
                raise ValueError('Invalid revive scroll inventory record')
            for field, bound in _BOUNDS.items():
                _integer(row[field], maximum if field == 'slot' else bound, field)
            if key != str(row['slot']):
                raise ValueError('Invalid revive scroll inventory slot key')


def _put(inventory, container, slot, item):
    if item is None:
        inventory[container].pop(str(slot), None)
    else:
        inventory[container][str(slot)] = item


class PetReviveScrollIntent:
    """A4 followed by source 85 is the sole success path; terminals latch.

    Feed every actual owner lifecycle/inventory/gold packet with its real
    before/after states. Old epochs/sequences are ignored before parsing.
    Fresh malformed data raises atomically; the adapter must then recover.
    Equal-value BE/85 events are observations, never replacement proof.
    """

    def __init__(self, request_id, item_slot, pocket_slot, lifecycle, *,
                 expected_item, expected_source, inventory, gold, sequence):
        _request_id(request_id)
        payload = revive_scroll_request(item_slot, pocket_slot)
        _integer(gold, 0xffffffff, 'scroll gold baseline')
        _integer(sequence, 2 ** 53 - 1, 'scroll receive floor')
        _inventory(inventory)
        item = inventory['pocket'].get(str(item_slot))
        if (item is None or not _equal(item, expected_item)
                or item['item'] != 8115 or not 1 <= item['count'] <= 999
                or any(item[field] != 0 for field in _ZERO)):
            raise ValueError('Revive scroll requires complete ordinary 8115 source')
        initial = _snapshot(lifecycle)
        _integer(initial['epoch'], 2 ** 53 - 1, 'scroll epoch')
        key = f'1:{pocket_slot}'
        source = initial['records'].get(key)
        if (source is None or initial['retired']
                or not _equal(source, expected_source)):
            raise ValueError('Revive scroll pet source changed or unavailable')
        projection = source['projection']
        view = projection['view']
        if (view['storage'] != 1 or view['slot'] != pocket_slot
                or type(view['variant']) is not int or view['variant'] != 1
                or projection['stats_current'] is not True):
            raise ValueError('Revive scroll requires current complete variant1 pet')
        _integer(view['equipment_slots'], 3, 'scroll pet equipment slots')
        if initial['last_sequence'] is None or sequence < initial['last_sequence']:
            raise ValueError('Revive scroll receive floor conflict')
        self._payload = payload
        self._public = dict(kind='pet_revive_scroll', request_id=request_id,
                            epoch=initial['epoch'], item_slot=item_slot,
                            pocket_slot=pocket_slot, source_generation=source['generation'],
                            item_count_before=item['count'], gold_before=gold)
        self._source_key, self._source = key, source
        self._last, self._sequence, self._gold = initial, sequence, gold
        self._inventory = copy.deepcopy(inventory)
        self._expected_inventory = copy.deepcopy(inventory)
        if item['count'] == 1:
            del self._expected_inventory['pocket'][str(item_slot)]
        else:
            self._expected_inventory['pocket'][str(item_slot)]['count'] -= 1
        self._revived, self._state = False, None

    @property
    def payload(self):
        return self._payload

    def public(self):
        return copy.deepcopy(self._public)

    def observe(self, body, before, after, epoch, sequence, *, inventory_before,
                inventory_after, gold_before, gold_after):
        if self._state is not None:
            return self._state
        _integer(epoch, 2 ** 53 - 1, 'scroll epoch')
        _integer(sequence, 2 ** 53 - 1, 'scroll sequence')
        if epoch != self._public['epoch'] or sequence <= self._sequence:
            return None
        _integer(gold_before, 0xffffffff, 'scroll gold before')
        _integer(gold_after, 0xffffffff, 'scroll gold after')
        _inventory(inventory_before)
        _inventory(inventory_after)
        pre, post = _snapshot(before), _snapshot(after)
        if (pre['epoch'] != epoch or post['epoch'] != epoch
                or pre['last_sequence'] is None or pre['last_sequence'] >= sequence
                or pre['revision'] < self._last['revision']
                or pre['last_sequence'] < self._last['last_sequence']
                or ((pre['last_sequence'] == self._last['last_sequence'])
                    != (pre['revision'] == self._last['revision']))):
            raise ValueError('Invalid revive scroll lifecycle context')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid revive scroll observation packet')
        body = bytes(body)
        opcode = body[0]
        inventory_next = copy.deepcopy(inventory_before)
        slot = None
        if opcode == 0x85:
            slot, item = inventory_delta(body)
            _put(inventory_next, 'pocket', slot, item)
        elif opcode == 0x68:
            inventory_next = inventory_entry(body)
        elif opcode in (0x8a, 0x8b):
            event = equipment_event(body)  # Owner attribution belongs to caller.
            _put(inventory_next, 'equipment', event['slot'], event['item'])
        elif opcode == 0xbe:
            if gold_update(body) != gold_after:
                raise ValueError('Revive scroll BE does not match applied balance')
        else:
            replay = copy.copy(before)
            replay.apply(body, epoch, sequence)
            if replay.snapshot() != post:
                raise ValueError('Revive scroll packet does not match lifecycle transition')
        if opcode in (0x85, 0x68, 0x8a, 0x8b, 0xbe) and pre != post:
            raise ValueError('Revive scroll asset packet changed lifecycle')
        if not _equal(inventory_next, inventory_after):
            raise ValueError('Revive scroll packet does not match inventory transition')

        result, revived = None, self._revived
        source = post['records'].get(self._source_key)
        if (pre != self._last or pre['records'].get(self._source_key) != self._source
                or not _equal(inventory_before, self._inventory)
                or gold_before != self._gold or gold_after != gold_before):
            result = 'conflict'
        elif opcode == 0xa4:
            if body[1] != self._public['pocket_slot'] or revived:
                result = 'conflict'
            else:
                revived = True
        elif source != self._source:
            result = 'conflict'
        elif opcode == 0x85 and slot == self._public['item_slot']:
            if _equal(inventory_after, self._expected_inventory):
                mode = 0 if self._public['item_count_before'] == 1 else 1
                result = ('confirmed' if revived and body[2] == mode
                          else 'conflict')
            elif not _equal(inventory_after, self._inventory):
                result = 'conflict'
        elif not _equal(inventory_after, self._inventory):
            result = 'conflict'
        elif opcode == 0x68:
            result = 'unconfirmed'  # Snapshot/recovery is never a receipt.
        self._last, self._sequence = post, sequence
        self._inventory, self._gold = copy.deepcopy(inventory_after), gold_after
        self._source, self._revived, self._state = source, revived, result
        return result

    def finish_unconfirmed(self):
        if self._state is None:
            self._state = 'unconfirmed'
        return self._state
