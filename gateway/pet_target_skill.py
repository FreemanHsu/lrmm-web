"""Bounded own-pet target-family codec and evidence, with no I/O or stat writes.

The host owns permission, receive routing, actor/target generations, automatic
battle exclusion, cooldown, timeout and recovery. On any loss of attribution
it must finish the intent before routing later packets. A normalized monster
request tail does not describe the original Windows client's identity bytes.
"""
import copy
import struct


_SAFE_INTEGER = 2 ** 53 - 1
# resource/current pet level -> skill/skill level/MP/accepted variant/cooldown ms.
# Pocket state 1 is dormant; revival and normal summon require state 0.
# Only the verified ranks of these three growing pets. The original recalculates
# rank from current level on growth (tools/review_pet_skill_growth.py).
_PROFILES = {
    (resource, pet_level): (skill, rank, cost, 0, 5000)
    for resource, first, skill in ((208, 16, 20), (327, 38, 15), (341, 38, 21))
    for rank, cost in ((2, 10), (3, 16), (4, 23))
    for pet_level in range(max(first, (rank - 1) * 15), rank * 15)
}
_PROFILES.update({(269, 16): (20, 2, 10, 0, 5000),
                  (2035, 200): (15, 7, 50, 0, 5500), (2034, 200): (21, 7, 50, 0, 5000),
                  (543, 200): (19, 7, 50, 0, 5000)})


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def profile(caster):
    """Return an isolated bounded capability, or None; never grant permission."""
    if (not isinstance(caster, dict)
            or set(caster) != {'slot', 'generation', 'resource', 'level'}
            or not _integer(caster['slot'], 0, 2)
            or not _integer(caster['generation'], 1, _SAFE_INTEGER)
            or not _integer(caster['resource'], 1, 65535)
            or not _integer(caster['level'], 1, 65535)
            or (caster['resource'], caster['level']) not in _PROFILES):
        return None
    skill, level, cost, _variant, cooldown_ms = _PROFILES[(caster['resource'], caster['level'])]
    return {'profile_id': f'own-pet{skill}-level{level}-v1', 'skill': skill, 'level': level,
            'resource': caster['resource'], 'pet_generation': caster['generation'],
            'pet_level': caster['level'], 'mp_cost': cost, 'max_distance': 8,
            'cooldown_ms': cooldown_ms, 'target': 'monster'}


def caster_variant(caster):
    """Accepted variant is private policy, not an added public profile field."""
    return None if profile(caster) is None else _PROFILES[(caster['resource'], caster['level'])][3]


def pet_target_request(slot, monster_id, skill=20):
    """Bounded 20/15/19/21 -> monster, with five normalized ignored tail bytes."""
    if not _integer(slot, 0, 2):
        raise ValueError('Invalid pet-target active slot')
    if not _integer(monster_id, 0, 1023):
        raise ValueError('Invalid pet-target monster ID')
    if type(skill) is not int or skill not in (20, 15, 19, 21):
        raise ValueError('Invalid pet-target skill')
    return struct.pack('<BBBBH', 0x98, slot, skill, 4, monster_id) + b'\0' * 5


