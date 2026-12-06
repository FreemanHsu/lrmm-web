"""Pure evidence window for one ordinary 806 at the audited fixed 100 GP.

T091/T092 establish the ordinary non-stacking item; T090 observed base100 /
tax100. This is neither a general shop price calculation nor a transaction ACK.
The caller must provide a complete 68-based pocket, serialize economic actions,
and guard the same client/world/epoch. Only parsed 85 and BE events belong here;
new-epoch snapshots must never complete an old operation. No world/transport writes.
"""
import copy
import re


_BOUNDS = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
           'option_level': 255, 'duration': 4294967295, 'synergy': 255,
           'synergy_level': 255}
_STABLE = ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level')
_ORDINARY = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def _pocket(value):
    """Validate a sparse complete pocket without normalizing key aliases."""
    if not isinstance(value, dict):
        raise ValueError('Invalid purchase pocket')
    for key, record in value.items():
        if (type(key) is not str or not isinstance(record, dict)
                or set(record) != set(_BOUNDS)
                or any(not _integer(record[field], 0, bound)
                       for field, bound in _BOUNDS.items())
                or key != str(record['slot'])):
            raise ValueError('Invalid purchase pocket record')
    return value


def _ordinary(record):
    return (record['item'] == 806 and record['count'] == 1
            and all(record[field] == 0 for field in _ORDINARY))


class BuyOne806:
    """Confirm only the two post-send observations for the fixed purchase.

    Wire packets carry no request ID. This is an isolated operation's observed
    postcondition, not proof of transaction identity or durable SQL serials.
    Every terminal state is latched even against late malformed observations.
    """

    def __init__(self, request_id, pocket, gold, rx_seq):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid purchase request ID')
        _pocket(pocket)
        if len(pocket) >= 80:
            raise ValueError('Purchase requires an empty pocket slot')
        if any(record['item'] == 806 and not _ordinary(record)
               for record in pocket.values()):
            raise ValueError('Invalid existing ordinary 806')
        if not _integer(gold, 100, 4294967295):
            raise ValueError('Invalid purchase gold baseline')
        if not _integer(rx_seq, 0):
            raise ValueError('Invalid purchase sequence barrier')
        self._request_id = copy.deepcopy(request_id)
        self._before = copy.deepcopy(pocket)
        self._gold_before = gold
        self._barrier = rx_seq
        self._state = 'pending'
        self._inventory_observed = False
        self._gold_observed = False
        self._gold_received = False
        self._slot = None

    def public(self):
        return copy.deepcopy({
            'kind': 'shop_buy_one', 'request_id': self._request_id,
            'item': 806, 'quantity': 1, 'total_price': 100,
            'gold_before': self._gold_before,
            'expected_gold_after': self._gold_before - 100,
            'inventory_observed': self._inventory_observed,
            'gold_observed': self._gold_observed,
            'gold_received': self._gold_received,
            'slot': self._slot, 'status': self._state})

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError('Invalid purchase receive sequence')
        return seq > self._barrier

    def _result(self):
        if self._inventory_observed and self._gold_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_inventory(self, pocket, slot, seq):
        """Observe the full current pocket after applying one parsed 85."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        _pocket(pocket)
        if not _integer(slot, 0, 79):
            raise ValueError('Invalid purchase update slot')
        # Old duration can elapse naturally; all other old record fields stay.
        if any(key not in pocket or any(pocket[key][field] != record[field]
                                       for field in _STABLE)
               for key, record in self._before.items()):
            return self.finish('conflict')
        added = set(pocket) - set(self._before)
        if len(added) > 1:
            return self.finish('conflict')
        if not added:
            return self.finish('conflict') if self._inventory_observed else None
        key = next(iter(added))
        record = pocket[key]
        if (not _ordinary(record)
                or self._inventory_observed and record['slot'] != self._slot):
            return self.finish('conflict')
        # A new record elsewhere in a supplied snapshot is not this 85's proof.
        if record['slot'] == slot:
            self._inventory_observed = True
            self._slot = slot
        return self._result()

    def observe_gold(self, value, seq):
        """Observe a parsed absolute BE, never change the actual balance."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if not _integer(value, 0, 4294967295):
            raise ValueError('Invalid purchase gold observation')
        self._gold_received = True
        if value == self._gold_before:
            # A later reversal invalidates partial debit evidence. Ordinary
            # unchanged BE before any debit is only receipt, never rejection.
            if self._gold_observed:
                return self.finish('conflict')
            return None
        if value != self._gold_before - 100:
            return self.finish('conflict')
        self._gold_observed = True
        return self._result()

    def finish(self, status):
        """Close an incomplete operation; no external success or rejection."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid purchase finish status')
        self._state = status
        return self._state
