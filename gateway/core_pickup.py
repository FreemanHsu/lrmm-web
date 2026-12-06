"""Pure core-pickup evidence tracking; no transport, world writes or recovery.

The caller owns readiness, snapshot completion, epoch/generation checks, the
single economic-operation lock and request-ID deduplication. New-pet evidence
comes from successful ``pet_entry`` parsing, including all 120 original record
bytes. A PetLifecycle may supply only the existing pocket occupancy baseline.
"""
import copy
from collections.abc import Mapping

from entry import pet_entry
from pet_lifecycle import PetLifecycle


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


def _check_drop_actor(drop, actor_id):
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


class CorePickup:
    """Confirm only one new pocket slot plus this actor's matching 87.

    Each terminal result is latched: late events cannot rewrite it. The caller
    applies authoritative pet updates independently, even after a conflict.
    """

    def __init__(self, request_id, drop, pets, actor_id):
        _check_drop_actor(drop, actor_id)
        if not isinstance(pets, Mapping):
            raise ValueError('Expected string-keyed world pets')
        initial = {}
        for key, pet in pets.items():
            _check_pet(pet, fresh=False)
            if type(key) is not str or key != f'{pet["storage"]}:{pet["slot"]}':
                raise ValueError('Invalid world pet key')
            if pet['storage'] == 1:
                initial[pet['slot']] = pet
        self._initialize(request_id, drop, initial, actor_id)

    @classmethod
    def from_lifecycle(cls, request_id, drop, lifecycle, actor_id, epoch):
        """Use current reduced occupancy, never converted views as new 67s.

        The caller still proves the complete entry barrier and operation
        ownership. This reads one detached snapshot and does not claim ready.
        Retired preimages mean a migration is unresolved, so admission fails.
        """
        _check_drop_actor(drop, actor_id)
        if not isinstance(lifecycle, PetLifecycle):
            raise ValueError('Expected a PetLifecycle instance')
        snapshot = lifecycle.snapshot()
        if type(epoch) is not int or snapshot['epoch'] != epoch:
            raise ValueError('Pet lifecycle epoch mismatch')
        if snapshot['retired']:
            raise ValueError('Pet lifecycle has retired preimages')
        initial = {}
        for key, record in snapshot['records'].items():
            view = record['projection']['view']
            storage, slot, resource = (view.get(name) for name in
                                       ('storage', 'slot', 'resource'))
            if (not _integer(storage, 0, 1)
                    or not _integer(slot, 0, 2 if storage == 0 else 19)
                    or not _integer(resource, 0, 65535)
                    or type(key) is not str or key != f'{storage}:{slot}'
                    or type(record['generation']) is not int
                    or record['generation'] <= 0):
                raise ValueError('Invalid pet lifecycle record')
            if storage == 1:
                initial[slot] = {'slot': slot, 'resource': resource}
        result = cls.__new__(cls)
        result._initialize(request_id, drop, initial, actor_id)
        return result

    def _initialize(self, request_id, drop, initial, actor_id):
        if len(initial) == 20:
            raise ValueError('Core pocket is full')
        self.request_id = copy.deepcopy(request_id)
        self.actor_id = actor_id
        self._drop = copy.deepcopy(drop)
        self._initial = copy.deepcopy(initial)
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
