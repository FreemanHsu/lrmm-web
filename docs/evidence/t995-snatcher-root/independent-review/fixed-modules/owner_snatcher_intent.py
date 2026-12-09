"""Pure owner skill5/lv1..7 evidence; no transport, world writes or retries.

The session owns current epoch/zone/client, one shared pending skill and lock,
write barrier, target identity/lifecycle, cooldown, timeout and recovery. It
must finish unconfirmed on target removal/replacement, never retarget old 99.
"""
import copy
import re

from owner_snatcher_profiles import validated_profile


_SAFE_INTEGER = 2 ** 53 - 1


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


class OwnerSnatcher:
    """Match success99, an exact adjacent MP debit and an independent owner HP packet.

    Natural MP recovery advances the baseline; other stats do not. Death of
    this target generation is optional evidence, not cancellation or success.
    All channels share a receive watermark, including valid unrelated input.
    Fresh invalid input fails atomically; old input is ignored; terminal state
    latches. A duplicate success cannot overwrite the first server damage.
    Damage is nominal target damage; no local owner heal or target HP is inferred.
    """

    def __init__(self, request_id, target, before_mp, barrier, *, profile, before_hp, max_hp):
        self._profile = validated_profile(profile)
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_')
                           for c in request_id)):
            raise ValueError('Invalid owner snatcher request ID')
        if (not isinstance(target, dict)
                or set(target) != {'key', 'resource', 'entry_generation'}
                or not isinstance(target['key'], str)
                or re.fullmatch(r'4:(0|[1-9][0-9]{0,3})', target['key']) is None
                or int(target['key'][2:]) > 1023
                or not _integer(target['resource'], 1, 65535)
                or not _integer(target['entry_generation'], 1, _SAFE_INTEGER)):
            raise ValueError('Invalid owner snatcher target')
        if not _integer(before_mp, self._profile['mp_cost'], 65535):
            raise ValueError('Invalid owner snatcher MP preimage')
        if (not _integer(max_hp, 1, 65535)
                or not _integer(before_hp, 0, max_hp)):
            raise ValueError('Invalid owner snatcher HP preimage')
        if not _integer(barrier, 0):
            raise ValueError('Invalid owner snatcher sequence barrier')
        self.request_id = request_id
        self._target = copy.deepcopy(target)
        self._target_id = int(target['key'][2:])
        self._before_mp = before_mp
        self._before_hp = before_hp
        self._max_hp = max_hp
        self._hp_observed = False
        self._hp_after = None
        self._last_mp = before_mp
        self._last_sequence = barrier
        self._state = 'pending'
        self._mp_observed = False
        self._success_observed = False
        self._death_observed = False
        self._raw_result = None
        self._damage = None

    def public(self):
        """Isolated public evidence; epoch and timing belong to the session."""
        result = {'kind': 'owner_snatcher', 'request_id': self.request_id,
                  'skill': 5, 'level': self._profile['level'], 'target': self._target,
                  'expected': {'mp': self._before_mp, 'cost': self._profile['mp_cost'],
                               'hp': self._before_hp, 'max_hp': self._max_hp},
                  'status': self._state, 'mp_observed': self._mp_observed,
                  'success_observed': self._success_observed,
                  'hp_observed': self._hp_observed,
                  'death_observed': self._death_observed}
        if self._hp_observed:
            result['hp_after'] = self._hp_after
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        if self._damage is not None:
            result['damage'] = self._damage
        return copy.deepcopy(result)

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError('Invalid owner snatcher receive sequence')
        return seq > self._last_sequence

    def _result(self):
        if (self._state == 'pending' and self._mp_observed
                and self._success_observed and self._hp_observed):
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_owner_stats(self, values, seq, *, hp_packet=False):
        """Observe own stats; only an explicit singleton BD03/10 supplies HP.

        The caller must mark only a real HP packet received in this window.
        A full BC containing HP cannot substitute for it. The first HP value
        is an absolute synchronization fact, not a heal amount or proof that
        this skill caused that value; later HP packets never overwrite it.
        """
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if type(hp_packet) is not bool:
            raise ValueError('Invalid owner snatcher HP packet marker')
        if not isinstance(values, dict) or any(
                not _integer(index, 0, 13) or not _integer(value, 0, 65535)
                for index, value in values.items()):
            raise ValueError('Invalid owner snatcher stat observation')
        if hp_packet and set(values) != {10}:
            raise ValueError('Invalid owner snatcher HP packet')
        self._last_sequence = seq
        if hp_packet and not self._hp_observed:
            self._hp_observed = True
            self._hp_after = values[10]
        if 11 in values:
            self._mp_observed |= self._last_mp - values[11] == self._profile['mp_cost']
            self._last_mp = values[11]
        return self._result()

    def observe_alarm(self, parsed99, seq):
        """Only matching caster3/skill5/target4/id success can supply damage."""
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
            raise ValueError('Invalid parsed owner snatcher alarm')
        matches = (parsed99['caster_kind'] == 3 and parsed99['skill'] == 5
                   and parsed99['target_kind'] == 4
                   and parsed99['target_id'] == self._target_id)
        result = parsed99['raw_result']
        if matches and result == 1 and not _integer(parsed99.get('damage'), 0, 65535):
            raise ValueError('Invalid owner snatcher damage')
        self._last_sequence = seq
        if not matches:
            return None
        self._raw_result = result
        if result == 1:
            if self._success_observed and self._damage != parsed99['damage']:
                self._state = 'conflict'
            else:
                self._success_observed = True
                self._damage = parsed99['damage']
        elif 2 <= result <= 8:
            # A natural HP update alone is not spending or successful casting.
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
            raise ValueError('Invalid owner snatcher target state')
        self._last_sequence = seq
        if entry_generation == self._target['entry_generation'] and status == 1:
            self._death_observed = True
        return self._result()

    def finish(self, status):
        """Close an incomplete window; never infer success or refund/retry."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid owner snatcher finish status')
        self._state = status
        return self._state
