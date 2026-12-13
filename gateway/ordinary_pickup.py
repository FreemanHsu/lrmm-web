"""Bounded ordinary ground-item evidence; never writes authoritative state.

The three task beads use T558's ordinary maxCnt=999, type=0, duration_type=0
rows. 70 contains no option/synergy/duration fields: a newly inserted record
is learned only from 85. Existing stacks retain every non-count byte.
"""
from copy import deepcopy
import re

from core_pickup import core_pickup_request
from inventory_transfer import _pocket

DROP_FIELDS = {'id', 'kind', 'item', 'count', 'cell', 'generation'}
ATTRIBUTES = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def strict_equal(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(strict_equal(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    return a == b


def check_drop(drop):
    if type(drop) is not dict or set(drop) != DROP_FIELDS:
        raise ValueError('Invalid ordinary drop binding')
    core_pickup_request(drop['id'])
    for key, low, high in (('kind', 0, 0), ('item', 1, 65535),
                           ('count', 1, 65535), ('generation', 1, 2**63-1)):
        if type(drop[key]) is not int or not low <= drop[key] <= high:
            raise ValueError('Invalid ordinary drop field')
    if (type(drop['cell']) is not list or len(drop['cell']) != 2
            or any(type(v) is not int or not 0 <= v <= 255 for v in drop['cell'])):
        raise ValueError('Invalid ordinary drop cell')


class OrdinaryPickup:
    """One actual 85 at its server-selected slot plus matching self 87.

Terminal status never changes. Contradictory late evidence sets a separate
recovery_required flag; it cannot silently turn an old receipt into success.
The caller must stop watching asset changes once a later asset intent starts.
"""
    def __init__(self, request_id, drop, pocket, actor_id, *, sequence):
        if type(request_id) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id):
            raise ValueError('Invalid pickup request ID')
        check_drop(drop)
        _pocket(pocket)
        if type(actor_id) is not int or not 0 <= actor_id <= 8191:
            raise ValueError('Invalid pickup actor')
        if type(sequence) is not int or sequence < 0:
            raise ValueError('Invalid receive barrier')
        self.request_id = request_id
        self.drop = deepcopy(drop)
        self.actor_id, self.slot = actor_id, None
        self.before = deepcopy(pocket)
        self.after = None
        self.last_sequence = sequence
        self.status = 'pending'
        self.own_pickup_observed = False
        self.item_observed = None
        self.recovery_required = False
        self.reason = None

    def public(self):
        return deepcopy(dict(kind='pickup_item', request_id=self.request_id,
            drop=self.drop, status=self.status, slot=self.slot,
            item_observed=self.item_observed, own_pickup_observed=self.own_pickup_observed,
            recovery_required=self.recovery_required, reason=self.reason))

    def _sequence(self, sequence):
        if type(sequence) is not int or sequence < 0:
            raise ValueError('Invalid receive sequence')
        if sequence <= self.last_sequence:
            return False
        self.last_sequence = sequence
        return True

    def _conflict(self, reason):
        if self.status == 'pending':
            self.status = 'conflict'
        self.recovery_required = True
        self.reason = self.reason or reason
        return self.status

    def _result(self):
        if self.status == 'pending' and self.item_observed is not None and self.own_pickup_observed:
            self.status = 'confirmed'
        return None if self.status == 'pending' else self.status

    def observe_inventory(self, pocket, slot, *, sequence):
        _pocket(pocket)
        if type(slot) is not int or not 0 <= slot < 80:
            raise ValueError('Invalid observed pickup slot')
        if not self._sequence(sequence):
            return None
        if self.status != 'pending':
            if pocket != (self.after if self.after is not None else self.before):
                return self._conflict('late_inventory_change')
            return self.status
        if self.after is not None:
            if pocket != self.after:
                return self._conflict('inventory_changed_after_evidence')
            return self._result()
        key = str(slot)
        if pocket == self.before:
            return None
        row, previous = pocket.get(key), self.before.get(key)
        if (row is None
                or {k: v for k, v in pocket.items() if k != key}
                   != {k: v for k, v in self.before.items() if k != key}
                or row['item'] != self.drop['item']
                or previous is not None and previous['item'] != self.drop['item']
                or row['count'] != (previous['count'] if previous else 0) + self.drop['count']
                or previous is not None and any(row[k] != previous[k] for k in ATTRIBUTES)):
            return self._conflict('unexpected_inventory_delta')
        self.slot = slot
        self.item_observed, self.after = deepcopy(row), deepcopy(pocket)
        return self._result()

    def observe_pickup(self, actor_kind, actor_id, drop_id, *, sequence):
        if (any(type(v) is not int for v in (actor_kind, actor_id, drop_id))
                or not 0 <= actor_kind <= 7 or not 0 <= actor_id <= 8191
                or not 0 <= drop_id <= 255):
            raise ValueError('Invalid pickup broadcast')
        if not self._sequence(sequence) or drop_id != self.drop['id']:
            return None
        # 86 explicitly rejected our only request before either proof.
        # A different hero can then legitimately collect the same drop.
        # Keep watching for a late personal 85/87 without republishing 86.
        if self.status == 'rejected' and actor_kind == 3 and actor_id != self.actor_id:
            return None
        if actor_kind != 3 or actor_id != self.actor_id:
            return self._conflict('picked_up_by_other_actor')
        if self.status not in ('pending', 'confirmed'):
            return self._conflict('late_pickup_broadcast')
        self.own_pickup_observed = True
        return self._result()

    def observe_rejection(self, *, attributed, sequence):
        if type(attributed) is not bool:
            raise ValueError('Invalid rejection attribution')
        if not self._sequence(sequence):
            return None
        if not attributed:
            return self._conflict('unattributed_rejection')
        if self.status == 'rejected':
            return self.status
        if self.status != 'pending' or self.item_observed is not None or self.own_pickup_observed:
            return self._conflict('rejection_after_evidence')
        self.status = 'rejected'
        return self.status

    def invalidate_drop(self, *, reused=False):
        return self._conflict('drop_generation_reused') if reused else self.finish('unconfirmed', 'drop_removed_without_proof')

    def check_inventory(self, pocket):
        _pocket(pocket)
        if pocket != (self.after if self.after is not None else self.before):
            return self._conflict('inventory_continuity')
        return None

    def finish(self, status, reason=None):
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Cannot force pickup success')
        if self.status == 'pending':
            self.status = status
            self.reason = reason or status
            self.recovery_required = True
        elif status == 'conflict':
            self._conflict(reason or 'late_conflict')
        return self.status
