"""Fixed own-pet18/3 -> owner, caster-self or another own pet; no state writes.

The host owns current permission/configuration, the authenticated identity,
entry/caster generations, exclusive attribution, shared pet cooldown and
recovery. Only applied current-caster BC/BD and current-connection 99/45 may
reach this intent. It never maintains current effects or estimates duration.
"""
from copy import deepcopy
import struct


_SAFE_INTEGER = 2 ** 53 - 1


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def profile(caster):
    """Return the exact T923 candidate, never permission to cast."""
    if (type(caster) is not dict
            or set(caster) != {'slot', 'generation', 'resource', 'level'}
            or not _integer(caster['slot'], 0, 2)
            or not _integer(caster['generation'], 1, _SAFE_INTEGER)
            or not _integer(caster['resource'], 278, 278)
            or not _integer(caster['level'], 35, 35)):
        return None
    return dict(profile_id='own-pet18-level3-self-v1', skill=18, level=3,
                resource=278, pet_level=35, pet_generation=caster['generation'],
                mp_cost=16, max_distance=8, cooldown_ms=5000, effect=5,
                target='owner')


def self_profile(caster):
    """The same verified constants, limited to the caster itself as target."""
    candidate = profile(caster)
    return (dict(candidate, profile_id='own-pet18-level3-self-pet-v1', target='self_pet')
            if candidate is not None else None)


def caster_variant(caster):
    """Only living variant0 is allowed; historical variant1 is dormant."""
    return None if profile(caster) is None else 0


def other_profile(caster):
    """Fixed18 for another active own pet; never a permission grant."""
    candidate = profile(caster)
    return (dict(candidate, profile_id='own-pet18-level3-other-pet-v1', target='other_pet')
            if candidate is not None else None)


def pet_positive_request(slot, owner_id, identity):
    """Encode fixed18/kind3, with the current private five-byte identity.

    There is no skill/level/kind override or identity default. The wire has
    no level field. The caller must supply the authenticated socket's bytes;
    the codec cannot establish ownership and must never be used for logging.
    """
    if not _integer(slot, 0, 2):
        raise ValueError('Invalid pet-positive active slot')
    if not _integer(owner_id, 0, 1023):
        raise ValueError('Invalid pet-positive owner ID')
    if type(identity) is not bytes or len(identity) != 5:
        raise ValueError('Invalid pet-positive private identity')
    return struct.pack('<BBBBH', 0x98, slot, 18, 3, owner_id) + identity


def pet_positive_self_request(slot, owner_id, identity):
    """Fixed18 target-kind equals caster slot; the private tail stays private."""
    packet = pet_positive_request(slot, owner_id, identity)
    return packet[:3] + bytes((slot,)) + packet[4:]


def pet_positive_other_request(caster_slot, target_slot, owner_id, identity):
    """Fixed18 between distinct active slots, using the private identity tail."""
    packet = pet_positive_request(caster_slot, owner_id, identity)
    if not _integer(target_slot, 0, 2) or target_slot == caster_slot:
        raise ValueError('Invalid pet-positive other target slot')
    return packet[:3] + bytes((target_slot,)) + packet[4:]


