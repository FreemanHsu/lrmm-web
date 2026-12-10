"""T1499 closed owner2/7 or owner7/5 -> own active pet: observed MP/reply, never effects.

Pure codec and receipt only. The host owns permission, private identity,
current owner/pet generations, successful reducers, actual write RX barrier,
exclusive attribution, shared owner cooldown and recovery. No world writes,
transport, timers, pet MP observations or recovery/effect acknowledgements.
"""
from copy import deepcopy
import struct


PROFILE = dict(profile_id='owner2-level7-own-pet-v1', skill=2, level=7,
               target='own_active_pet', mp_cost=60, max_distance=8,
               cooldown_ms=4500, duration_ms=4500, effect=2)
SHIELD_PROFILE = dict(profile_id='owner7-level5-own-pet-v1', skill=7, level=5,
                      target='own_active_pet', mp_cost=50, max_distance=8,
                      cooldown_ms=7000, duration_ms=6500, effect=5)
_SAFE_INTEGER = 2 ** 53 - 1


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def owner_pet_positive_profile(skill=2, level=7):
    """Return a detached known profile, never a capability or permission."""
    if type(skill) is not int or type(level) is not int:
        return None
    if (skill, level) == (2, 7):
        return deepcopy(PROFILE)
    if (skill, level) == (7, 5):
        return deepcopy(SHIELD_PROFILE)
    return None


def owner_pet_positive_request(entity_id, target_slot, identity, *, skill=2, level=7):
    """Fixed 11B98; only the authenticated host supplies the private 5B tail.

    Never log the returned bytes. Encoding does not establish ownership,
    learned level, target eligibility or permission to send.
    """
    profile = owner_pet_positive_profile(skill, level)
    if profile is None:
        raise ValueError('Invalid owner-pet-positive skill/level')
    if not _integer(entity_id, 0, 1023):
        raise ValueError('Invalid owner-pet-positive entity')
    if not _integer(target_slot, 0, 2):
        raise ValueError('Invalid owner-pet-positive target slot')
    if type(identity) is not bytes or len(identity) != 5:
        raise ValueError('Invalid owner-pet-positive private identity')
    return struct.pack('<BBBBH', 0x98, 3, profile['skill'], target_slot, entity_id) + identity


class OwnerPetPositive:
    """Latch one adjacent selected-profile owner MP debit and the matching success99.

    All channels consume one increasing RX watermark. Fresh malformed input
    raises without any mutation; stale input cannot backfill facts. Terminal
    receipts freeze; the host still applies later authoritative world events.
    """

    def __init__(self, request_id, target, barrier, *, mp, max_mp, skill=2, level=7):
        profile = owner_pet_positive_profile(skill, level)
        if profile is None:
            raise ValueError('Invalid owner-pet-positive skill/level')
        if (type(request_id) is not str or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_')
                           for c in request_id)):
            raise ValueError('Invalid owner-pet-positive request ID')
        bounds = dict(kind=(0, 2), id=(0, 1023),
                      entry_generation=(1, _SAFE_INTEGER),
                      generation=(1, _SAFE_INTEGER), resource=(1, 65535),
                      level=(1, 255))
        if (type(target) is not dict or set(target) != set(bounds)
                or any(not _integer(target[k], *limits)
                       for k, limits in bounds.items())):
            raise ValueError('Invalid owner-pet-positive target')
        if (not _integer(max_mp, profile['mp_cost'], 65535)
                or not _integer(mp, profile['mp_cost'], max_mp)):
            raise ValueError('Invalid owner-pet-positive MP preimage')
        if not _integer(barrier, 0, _SAFE_INTEGER):
            raise ValueError('Invalid owner-pet-positive receive barrier')
        self._profile = profile
        self.request_id = request_id
        self._target = deepcopy(target)
        self._before_mp = self._last_mp = mp
        self._max_mp = max_mp
        self._last_sequence = barrier
        self._status = 'pending'
        self._mp_observed = False
        self._result_observed = False
        self._success_observed = False
        self._raw_result = None

    def public(self):
        result = dict(kind='owner_pet_positive', request_id=self.request_id,
                      skill=self._profile['skill'], level=self._profile['level'], target=self._target,
                      expected=dict(mp=self._before_mp, cost=self._profile['mp_cost']),
                      status=self._status, mp_observed=self._mp_observed,
                      result_observed=self._result_observed,
                      effect_observed=False)
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        return deepcopy(result)

    def _new_event(self, sequence):
        if not _integer(sequence, 0, _SAFE_INTEGER):
            raise ValueError('Invalid owner-pet-positive receive sequence')
        return sequence > self._last_sequence

    def _result(self):
        if self._status == 'pending' and self._mp_observed and self._success_observed:
            self._status = 'result_observed'
        return None if self._status == 'pending' else self._status

    def observe_stats(self, values, sequence):
        """Owner-only applied stats; natural increases advance the MP baseline."""
        if self._status != 'pending':
            return self._status
        if not self._new_event(sequence):
            return None
        if (type(values) is not dict
                or any(not _integer(k, 0, 13) or not _integer(v, 0, 65535)
                       for k, v in values.items())):
            raise ValueError('Invalid owner-pet-positive owner stats')
        self._last_sequence = sequence
        if (13 in values and values[13] != self._max_mp
                or 11 in values and values[11] > self._max_mp):
            self._status = 'conflict'
        elif 11 in values:
            value = values[11]
            debit = self._last_mp - value
            if debit > 0:
                if debit != self._profile['mp_cost'] or self._mp_observed:
                    self._status = 'conflict'
                else:
                    self._mp_observed = True
            self._last_mp = value
        return self._result()

    def observe_alarm(self, parsed99, sequence):
        """Only skill_alarm's exact five fields; no tail, level or 9A."""
        if self._status != 'pending':
            return self._status
        if not self._new_event(sequence):
            return None
        bounds = dict(caster_kind=(0, 3), target_kind=(0, 4),
                      target_id=(0, 1023), skill=(1, 31), raw_result=(0, 255))
        if (type(parsed99) is not dict or set(parsed99) != set(bounds)
                or any(not _integer(parsed99[k], *limits)
                       for k, limits in bounds.items())):
            raise ValueError('Invalid owner-pet-positive parsed alarm')
        self._last_sequence = sequence
        if (parsed99['caster_kind'], parsed99['target_kind'],
                parsed99['target_id'], parsed99['skill']) != (
                    3, self._target['kind'], self._target['id'], self._profile['skill']):
            return None
        self._result_observed = True
        self._raw_result = parsed99['raw_result']
        if self._raw_result == 1:
            self._success_observed = True
        else:
            self._status = ('conflict' if self._success_observed or self._mp_observed
                            else 'unconfirmed')
        return self._result()

    def observe_other(self, sequence):
        """Other actual RX (including45/pet stats) supplies no operation proof."""
        if self._status != 'pending':
            return self._status
        if self._new_event(sequence):
            self._last_sequence = sequence
        return None

    def finish(self, status):
        if self._status == 'pending':
            if type(status) is not str or status not in ('unconfirmed', 'conflict'):
                raise ValueError('Invalid owner-pet-positive terminal status')
            self._status = status
        return self._status
