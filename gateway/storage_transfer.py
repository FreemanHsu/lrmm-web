"""Pure post-send evidence for one untimed storage transfer.

The caller owns complete before-images, item storage eligibility, the sole
pending operation, shared asset lock, NPC/character/epoch and the send barrier.
Only applied 85 / F8-05 increments belong here; catalogs, details and recovery
snapshots are not ACKs. No transport, world mutation or transaction-ID claim.
"""
import copy
import re


_BOUNDS = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
           'option_level': 255, 'duration': 4294967295, 'synergy': 255,
           'synergy_level': 255}
_REFUSALS = (2, 3, 4, 5, 10, 11)
_ZERO = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def _records(value, maximum):
    if not isinstance(value, dict):
        raise ValueError('Invalid storage transfer records')
    for key, record in value.items():
        if (type(key) is not str or not isinstance(record, dict)
                or set(record) != set(_BOUNDS)
                or any(not _integer(record[field], 1 if field in ('item', 'count') else 0,
                                    maximum if field == 'slot' else bound)
                       for field, bound in _BOUNDS.items())
                or key != str(record['slot'])):
            raise ValueError('Invalid storage transfer record')


def _stack_destination(source, destination, quantity, limit, stack_limit, direction):
    """Expected ordinary server selection; never a client-selected target.

    The caller's trusted profile must exclude special types (including type60)
    and duration behavior. Wire attributes alone cannot prove that eligibility.
    Same-ID nonordinary records are refused because the original ID-only merge
    must not be generalized into attribute-preserving special-item semantics.
    """
    related = [source] + [record for record in destination.values()
                          if record['item'] == source['item']]
    if (not _integer(stack_limit, 1, 65535)
            or any(record['count'] > stack_limit
                   or any(record[field] != 0 for field in _ZERO)
                   for record in related)):
        raise ValueError('Storage stack transfer requires ordinary bounded records')
    empty = next((slot for slot in range(limit) if str(slot) not in destination), None)
    if direction == 'withdraw' and empty is None:
        raise ValueError('Storage withdrawal requires an empty pocket slot')
    target = next((slot for slot in range(limit)
                   if str(slot) in destination
                   and destination[str(slot)]['item'] == source['item']
                   and destination[str(slot)]['count'] + quantity <= stack_limit), empty)
    if target is None:
        raise ValueError('Storage stack transfer requires destination capacity')
    previous = destination.get(str(target))
    after = copy.deepcopy(destination)
    after[str(target)] = {**source, 'slot': target,
                          'count': quantity + (previous['count'] if previous else 0)}
    return target, after