class PetTargetCast:
    """Match strict skill_alarm output and adjacent MP debit from this pet.

    Natural recovery updates the MP baseline. Valid unrelated observations
    advance the same receive watermark; stale observations cannot backfill.
    Fresh malformed observations fail atomically. All terminal results latch.
    Neither the untrusted 99 value nor any estimated effect duration is used.
    """

    def __init__(self, request_id, caster, target, before_mp, barrier):
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_')
                           for c in request_id)):
            raise ValueError('Invalid pet-target request ID')
        selected = profile(caster)
        if selected is None:
            raise ValueError('Invalid pet-target caster')
        bounds = {'kind': (4, 4), 'id': (0, 1023),
                  'generation': (1, _SAFE_INTEGER), 'resource': (1, 65535)}
        if (not isinstance(target, dict) or set(target) != set(bounds)
                or any(not _integer(target[key], *limits)
                       for key, limits in bounds.items())):
            raise ValueError('Invalid pet-target target')
        if not _integer(before_mp, selected['mp_cost'], 65535):
            raise ValueError('Invalid pet-target MP preimage')
        if not _integer(barrier, 0, _SAFE_INTEGER):
            raise ValueError('Invalid pet-target sequence barrier')
        self._profile = selected
        self.request_id = request_id
        self._caster = copy.deepcopy(caster)
        self._target = copy.deepcopy(target)
        self._before_mp = before_mp
        self._last_mp = before_mp
        self._last_sequence = barrier
        self._state = 'pending'
        self._mp_observed = False
        self._result_observed = False
        self._raw_result = None

    def public(self):
        """Return exactly the frozen public evidence; no epoch or timing."""
        return copy.deepcopy({
            'kind': 'pet_target', 'request_id': self.request_id,
            'skill': self._profile['skill'], 'level': self._profile['level'], 'caster': self._caster,
            'target': self._target,
            'expected': {'mp': self._before_mp, 'cost': self._profile['mp_cost']},
            'status': self._state, 'mp_observed': self._mp_observed,
            'result_observed': self._result_observed,
            'raw_result': self._raw_result})

    def _new_event(self, seq):
        if not _integer(seq, 0, _SAFE_INTEGER):
            raise ValueError('Invalid pet-target receive sequence')
        return seq > self._last_sequence

    def _result(self):
        if self._state == 'pending' and self._mp_observed:
            if self._raw_result == 1:
                self._state = 'confirmed'
            elif self._raw_result == 14:
                self._state = 'resisted'
        return None if self._state == 'pending' else self._state

    def observe_stats(self, slot, values, seq):
        """Route current applied BC/BD only; slot3 (owner) never supplies MP.

        The host invalidates changed generations before this call. Entry or
        reconnect snapshots are not evidence for the old pending operation.
        """
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if (not _integer(slot, 0, 3) or not isinstance(values, dict)
                or any(not _integer(index, 0, 13)
                       or not _integer(value, 0, 65535)
                       for index, value in values.items())):
            raise ValueError('Invalid pet-target stat observation')
        self._last_sequence = seq
        if slot == self._caster['slot'] and 11 in values:
            self._mp_observed |= self._last_mp - values[11] == self._profile['mp_cost']
            self._last_mp = values[11]
        return self._result()

    def observe_alarm(self, parsed99, seq):
        """Consume the existing skill_alarm parser's exact five-field shape."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        bounds = {'caster_kind': (0, 3), 'target_kind': (0, 4),
                  'target_id': (0, 1023), 'skill': (1, 31),
                  'raw_result': (0, 255)}
        if (not isinstance(parsed99, dict) or set(parsed99) != set(bounds)
                or any(not _integer(parsed99[key], *limits)
                       for key, limits in bounds.items())):
            raise ValueError('Invalid parsed pet-target alarm')
        self._last_sequence = seq
        if (parsed99['caster_kind'] != self._caster['slot']
                or parsed99['skill'] != self._profile['skill'] or parsed99['target_kind'] != 4
                or parsed99['target_id'] != self._target['id']):
            return None
        result = parsed99['raw_result']
        if self._result_observed:
            if result != self._raw_result:
                self._state = 'unconfirmed'
            return self._result()
        self._result_observed = True
        self._raw_result = result
        if result == 0:
            self._state = 'unconfirmed' if self._mp_observed else 'failed'
        elif result in (2, 4, 6, 9):
            self._state = 'unconfirmed' if self._mp_observed else 'rejected'
        elif result not in (1, 14):
            self._state = 'unconfirmed'
        return self._result()

    def finish(self):
        """Close an unresolved window without retry, refund or fake success."""
        if self._state == 'pending':
            self._state = 'unconfirmed'
        return self._state
