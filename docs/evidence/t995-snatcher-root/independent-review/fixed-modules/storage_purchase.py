"""Pure post-send purchase evidence; never create an upgraded catalog.

The owner supplies an explicitly confirmed quote and a current complete catalog's
capacity projection, isolates the connection/epoch/NPC and all economic actions,
and supplies only attributed F8/03 and applied BE increments after the send
barrier. These packets have no request ID or durable persistence acknowledgment.
"""
from copy import deepcopy
import re


_PRICES = (1000, 20000, 100000, 500000, 2500000)
_OLD_CAPACITIES = (0, 20, 30, 40, 50)


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


class StoragePurchase:
    """Latch an old-capacity success and the exact quoted debit, in either order.

    Observations return None while pending, otherwise the latched terminal status.
    Malformed inputs raise ValueError without changing evidence; the owner must
    recover. Terminal operations ignore all subsequent inputs. Sequence numbers
    are the owner's single monotonically increasing receive counter, not separate
    counters for gold and storage. Replayed/older observations supply no evidence.
    """

    def __init__(self, request_id, quote, gold, catalog, barrier):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid storage purchase request ID')
        if (not isinstance(quote, dict) or set(quote) != {'current_state', 'price'}
                or not _integer(quote['current_state'], 0, 4)
                or not _integer(quote['price'], 1, 4294967295)
                or quote['price'] != _PRICES[quote['current_state']]):
            raise ValueError('Unsupported storage purchase quote')
        state = quote['current_state']
        if (not isinstance(catalog, dict)
                or set(catalog) != {'unowned', 'pet_capacity', 'item_capacity'}
                or not _integer(catalog['unowned'], 0, 1)
                or catalog['unowned'] != int(state == 0)
                or any(not _integer(catalog[field], 0, 60)
                       or catalog[field] != _OLD_CAPACITIES[state]
                       for field in ('pet_capacity', 'item_capacity'))):
            raise ValueError('Storage purchase quote and catalog disagree')
        if not _integer(gold, quote['price'], 4294967295):
            raise ValueError('Invalid storage purchase gold baseline')
        if not _integer(barrier, 0):
            raise ValueError('Invalid storage purchase receive barrier')
        self._request_id = request_id
        self._quote, self._catalog = deepcopy(quote), deepcopy(catalog)
        self._gold_before = gold
        self._barrier = self._last_sequence = barrier
        self._state = 'pending'
        self._reply_observed = self._gold_observed = self._gold_received = False
        self._raw_result = None

    def public(self):
        return deepcopy({
            'kind': 'storage_purchase', 'request_id': self._request_id,
            'quote': self._quote, 'catalog_before': self._catalog,
            'gold_before': self._gold_before,
            'expected_gold_after': self._gold_before - self._quote['price'],
            'status': self._state, 'reply_observed': self._reply_observed,
            'gold_observed': self._gold_observed, 'gold_received': self._gold_received,
            'raw_result': self._raw_result,
            'capacity_refresh_required': self._state == 'confirmed'})

    def _new_event(self, sequence):
        if not _integer(sequence, 0):
            raise ValueError('Invalid storage purchase receive sequence')
        return sequence > self._last_sequence

    def _result(self):
        if self._reply_observed and self._gold_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_reply(self, event, sequence):
        """Accept the strict decoded F8/03 shape, including its raw mode.

        Success capacities must equal the frozen *old* capacities. Unknown byte
        modes close as unconfirmed, or conflict if any success/debit was seen.
        The strict wire codec currently rejects these modes before this layer.
        """
        if self._state != 'pending':
            return self._state
        if not self._new_event(sequence):
            return None
        if (not isinstance(event, dict) or event.get('kind') != 'purchase'
                or not _integer(event.get('action'), 3, 3)
                or not _integer(event.get('mode'), 0, 255)
                or not _integer(event.get('raw_result'), 0, 255)
                or event['raw_result'] != event['mode']):
            raise ValueError('Invalid storage purchase reply')
        mode = event['mode']
        fields = {'kind', 'action', 'mode', 'raw_result'}
        if mode == 1:
            fields |= {'pet_capacity', 'item_capacity'}
        if (set(event) != fields or mode == 1 and any(
                not _integer(event[field], 0, 60)
                for field in ('pet_capacity', 'item_capacity'))):
            raise ValueError('Invalid storage purchase reply shape')
        self._last_sequence = sequence
        self._raw_result = mode
        if mode == 1:
            if any(event[field] != self._catalog[field]
                   for field in ('pet_capacity', 'item_capacity')):
                return self.finish('conflict')
            self._reply_observed = True
            return self._result()
        self._state = ('conflict' if self._reply_observed or self._gold_observed
                       else 'rejected' if mode in (2, 3) else 'unconfirmed')
        return self._state

    def observe_gold(self, value, sequence):
        """Observe one applied absolute BE, never a recovery snapshot or delta."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(sequence):
            return None
        if not _integer(value, 0, 4294967295):
            raise ValueError('Invalid storage purchase gold observation')
        self._last_sequence = sequence
        self._gold_received = True
        if value == self._gold_before:
            return self.finish('conflict') if self._gold_observed else None
        if value != self._gold_before - self._quote['price']:
            return self.finish('conflict')
        self._gold_observed = True
        return self._result()

    def finish(self, status):
        """Close timeout/disconnect uncertainty without success, retry or refund."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid storage purchase finish status')
        self._state = status
        return self._state
