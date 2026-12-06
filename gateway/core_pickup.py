"""Pure core-pickup evidence tracking; no transport, world writes or recovery.

The caller owns readiness, snapshot completion, epoch/generation checks, the
single economic-operation lock and request-ID deduplication. Pet inputs come
from successful ``pet_entry`` parsing, including all 120 original record bytes.
"""
import copy
from collections.abc import Mapping

from entry import pet_entry


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def core_pickup_request(drop_id: int) -> bytes:
    """Encode 81 with the bare 0..255 ground slot, never its packed kind."""
    if not _integer(drop_id, 0, 255):
        raise ValueError('Invalid core drop ID')
    return b'\x81' + drop_id.to_bytes(2, 'little')


def _check_pet(pet, fresh=True):
    """Check raw records; world projections may have changed since their 67."""
    if not isinstance(pet, Mapping) or not isinstance(pet.get('record_hex'), str):
        raise ValueError('Expected a complete parsed pet record')
    try:
        parsed = pet_entry(b'\x67' + bytes.fromhex(pet['record_hex']))
    except ValueError as error:
        raise ValueError('Expected a complete parsed pet record') from error
    fields = parsed if fresh else ('storage', 'slot', 'resource', 'record_hex', 'raw_hash')
    if any(type(pet.get(key)) is not type(parsed[key]) or pet[key] != parsed[key]
           for key in fields):
        raise ValueError('Pet fields do not match the complete parsed record')


class CorePickup:
    """Confirm only one new pocket slot plus this actor's matching 87.

    Each terminal result is latched: late events cannot rewrite it. The caller
    applies authoritative pet updates independently, even after a conflict.
    """

    def __init__(self, request_id, drop, pets, actor_id):
        if not isinstance(drop, Mapping):
            raise ValueError('Invalid core drop')
        bounds = {'kind': (1, 1), 'id': (0, 255), 'resource': (0, 65535),
                  'variant': (0, 65535)}
        if any(not _integer(drop.get(key), *limits) for key, limits in bounds.items()):
            raise ValueError('Invalid core drop')
        cell = drop.get('cell')
        if (not isinstance(cell, (list, tuple)) or len(cell) != 2
                or any(not _integer(value, 0, 255) for value in cell)):
            raise ValueError('Invalid core drop cell')
        if type(drop.get('generation')) is not int or drop['generation'] <= 0:
            raise ValueError('Invalid core drop generation')
        if not _integer(actor_id, 0, 8191):
            raise ValueError('Invalid pickup actor ID')
        if not isinstance(pets, Mapping):
            raise ValueError('Expected string-keyed world pets')
        initial = {}
        for key, pet in pets.items():
            _check_pet(pet, fresh=False)
            if type(key) is not str or key != f'{pet["storage"]}:{pet["slot"]}':
                raise ValueError('Invalid world pet key')
            if pet['storage'] == 1:
                initial[pet['slot']] = copy.deepcopy(pet)
        if len(initial) == 20:
            raise ValueError('Core pocket is full')
        self.request_id = copy.deepcopy(request_id)
        self.actor_id = actor_id
        self._drop = copy.deepcopy(drop)
        self._initial = initial
        self._occupied = frozenset(initial)
        self._candidate = None
        self._own_ack = False
        self._state = None

    def public(self) -> dict:
        """Return isolated original intent fields, unchanged by observations."""
        return copy.deepcopy({'kind': 'pickup_core', 'request_id': self.request_id,
                              'drop': self._drop})

    def _result(self):
        if self._candidate is not None and self._own_ack:
            self._state = 'confirmed'
        return self._state

    def observe_pet(self, pet) -> str | None:
        if self._state is not None:
            return self._state
        _check_pet(pet)
        if pet['storage'] == 0:
            return None
        slot = pet['slot']
        if slot in self._occupied:
            # HP, experience, name and raw hash are mutable, not pet identities.
            if pet['resource'] != self._initial[slot]['resource']:
                self._state = 'conflict'
            return self._state
        if (pet['resource'] != self._drop['resource']
                or (self._candidate is not None and slot != self._candidate['slot'])):
            self._state = 'conflict'
            return self._state
        # Same-slot refreshes replace the candidate without counting it twice.
        # Variant remains preserved auxiliary data, not a permanent identity.
        self._candidate = copy.deepcopy(pet)
        return self._result()

    def observe_pickup(self, actor_kind, actor_id, drop_id) -> str | None:
        if self._state is not None:
            return self._state
        if not _integer(drop_id, 0, 255):
            raise ValueError('Invalid pickup drop ID')
        if not _integer(actor_kind, 0, 7) or not _integer(actor_id, 0, 8191):
            raise ValueError('Invalid pickup actor')
        if drop_id != self._drop['id']:
            return None
        if actor_kind != 3 or actor_id != self.actor_id:
            self._state = 'conflict'
            return self._state
        self._own_ack = True
        return self._result()

    def reject_ownership(self) -> str:
        """Associate bare 86 only after the caller proves a unique pickup."""
        if self._state is None:
            self._state = ('conflict' if self._candidate is not None or self._own_ack
                           else 'rejected')
        return self._state
