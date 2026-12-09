"""Pure owner weaken9/lv1..5 evidence; no transport, world writes or retries.

The session owns current epoch/zone/client, one shared pending skill and lock,
write barrier, target identity/lifecycle, cooldown, timeout and recovery. It
must finish unconfirmed on target removal/replacement, never retarget old 99.
The explicit profile is an original-data candidate, not deployment permission.
No 99 tail, predicted damage, attack reduction or effect state is projected.
"""
import copy
import re

from owner_weaken_profiles import validated_profile
from owner_bind_profiles import validated_profile as validated_bind_profile


_SAFE_INTEGER = 2 ** 53 - 1


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


class _OwnerDebuffIntent:
    """Match success99 and an adjacent own MP debit of exactly the frozen profile cost.

    Natural MP recovery advances the baseline; other stats do not. Death of
    this target generation is optional evidence, not cancellation or success.
    All channels share a receive watermark, including valid unrelated input.
    Fresh invalid input fails atomically; old input is ignored; terminal state
    latches. Duplicate success waits for MP; no tail is interpreted.
    """

    def __init__(self, request_id, target, before_mp, barrier, *, skill, profile=None):
        # Internal evidence reuse only: the two public wrappers fix identity.
        # This is not a generic skill dispatcher or a deployment authorization.
        if type(skill) is not int or skill not in (9, 10):
            raise ValueError('Unsupported owner debuff skill')
        self._skill = skill
        self._kind, validator = {
            9: ('owner_weaken', validated_profile),
            10: ('owner_bind', validated_bind_profile),
        }[skill]
        self._label = self._kind.replace('_', '-')
        self._profile = validator(profile)
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_')
                           for c in request_id)):
            raise ValueError(f'Invalid {self._label} request ID')
        if (not isinstance(target, dict)
                or set(target) != {'key', 'resource', 'entry_generation'}
                or not isinstance(target['key'], str)
                or re.fullmatch(r'4:(0|[1-9][0-9]{0,3})', target['key']) is None
                or int(target['key'][2:]) > 1023
                or not _integer(target['resource'], 1, 65535)
                or not _integer(target['entry_generation'], 1, _SAFE_INTEGER)):
            raise ValueError(f'Invalid {self._label} target')
        if not _integer(before_mp, self._profile['mp_cost'], 65535):
            raise ValueError(f'Invalid {self._label} MP preimage')
        if not _integer(barrier, 0):
            raise ValueError(f'Invalid {self._label} sequence barrier')
        self.request_id = request_id
        self._target = copy.deepcopy(target)
        self._target_id = int(target['key'][2:])
        self._before_mp = before_mp
        self._last_mp = before_mp
        self._last_sequence = barrier
        self._state = 'pending'
        self._mp_observed = False
        self._success_observed = False
        self._death_observed = False
        self._raw_result = None

    def public(self):
        """Isolated public evidence; epoch and timing belong to the session."""
        result = {'kind': self._kind, 'request_id': self.request_id,
                  'skill': self._skill, 'level': self._profile['level'], 'target': self._target,
                  'expected': {'mp': self._before_mp, 'cost': self._profile['mp_cost']},
                  'status': self._state, 'mp_observed': self._mp_observed,
                  'success_observed': self._success_observed,
                  'death_observed': self._death_observed}
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        return copy.deepcopy(result)

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError(f'Invalid {self._label} receive sequence')
        return seq > self._last_sequence

    def _result(self):
        if self._state == 'pending' and self._mp_observed and self._success_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_owner_stats(self, values, seq):
        """Accept only current own BC/BD stats; snapshots cannot backfill ACK."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if not isinstance(values, dict) or any(
                not _integer(index, 0, 13) or not _integer(value, 0, 65535)
                for index, value in values.items()):
            raise ValueError(f'Invalid {self._label} stat observation')
        self._last_sequence = seq
        if 11 in values:
            self._mp_observed |= self._last_mp - values[11] == self._profile['mp_cost']
            self._last_mp = values[11]
        return self._result()

    def observe_alarm(self, parsed99, seq):
        """Only matching caster3/frozen skill/target4/id success supplies evidence."""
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
            raise ValueError(f'Invalid parsed {self._label} alarm')
        matches = (parsed99['caster_kind'] == 3 and parsed99['skill'] == self._skill
                   and parsed99['target_kind'] == 4
                   and parsed99['target_id'] == self._target_id)
        result = parsed99['raw_result']
        self._last_sequence = seq
        if not matches:
            return None
        self._raw_result = result
        if result == 1:
            self._success_observed = True
        elif 2 <= result <= 8:
            self._state = ('conflict' if self._mp_observed or self._success_observed
                           else 'rejected')
        else:
            # 0 may spend cooldown; 14 may spend MP; 9 requires skill recovery.
            self._state = 'unconfirmed'
        return self._result()

    def observe_target_state(self, entry_generation, status, seq):
        """Caller routes this target's state; same-generation death may lead 99."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if (not _integer(entry_generation, 1, _SAFE_INTEGER)
                or not _integer(status, 0, 255)):
            raise ValueError(f'Invalid {self._label} target state')
        self._last_sequence = seq
        if entry_generation == self._target['entry_generation'] and status == 1:
            self._death_observed = True
        return self._result()

    def finish(self, status):
        """Close an incomplete window; never infer success or refund/retry."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError(f'Invalid {self._label} finish status')
        self._state = status
        return self._state


class OwnerWeaken(_OwnerDebuffIntent):
    """Pure skill9 evidence with the original public constructor and methods."""

    def __init__(self, request_id, target, before_mp, barrier, *, profile=None):
        super().__init__(request_id, target, before_mp, barrier,
                         skill=9, profile=profile)
