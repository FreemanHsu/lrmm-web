"""Pure approved ordinary-stack quantity transfer and plain-single occupied-slot swaps.

T102 supplies static protocol evidence, not real-server acceptance. The caller
must serialize assets, bind client/world/epoch, and pass only post-send parsed
85 events or a same-session 68. Reconnect snapshots cannot complete old intents.
"""
import copy
import re

from inventory_ops import move_request
from inventory_transfer_profiles import MAX_COUNT, ordinary_stack


_BOUNDS = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
           'option_level': 255, 'duration': 4294967295, 'synergy': 255,
           'synergy_level': 255}
_STABLE = tuple(field for field in _BOUNDS if field != 'duration')
_ZERO = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def _pocket(value):
    """Validate the complete sparse gameplay pocket, including canonical keys."""
    if not isinstance(value, dict):
        raise ValueError('Invalid transfer pocket')
    for key, record in value.items():
        if (type(key) is not str or not isinstance(record, dict)
                or set(record) != set(_BOUNDS)
                or any(type(record[field]) is not int
                       or not 0 <= record[field] <= bound
                       for field, bound in _BOUNDS.items())
                or key != str(record['slot'])):
            raise ValueError('Invalid transfer pocket record')


def plain_single(record):
    """Recognize a complete plain single-item record, without coercing input."""
    return (type(record) is dict and set(record) == set(_BOUNDS)
            and all(type(record[field]) is int
                    and 0 <= record[field] <= bound
                    for field, bound in _BOUNDS.items())
            and record['item'] >= 1 and record['count'] == 1
            and all(record[field] == 0 for field in _ZERO))


class InventoryTransfer:
    """Compare two observed slots with an exact requested quantity.

    Each selected slot may be before or after during a partial window, but may
    never regress after its changed state was seen. Both related 85s are needed
    for success or unchanged-state rejection. A full 68 supplies no 85 evidence:
    unchanged means rejected, expected after means unconfirmed, other states
    mean conflict. All terminal results latch, even against malformed late data.

    Malformed pending inputs raise ValueError without accumulating evidence;
    the transport owner must close/recover that operation, never retry it.
    """

    def __init__(self, request_id, source, target, count, pocket):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid transfer request ID')
        move_request(source, target, count)
        _pocket(pocket)
        item, target_item = pocket.get(str(source)), pocket.get(str(target))
        if (plain_single(item) and plain_single(target_item)
                and item['item'] != target_item['item'] and count == 1):
            # Different item IDs take the original 83 whole-record swap branch.
            # Same IDs can merge, and indistinguishable singles cannot prove a swap.
            mode = 'swap'
        else:
            if not ordinary_stack(item, source):
                raise ValueError('Transfer requires approved ordinary stacks or distinct plain singles')
            if target_item is None:
                if count >= item['count']:
                    raise ValueError('Split must leave a nonempty source')
                mode = 'split'
            else:
                if (not ordinary_stack(target_item, target)
                        or item['item'] != target_item['item']
                        or count > item['count']
                        or target_item['count'] + count > MAX_COUNT):
                    raise ValueError('Merge requires the same ordinary item and capacity')
                mode = 'merge'
        self._request_id, self._source, self._target = request_id, source, target
        self._count, self._mode = count, mode
        self._before = copy.deepcopy(pocket)
        self._after = copy.deepcopy(pocket)
        if mode == 'swap':
            self._after[str(source)] = {**self._before[str(target)], 'slot': source}
            self._after[str(target)] = {**self._before[str(source)], 'slot': target}
        else:
            if count == item['count']:
                del self._after[str(source)]
            else:
                self._after[str(source)]['count'] -= count
            self._after[str(target)] = {
                **(target_item if target_item is not None else item),
                'slot': target, 'count': (target_item['count'] if target_item else 0) + count}
        self._observed = set()
        self._changed = set()
        self._state = None

    @property
    def request_id(self):
        return self._request_id

    @property
    def source(self):
        return self._source

    @property
    def target(self):
        return self._target

    def public(self):
        """Return isolated request fields; observations never change this view."""
        return copy.deepcopy({
            'kind': 'transfer', 'request_id': self.request_id,
            'source_slot': self.source, 'target_slot': self.target,
            'count': self._count, 'item': self._before[str(self.source)],
            'target_item': self._before.get(str(self.target)), 'mode': self._mode})

    def observe(self, pocket, slot=None, full=False):
        """Observe current pocket after applying a parsed 85 or full 68.

        A default call (no slot, full=False) supplies no event. full=True must
        have slot=None, so a snapshot cannot accidentally count as a slot ACK.
        Unrelated duration is allowed to vary within the wire schema only.
        """
        if self._state is not None:
            return self._state
        if (type(full) is not bool
                or slot is not None and (type(slot) is not int or not 0 <= slot < 80)
                or full and slot is not None):
            raise ValueError('Invalid transfer observation metadata')
        _pocket(pocket)
        if not full and slot is None:
            return None
        selected = {str(self.source), str(self.target)}
        if set(pocket) - selected != set(self._before) - selected:
            return self.finish('conflict')
        for key in set(self._before) - selected:
            if any(pocket[key][field] != self._before[key][field] for field in _STABLE):
                return self.finish('conflict')
        changed = set()
        for key in selected:
            current = pocket.get(key)
            if current == self._after.get(key):
                changed.add(key)
            elif current != self._before.get(key) or key in self._changed:
                return self.finish('conflict')
        self._changed.update(changed)
        if full:
            if changed == selected:
                return self.finish('unconfirmed')
            if changed:
                return self.finish('conflict')
            self._state = 'rejected'
            return self._state
        if slot in (self.source, self.target):
            self._observed.add(slot)
        if self._observed == {self.source, self.target}:
            self._state = ('confirmed' if changed == selected else
                           'rejected' if not changed else 'conflict')
        return self._state

    def finish(self, status):
        """Latch uncertainty/conflict; external callers cannot force success."""
        if self._state is not None:
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid transfer finish status')
        self._state = status
        return self._state
