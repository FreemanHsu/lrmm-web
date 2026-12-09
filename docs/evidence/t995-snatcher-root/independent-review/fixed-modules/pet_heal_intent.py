"""T709 fixed character skill6/lv5 -> own active pet, pure codec/evidence.

No transport, world writes or permission checks. The caller owns the current
client/world/zone/epoch, private identity, one shared pending skill/asset lock,
request-ID deduplication, cooldown, timeout and target lifecycle invalidation.
Never log a request: its final five bytes are private session identity.
"""
import copy
import struct


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def pet_heal_request(owner_entity: int, slot: int, identity: bytes) -> bytes:
    """Encode exactly 11B; owner is the 99-compatible entity, slot is 0..2.

    Only the current GameClient may supply identity (uid4 + character slot1).
    Encoding grants no permission and performs no target/lifecycle checks.
    """
    if not _integer(owner_entity, 0, 1023):
        raise ValueError('Invalid pet-heal owner entity')
    if not _integer(slot, 0, 2):
        raise ValueError('Invalid pet-heal active slot')
    if type(identity) is not bytes or len(identity) != 5:
        raise ValueError('Invalid pet-heal identity type or length')
    return struct.pack('<BBBBH', 0x98, 3, 6, slot, owner_entity) + identity


class PetHeal:
    """Match owner MP, target pet HP and success 99 above one RX barrier.

    MP must equal before_mp - 70. Other absolute MP updates do not count;
    natural recovery interleaved with spending can therefore leave a real
    success unconfirmed. The caller must recover, not infer cost or resend.
    HP may be unchanged, including a full-HP target. Stats alone establish no
    causality: only a prior success 99 conflicts with a proven rejection.

    Calls follow global receive order; each valid fresh input advances one
    shared sequence watermark, including unrelated inputs. Duplicate or
    reordered sequence numbers cannot be counted in a different channel.
    Invalid fresh inputs raise atomically; terminal results always latch.
    """

    def __init__(self, request_id, owner_entity, slot, generation, resource,
                 before_mp, before_hp, max_hp, barrier):
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_')
                           for c in request_id)):
            raise ValueError('Invalid pet-heal request ID')
        checks = ((owner_entity, 0, 1023, 'owner entity'),
                  (slot, 0, 2, 'active slot'),
                  (generation, 1, None, 'generation'),
                  (resource, 1, 65535, 'resource'),
                  (before_mp, 70, 65535, 'MP preimage'),
                  (max_hp, 1, 65535, 'maximum HP'),
                  (barrier, 0, None, 'sequence barrier'))
        for value, low, high, name in checks:
            if not _integer(value, low, high):
                raise ValueError(f'Invalid pet-heal {name}')
        if not _integer(before_hp, 0, max_hp):
            raise ValueError('Invalid pet-heal HP preimage')
        self.request_id = request_id
        self._owner_entity = owner_entity
        self._slot = slot
        self._generation = generation
        self._resource = resource
        self._before_mp = before_mp
        self._before_hp = before_hp
        self._max_hp = max_hp
        self._last_sequence = barrier
        self._state = 'pending'
        self._mp_observed = False
        self._hp_observed = False
        self._success_observed = False
        self._raw_result = None

    def public(self):
        """Return isolated public preimage/evidence, with no private identity."""
        result = {'kind': 'pet_heal', 'request_id': self.request_id,
                  'skill': 6, 'level': 5,
                  'target': {'slot': self._slot, 'generation': self._generation,
                             'resource': self._resource},
                  'expected': {'mp': self._before_mp, 'hp': self._before_hp,
                               'max_hp': self._max_hp, 'cost': 70},
                  'status': self._state,
                  'mp_observed': self._mp_observed,
                  'hp_observed': self._hp_observed,
                  'success_observed': self._success_observed}
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        return copy.deepcopy(result)

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError('Invalid pet-heal receive sequence')
        return seq > self._last_sequence

    @staticmethod
    def _validate_stats(values):
        if not isinstance(values, dict) or any(
                not _integer(index, 0, 13) or not _integer(value, 0, 65535)
                for index, value in values.items()):
            raise ValueError('Invalid pet-heal stat observation')

    def _result(self):
        if self._mp_observed and self._hp_observed and self._success_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_owner_stats(self, values, seq):
        """Only validated own BD03/BC03 index11 can supply MP evidence."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        self._validate_stats(values)
        self._last_sequence = seq
        if values.get(11) == self._before_mp - 70:
            self._mp_observed = True
        return self._result()

    def observe_pet_stats(self, slot, generation, values, seq):
        """Use only successfully applied BC/BD for this live pet generation.

        The caller must not route stale/retired projections, full entry 67 or
        re-login snapshots here. It must invalidate on removal/replacement,
        death or context changes before any later packet can be associated.
        """
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if not _integer(slot, 0, 2) or not _integer(generation, 1):
            raise ValueError('Invalid pet-heal target observation')
        self._validate_stats(values)
        matches = slot == self._slot and generation == self._generation
        if matches and 10 in values and values[10] > self._max_hp:
            raise ValueError('Invalid pet-heal HP observation')
        self._last_sequence = seq
        if matches and 10 in values:
            self._hp_observed = True
        return self._result()

    def observe_alarm(self, parsed99, seq):
        """Match fixed caster3/skill6/selected slot/current owner, no 9A."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        bounds = {'caster_kind': (0, 3), 'target_kind': (0, 4),
                  'target_id': (0, 1023), 'skill': (1, 31),
                  'raw_result': (0, 255)}
        if not isinstance(parsed99, dict) or any(
                not _integer(parsed99.get(key), *limits)
                for key, limits in bounds.items()):
            raise ValueError('Invalid parsed pet-heal alarm')
        self._last_sequence = seq
        if (parsed99['caster_kind'] != 3 or parsed99['skill'] != 6
                or parsed99['target_kind'] != self._slot
                or parsed99['target_id'] != self._owner_entity):
            return None
        self._raw_result = parsed99['raw_result']
        if self._raw_result == 1:
            self._success_observed = True
        elif self._raw_result in (2, 4, 6):
            self._state = 'conflict' if self._success_observed else 'rejected'
        else:
            # Includes target-specific 3/5/7/8/12 and unsafe 0/14.
            self._state = 'unconfirmed'
        return self._result()

    def finish(self, status):
        """Close an incomplete window without retry, rollback or fake ACK."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid pet-heal finish status')
        self._state = status
        return self._state
