"""Pure fixed area-stun evidence; no network, state projection, or retries.

The session owns the unique pending skill, write barrier, current source and
center generation, world/connection epoch, cooldown and recovery. Replacing
that context must finish the receipt; fresh snapshots never supply old ACKs.
"""
import copy
import re

from area_stun_profiles import profile as default_profile, validated_profile


_SAFE_INTEGER = 2 ** 53 - 1


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def _fields(value, bounds):
    return isinstance(value, dict) and all(
        _integer(value.get(key), *limits) for key, limits in bounds.items())


class AreaStun:
    """Require own matching95/total1 AND an adjacent MP debit of 110.

    All channels share a monotonic receive watermark. Valid unrelated input
    consumes its sequence; bad fresh input changes nothing. Terminal evidence
    is frozen, and list rows are not promoted to active effects or damage.
    """

    def __init__(self, request_id, target, before_mp, barrier, *, source_id, profile=None):
        self._profile = validated_profile(default_profile() if profile is None else profile)
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_')
                           for c in request_id)):
            raise ValueError('Invalid area-stun request ID')
        if (not isinstance(target, dict)
                or set(target) != {'key', 'resource', 'entry_generation'}
                or not isinstance(target['key'], str)
                or re.fullmatch(r'4:(0|[1-9][0-9]{0,3})', target['key']) is None
                or int(target['key'][2:]) > 1023
                or not _integer(target['resource'], 1, 65535)
                or not _integer(target['entry_generation'], 1, _SAFE_INTEGER)):
            raise ValueError('Invalid area-stun target')
        if not _integer(source_id, 0, 8191):
            raise ValueError('Invalid area-stun source ID')
        if not _integer(before_mp, self._profile['mp_cost'], 65535):
            raise ValueError('Invalid area-stun MP preimage')
        if not _integer(barrier, 0):
            raise ValueError('Invalid area-stun sequence barrier')
        self.request_id = request_id
        self._target = copy.deepcopy(target)
        self._target_id = int(target['key'][2:])
        self._source_id = source_id
        self._before_mp = before_mp
        self._last_mp = before_mp
        self._last_sequence = barrier
        self._state = 'pending'
        self._mp_observed = False
        self._area_observed = False
        self._results = []
        self._raw_result = None

    def public(self):
        result = {'kind': 'area_stun', 'request_id': self.request_id,
                  'skill': 11, 'level': 1, 'target': self._target,
                  'expected': {'mp': self._before_mp, 'cost': self._profile['mp_cost']},
                  'status': self._state, 'mp_observed': self._mp_observed,
                  'area_observed': self._area_observed, 'results': self._results}
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        return copy.deepcopy(result)

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError('Invalid area-stun receive sequence')
        return seq > self._last_sequence

    def _result(self):
        if self._state == 'pending' and self._mp_observed and self._area_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_owner_stats(self, values, seq):
        """Only current owner BC/BD; natural MP growth updates the baseline."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if not isinstance(values, dict) or any(
                not _integer(index, 0, 13) or not _integer(value, 0, 65535)
                for index, value in values.items()):
            raise ValueError('Invalid area-stun stat observation')
        self._last_sequence = seq
        if 11 in values:
            self._mp_observed |= self._last_mp - values[11] == self._profile['mp_cost']
            self._last_mp = values[11]
        return self._result()

    def observe_area(self, parsed95, seq):
        """Preserve ordered, sanitized rows; only known nonduplicate rows confirm."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        bounds = {'source_kind': (0, 4), 'source_id': (0, 8191),
                  'target_kind': (0, 4), 'target_id': (0, 65535),
                  'raw_result': (0, 255), 'skill': (1, 31), 'level': (0, 255)}
        row_bounds = {'kind': (0, 4), 'id': (0, 8191), 'raw_result': (0, 255)}
        if (not _fields(parsed95, bounds)
                or type(parsed95.get('results')) is not list
                or len(parsed95['results']) > 65535
                or any(not _fields(row, row_bounds) for row in parsed95['results'])):
            raise ValueError('Invalid parsed area-stun result')
        rows = [{key: row[key] for key in row_bounds} for row in parsed95['results']]
        self._last_sequence = seq
        if not (parsed95['source_kind'] == 3 and parsed95['source_id'] == self._source_id
                and parsed95['target_kind'] == 4 and parsed95['target_id'] == self._target_id
                and parsed95['skill'] == 11 and parsed95['level'] == 1):
            return None
        result = parsed95['raw_result']
        ambiguous = (result != 1 or any(row['raw_result'] not in (1, 14) for row in rows)
                     or len({(row['kind'], row['id']) for row in rows}) != len(rows))
        # Identical repeated95 is harmless; changed lists cannot be attributed
        # to this transaction (the wire has no request ID), so close safely.
        changed = self._area_observed and rows != self._results
        self._raw_result = result
        self._results = rows
        if ambiguous or changed:
            self._state = 'unconfirmed'
        else:
            self._area_observed = True
        return self._result()

    def observe_alarm(self, parsed99, seq):
        """99 only supplies early rejection; even 99(1) is not an area ACK."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        bounds = {'caster_kind': (0, 3), 'target_kind': (0, 4),
                  'target_id': (0, 1023), 'skill': (1, 31), 'raw_result': (0, 255)}
        if not _fields(parsed99, bounds):
            raise ValueError('Invalid parsed area-stun alarm')
        self._last_sequence = seq
        if not (parsed99['caster_kind'] == 3 and parsed99['target_kind'] == 4
                and parsed99['target_id'] == self._target_id and parsed99['skill'] == 11):
            return None
        self._raw_result = parsed99['raw_result']
        if 2 <= self._raw_result <= 8:
            self._state = ('conflict' if self._mp_observed or self._area_observed
                           else 'rejected')
        else:
            self._state = 'unconfirmed'
        return self._result()

    def finish(self, status):
        """Close uncertainty, preserving observations without retry or refund."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid area-stun finish status')
        self._state = status
        return self._state
