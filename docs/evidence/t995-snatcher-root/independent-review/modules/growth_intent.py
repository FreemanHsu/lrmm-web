"""Pure single-point role allocation; no transport or optimistic world writes.

The adapter owns entry/client identity, a serial action window, current expected
state, asset/level continuity and recovery. BC03 has no transaction ID: this is
bounded consumption evidence, not unique attribution or persistence proof.
"""
import copy
import re
import struct


_SEQUENCE_CAP = 2 ** 53 - 1
_ATTRIBUTES = {'power': 1, 'quick': 2, 'accuracy': 3, 'luck': 4}


def _integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'Invalid growth {name}')


def growth_request(attribute):
    """Encode only the four original role buttons, never caller source/count."""
    if type(attribute) is not str or attribute not in _ATTRIBUTES:
        raise ValueError('Invalid growth attribute')
    return bytes((0xbb, 3, _ATTRIBUTES[attribute]))


class GrowthIntent:
    """Latch one result from complete own BC03 packets above the RX floor.

    Malformed current observations raise without changing evidence or the floor.
    Old observations and terminal input never alter a receipt. A same-budget
    refresh is not a rejection, and actual displayed stats need not increase by
    exactly one because the original server recomputes equipment/effect values.
    """

    def __init__(self, request_id, attribute, expected, *, sequence):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid growth request ID')
        payload = growth_request(attribute)
        _integer(sequence, 0, _SEQUENCE_CAP, 'receive floor')
        if type(expected) is not dict or set(expected) != {'level', 'free_points', 'stats'}:
            raise ValueError('Invalid growth expected fields')
        _integer(expected['level'], 1, 65535, 'expected level')
        _integer(expected['free_points'], 1, 65535, 'expected free points')
        if type(expected['stats']) is not list or len(expected['stats']) != 14:
            raise ValueError('Invalid growth expected stats')
        for value in expected['stats']:
            _integer(value, 0, 65535, 'expected stat')
        self._payload = payload
        self._public = dict(kind='allocate_stat', request_id=request_id,
                            attribute=attribute, expected=copy.deepcopy(expected))
        self._sequence = sequence
        self._state = 'pending'
        self._observed = None

    @property
    def payload(self):
        return self._payload

    def public(self):
        return copy.deepcopy(dict(self._public, status=self._state,
                                  observed=self._observed))

    def observe(self, body, *, sequence, level):
        if self._state != 'pending':
            return self._state
        _integer(sequence, 0, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid growth observation packet')
        if body[0] != 0xbc:
            return None
        if len(body) < 2:
            raise ValueError('Invalid growth stats actor')
        if body[1] != 3:
            return None
        if len(body) != 33:
            raise ValueError('Invalid growth player stats length')
        _integer(level, 1, 65535, 'observed level')
        values = struct.unpack('<15HB', body[2:])
        observed = dict(stats=list(values[:14]), free_points=values[14], budget=values[15])
        expected = self._public['expected']
        result = None
        if level != expected['level']:
            result = 'conflict'
        elif observed['free_points'] == expected['free_points'] - 1:
            result = 'confirmed'
        elif observed['free_points'] != expected['free_points']:
            result = 'conflict'
        # No partial evidence/floor updates before all current inputs validate.
        self._observed = observed
        self._sequence = sequence
        if result is not None:
            self._state = result
        return result

    def finish(self, status='unconfirmed'):
        """Close an incomplete window; never infer success or a server refusal."""
        if self._state != 'pending':
            return self._state
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid growth finish status')
        self._state = status
        return status