class StorageTransfer:
    """Latch exact dual-domain observed postconditions, not causal/SQL proof.

    Pending observations return None; terminal observations return the status.
    Invalid metadata/records raise ValueError atomically: the owner must recover
    without retrying. A valid unknown refusal byte closes as unconfirmed (or
    conflict after partial evidence), retaining its raw value without guessing.
    """

    def __init__(self, request_id, direction, source_slot, quantity, pocket,
                 stored, capacity, barrier, *, stack_limit=None):
        """stack_limit opts into a caller-verified ordinary stack profile.

        None retains the original no-same-ID/empty-target behavior. A positive
        limit is internal trusted configuration, never arbitrary HTTP input.
        """
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None
                or direction not in ('deposit', 'withdraw')):
            raise ValueError('Invalid storage transfer identity')
        _records(pocket, 79)
        _records(stored, 59)
        if not _integer(capacity, 1, 60) or not _integer(barrier, 0):
            raise ValueError('Invalid storage transfer capacity or barrier')
        source_domain = 'pocket' if direction == 'deposit' else 'store'
        destination_domain = 'store' if direction == 'deposit' else 'pocket'
        before = {'pocket': pocket, 'store': stored}
        source_limit = 80 if direction == 'deposit' else capacity
        destination_limit = capacity if direction == 'deposit' else 80
        if not _integer(source_slot, 0, source_limit - 1):
            raise ValueError('Invalid storage transfer source slot')
        source = before[source_domain].get(str(source_slot))
        if (source is None or source['duration'] != 0
                or not _integer(quantity, 1, source['count'])):
            raise ValueError('Storage transfer requires an untimed source and valid quantity')
        destination = before[destination_domain]
        self._stack_target = self._stack_after = None
        if stack_limit is not None:
            self._stack_target, self._stack_after = _stack_destination(
                source, destination, quantity, destination_limit, stack_limit, direction)
        elif (any(record['item'] == source['item'] for record in destination.values())
                or all(str(slot) in destination for slot in range(destination_limit))):
            raise ValueError('Storage transfer requires no same-ID destination and an empty slot')
        self._request_id, self._direction = request_id, direction
        self._source_slot, self._quantity = source_slot, quantity
        self._source_domain, self._destination_domain = source_domain, destination_domain
        self._destination_limit, self._barrier = destination_limit, barrier
        self._before = copy.deepcopy(before)
        self._source_after = copy.deepcopy(before[source_domain])
        if quantity == source['count']:
            del self._source_after[str(source_slot)]
        else:
            self._source_after[str(source_slot)]['count'] -= quantity
        self._source_observed = self._destination_observed = False
        self._destination_after = None
        self._target_slot = None
        self._state = 'pending'
        self._raw_result = None

    def public(self):
        source = self._before[self._source_domain][str(self._source_slot)]
        result = {'kind': 'storage_item', 'request_id': self._request_id,
                  'direction': self._direction, 'source_slot': self._source_slot,
                  'quantity': self._quantity, 'item': source['item'],
                  'expected_source': source, 'status': self._state,
                  'source_observed': self._source_observed,
                  'destination_observed': self._destination_observed,
                  'target_slot': self._target_slot}
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        return copy.deepcopy(result)

    def _new_event(self, sequence):
        if not _integer(sequence, 0):
            raise ValueError('Invalid storage transfer sequence')
        return sequence > self._barrier

    def observe(self, domain, records, changed_slot, mode, sequence):
        """Observe one applied normal increment, with its complete current map.

        Equal before-image refreshes supply no evidence. Once changed, a domain
        cannot regress. Matching duplicates are idempotent; a second changed
        slot, wrong attributes or any unrelated asset change is a conflict.
        """
        if self._state != 'pending':
            return self._state
        if not self._new_event(sequence):
            return None
        if domain not in ('pocket', 'store'):
            raise ValueError('Invalid storage transfer domain')
        maximum = 79 if domain == 'pocket' else 59
        _records(records, maximum)
        if (not _integer(changed_slot, 0, maximum) or type(mode) is not int
                or mode not in ((0, 1, 7) if domain == 'store' else (0, 1))):
            raise ValueError('Invalid storage transfer increment metadata')
        if mode == 7:
            return self.finish('conflict')
        if (str(changed_slot) in records) != (mode == 1):
            return self.finish('conflict')
        is_source = domain == self._source_domain
        observed = self._source_observed if is_source else self._destination_observed
        before = self._before[domain]
        if records == before:
            return self.finish('conflict') if observed else None
        if is_source:
            if records != self._source_after or changed_slot != self._source_slot:
                return self.finish('conflict')
            self._source_observed = True
        elif self._stack_after is not None:
            if records != self._stack_after or changed_slot != self._stack_target:
                return self.finish('conflict')
            self._destination_after = copy.deepcopy(records)
            self._target_slot = changed_slot
            self._destination_observed = True
        else:
            added = set(records) - set(before)
            if (len(added) != 1
                    or any(records.get(key) != record for key, record in before.items())):
                return self.finish('conflict')
            key = next(iter(added))
            slot = records[key]['slot']
            source = self._before[self._source_domain][str(self._source_slot)]
            expected = {**source, 'slot': slot, 'count': self._quantity}
            if (slot >= self._destination_limit or changed_slot != slot
                    or records[key] != expected
                    or observed and records != self._destination_after):
                return self.finish('conflict')
            self._destination_after = copy.deepcopy(records)
            self._target_slot = slot
            self._destination_observed = True
        if self._source_observed and self._destination_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_refusal(self, raw_result, sequence):
        """Only the caller's unique pending F8/05 refusal can be attributed."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(sequence):
            return None
        if not _integer(raw_result, 0, 255):
            raise ValueError('Invalid storage transfer refusal')
        self._raw_result = raw_result
        self._state = ('conflict' if self._source_observed or self._destination_observed
                       else 'rejected' if raw_result in _REFUSALS else 'unconfirmed')
        return self._state

    def finish(self, status):
        """Close timeout/disconnect uncertainty; never force success or retry."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid storage transfer finish status')
        self._state = status
        return self._state