class PetPositiveCast:
    """Latch adjacent caster16MP + matching99(1) + owner18:5 start45.

    All channels share one strictly increasing receive watermark. Malformed
    fresh events fail atomically; stale events cannot backfill. Terminal
    receipts freeze every fact. Effect evidence means a start was observed,
    including if a later end arrives before the final MP evidence.
    """

    _kind = 'pet_positive'
    _owner_effects = True

    @staticmethod
    def _target_bounds(caster):
        return {'kind': (3, 3), 'id': (0, 1023),
                'entry_generation': (1, _SAFE_INTEGER)}

    def __init__(self, request_id, caster, target, before_mp, max_mp, barrier):
        if (type(request_id) is not str or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_')
                           for c in request_id)):
            raise ValueError('Invalid pet-positive request ID')
        if profile(caster) is None:
            raise ValueError('Invalid pet-positive caster')
        bounds = self._target_bounds(caster)
        if (type(target) is not dict or set(target) != set(bounds)
                or any(not _integer(target[key], *limits)
                       for key, limits in bounds.items())):
            raise ValueError('Invalid pet-positive target')
        if (not _integer(max_mp, 16, 65535)
                or not _integer(before_mp, 16, max_mp)):
            raise ValueError('Invalid pet-positive MP preimage')
        if not _integer(barrier, 0, _SAFE_INTEGER):
            raise ValueError('Invalid pet-positive sequence barrier')
        self.request_id = request_id
        self._caster = deepcopy(caster)
        self._target = deepcopy(target)
        self._before_mp = self._last_mp = before_mp
        self._max_mp = max_mp
        self._last_sequence = barrier
        self._state = 'pending'
        self._mp_observed = False
        self._result_observed = False
        self._effect_observed = False
        self._raw_result = None

    def public(self):
        """Frozen receipt facts only; host adds epoch/start/CD/prior metadata."""
        return deepcopy(dict(
            kind=self._kind, request_id=self.request_id, skill=18, level=3,
            caster=self._caster, target=self._target,
            expected=dict(mp=self._before_mp, cost=16, effect=5),
            status=self._state, mp_observed=self._mp_observed,
            result_observed=self._result_observed,
            effect_observed=self._effect_observed, raw_result=self._raw_result))

    def _new_event(self, seq):
        if not _integer(seq, 0, _SAFE_INTEGER):
            raise ValueError('Invalid pet-positive receive sequence')
        return seq > self._last_sequence

    def _result(self):
        if self._state == 'pending':
            if self._raw_result == 14 and self._effect_observed:
                self._state = 'unconfirmed'
            elif self._mp_observed:
                if self._raw_result == 1 and self._effect_observed:
                    self._state = 'confirmed'
                elif self._raw_result == 14:
                    self._state = 'resisted'
        return None if self._state == 'pending' else self._state

    def observe_stats(self, slot, values, seq):
        """Use current applied caster stat11; stat13 must keep its preimage.

        Growth updates the adjacent baseline. Unknown drops, a second debit,
        changed maximum or MP above maximum lose attribution immediately.
        Owner/other pets only advance the shared watermark, never the baseline.
        """
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if (not _integer(slot, 0, 3) or type(values) is not dict
                or any(not _integer(index, 0, 13)
                       or not _integer(value, 0, 65535)
                       for index, value in values.items())):
            raise ValueError('Invalid pet-positive stat observation')
        self._last_sequence = seq
        if slot == self._caster['slot']:
            if (13 in values and values[13] != self._max_mp
                    or 11 in values and values[11] > self._max_mp):
                self._state = 'unconfirmed'
            elif 11 in values:
                debit = self._last_mp - values[11]
                if debit > 0:
                    if debit != 16 or self._mp_observed:
                        self._state = 'unconfirmed'
                    else:
                        self._mp_observed = True
                self._last_mp = values[11]
        return self._result()

    def observe_alarm(self, parsed99, seq):
        """Consume exactly skill_alarm's five fields; no tail/9A substitute."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        bounds = {'caster_kind': (0, 3), 'target_kind': (0, 4),
                  'target_id': (0, 1023), 'skill': (1, 31),
                  'raw_result': (0, 255)}
        if (type(parsed99) is not dict or set(parsed99) != set(bounds)
                or any(not _integer(parsed99[key], *limits)
                       for key, limits in bounds.items())):
            raise ValueError('Invalid parsed pet-positive alarm')
        self._last_sequence = seq
        if (parsed99['caster_kind'] != self._caster['slot']
                or parsed99['skill'] != 18 or parsed99['target_kind'] != self._target['kind']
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
            self._state = 'unconfirmed' if self._mp_observed or self._effect_observed else 'failed'
        elif result in (2, 4, 6, 9):
            self._state = 'unconfirmed' if self._mp_observed or self._effect_observed else 'rejected'
        elif result not in (1, 14):
            self._state = 'unconfirmed'
        return self._result()

    def observe_effect(self, parsed45, seq):
        """Record current-owner action0's final effect5 occupant only.

        A different final skill at slot5 makes pending attribution uncertain.
        End events never erase historical start evidence. Unknown actions
        cannot establish a start; the host retains authoritative reduction.
        """
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if (type(parsed45) is not dict
                or set(parsed45) != {'kind', 'entity', 'action', 'effects'}
                or not _integer(parsed45['kind'], 0, 255)
                or not _integer(parsed45['entity'], 0, 65535)
                or not _integer(parsed45['action'], 0, 255)
                or type(parsed45['effects']) is not list
                or len(parsed45['effects']) > 255):
            raise ValueError('Invalid parsed pet-positive effect')
        final_skill = None
        for row in parsed45['effects']:
            if (type(row) is not dict or set(row) != {'skill', 'effect'}
                    or not _integer(row['skill'], 0, 255)
                    or not _integer(row['effect'], 0, 255)):
                raise ValueError('Invalid pet-positive effect row')
            if row['effect'] == 5:
                final_skill = row['skill']
        self._last_sequence = seq
        if (self._owner_effects and parsed45['kind'] == 3
                and parsed45['entity'] == self._target['id']
                and parsed45['action'] == 0 and final_skill is not None):
            if final_skill == 18:
                self._effect_observed = True
            else:
                self._state = 'unconfirmed'
        return self._result()

    def finish(self):
        """Close an incomplete intent; never retry/refund/infer missing facts."""
        if self._state == 'pending':
            self._state = 'unconfirmed'
        return self._state


class PetPositiveSelfCast(PetPositiveCast):
    """Observe a self-pet reply and its MP cost, never current pet effects.

    Reuse strict adjacent-MP/alarm/45 validation and the shared RX watermark.
    A valid45 only advances that watermark; no45 can establish or undo evidence.
    """
    _kind = 'pet_positive_self'
    _owner_effects = False

    @staticmethod
    def _target_bounds(caster):
        return {'kind': (caster['slot'], caster['slot']), 'id': (0, 1023),
                'entry_generation': (1, _SAFE_INTEGER),
                'generation': (caster['generation'], caster['generation'])}

    def _result(self):
        if self._state == 'pending' and self._mp_observed:
            if self._raw_result == 1:
                self._state = 'result_observed'
            elif self._raw_result == 14:
                self._state = 'resisted'
        return None if self._state == 'pending' else self._state


class PetPositiveOtherCast(PetPositiveSelfCast):
    """Another own pet: two observed facts, no claim about current effects."""
    _kind = 'pet_positive_other'

    @staticmethod
    def _target_bounds(caster):
        return {'kind': (0, 2), 'id': (0, 1023),
                'entry_generation': (1, _SAFE_INTEGER),
                'generation': (1, _SAFE_INTEGER),
                'resource': (0, 65535), 'level': (1, 65535)}

    def __init__(self, request_id, caster, target, before_mp, max_mp, barrier):
        super().__init__(request_id, caster, target, before_mp, max_mp, barrier)
        if target['kind'] == caster['slot']:
            raise ValueError('Pet-positive other target must be another active slot')
