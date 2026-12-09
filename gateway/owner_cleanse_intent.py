"""Pure skill25 cast evidence and independent target effect-end observations.

The caller owns epoch/entry, live target identity, write/RX barrier, one shared
pending operation, current owner stats, timeout and recovery. It must retire
this object on target replacement/death or context changes. No transport,
world mutation, timers, refunds, retries or complete pet effect table lives here.
"""
from copy import deepcopy

from owner_cleanse_profiles import validated_profile


_SAFE_INTEGER = 2 ** 53 - 1


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def _target(value):
    if (type(value) is not dict
            or set(value) != {'kind', 'id', 'generation', 'resource'}
            or not _integer(value['kind'], 0, 3)
            or not _integer(value['id'], 0, 1023)
            or not _integer(value['generation'], 0, _SAFE_INTEGER)
            or not _integer(value['resource'], 0, 65535)
            or (value['kind'] == 3 and (value['generation'] != 0 or value['resource'] != 0))
            or (value['kind'] != 3 and (value['generation'] == 0 or value['resource'] == 0))):
        raise ValueError('Invalid owner cleanse target')
    return deepcopy(value)


def _rows(values, *, preimage=False):
    if type(values) not in ((list, tuple) if preimage else (list,)) or len(values) > (2 if preimage else 255):
        raise ValueError('Invalid owner cleanse effect rows')
    result = []
    seen = set()
    for row in values:
        if (type(row) is not dict or set(row) != {'skill', 'effect'}
                or not _integer(row['skill'], 0, 255)
                or not _integer(row['effect'], 0, 255)
                or (preimage and (row['effect'] not in (8, 15) or row['effect'] in seen))):
            raise ValueError('Invalid owner cleanse effect row')
        seen.add(row['effect'])
        result.append((row['skill'], row['effect']))
    return result


def _public_rows(pairs):
    return [dict(skill=skill, effect=effect) for skill, effect in sorted(pairs, key=lambda pair: (pair[1], pair[0]))]


class OwnerCleanse:
    """Confirm casting with adjacent owner MP debit + matching success99.

    45 is optional and independent: even a matching preexisting 8/15 end does
    not prove this cast caused it. Empty/partial observations never prove all
    poison removed. No 25:10 start is required, and 25:10 end is not poison.
    Valid events share a strict receive watermark across all channels. Fresh
    invalid input fails atomically; duplicates/old events cannot add evidence.
    Confirmed casts may accumulate ends without reopening or downgrading;
    rejected/conflict/unconfirmed receipts isolate all subsequent input.
    """

    def __init__(self, request_id, target, before_mp, barrier, *, profile,
                 expected_effects=(), effects_complete=False):
        checked_profile = validated_profile(profile)
        checked_target = _target(target)
        expected = _rows(expected_effects, preimage=True)
        if (type(request_id) is not str or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id)):
            raise ValueError('Invalid owner cleanse request ID')
        if not _integer(before_mp, checked_profile['mp_cost'], 65535):
            raise ValueError('Invalid owner cleanse MP preimage')
        if not _integer(barrier, 0):
            raise ValueError('Invalid owner cleanse sequence barrier')
        if type(effects_complete) is not bool or (checked_target['kind'] != 3 and effects_complete):
            raise ValueError('Invalid owner cleanse effects completeness')
        self.request_id = request_id
        self._profile = checked_profile
        self._target = checked_target
        self._before_mp = self._last_mp = before_mp
        self._last_sequence = barrier
        self._expected_effects = set(expected)
        self._effects_complete = effects_complete
        self._ended_effects = set()
        self._state = 'pending'
        self._mp_observed = False
        self._success_observed = False
        self._raw_result = None

    def public(self):
        matched = self._expected_effects & self._ended_effects
        result = dict(kind='owner_cleanse', request_id=self.request_id,
                      skill=25, level=self._profile['level'], target=self._target,
                      expected=dict(mp=self._before_mp, cost=self._profile['mp_cost'],
                                    effects=_public_rows(self._expected_effects)),
                      status=self._state, cast_confirmed=self._state == 'confirmed',
                      mp_observed=self._mp_observed, success_observed=self._success_observed,
                      effects_complete=self._effects_complete,
                      ended_effects_observed=_public_rows(self._ended_effects),
                      expected_effects_ended_observed=_public_rows(matched),
                      expected_effects_all_ended_observed=bool(self._expected_effects) and matched == self._expected_effects,
                      effect_end_causality_proven=False)
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        return deepcopy(result)

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError('Invalid owner cleanse receive sequence')
        return seq > self._last_sequence

    def _result(self):
        if self._state == 'pending' and self._mp_observed and self._success_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_owner_stats(self, values, seq):
        """Only current owner BD03/BC03 stat11 supplies adjacent MP evidence."""
        if self._state not in ('pending', 'confirmed'):
            return self._state
        if not self._new_event(seq):
            return self._result()
        if type(values) is not dict or any(
                not _integer(index, 0, 13) or not _integer(value, 0, 65535)
                for index, value in values.items()):
            raise ValueError('Invalid owner cleanse stat observation')
        self._last_sequence = seq
        if self._state == 'pending' and 11 in values:
            self._mp_observed |= self._last_mp - values[11] == self._profile['mp_cost']
            self._last_mp = values[11]
        return self._result()

    def observe_alarm(self, parsed99, seq):
        """Match caster3/skill25/exact target; ignore the opaque 99 tail."""
        if self._state not in ('pending', 'confirmed'):
            return self._state
        if not self._new_event(seq):
            return self._result()
        bounds = dict(caster_kind=(0, 3), target_kind=(0, 4), target_id=(0, 1023),
                      skill=(1, 31), raw_result=(0, 255))
        if type(parsed99) is not dict or any(
                not _integer(parsed99.get(key), *limits) for key, limits in bounds.items()):
            raise ValueError('Invalid parsed owner cleanse alarm')
        self._last_sequence = seq
        if (self._state == 'confirmed' or parsed99['caster_kind'] != 3
                or parsed99['skill'] != 25 or parsed99['target_kind'] != self._target['kind']
                or parsed99['target_id'] != self._target['id']):
            return self._result()
        self._raw_result = parsed99['raw_result']
        if self._raw_result == 1:
            self._success_observed = True
        elif 2 <= self._raw_result <= 8:
            self._state = 'conflict' if self._mp_observed or self._success_observed else 'rejected'
        else:
            # Includes 0/CD, 14/possible effect changes, 9 and unknown codes.
            self._state = 'unconfirmed'
        return self._result()

    def observe_effect_end(self, event, seq, *, target):
        """Accept a 45 plus caller-bound live target projection, never a 66.

        The caller must independently validate epoch/entry and original live
        identity before supplying target. Raw45 has no generation/resource.
        Other targets/actions only advance the shared RX watermark. All raw
        end pairs are preserved; exact 8/15 preimage matches are a separate
        subset. This receipt never changes an authoritative effect reducer.
        """
        if self._state not in ('pending', 'confirmed'):
            return self._state
        if not self._new_event(seq):
            return self._result()
        checked_target = _target(target)
        if (type(event) is not dict or set(event) != {'kind', 'entity', 'action', 'effects'}
                or not _integer(event['kind'], 0, 255)
                or not _integer(event['entity'], 0, 65535)
                or not _integer(event['action'], 0, 255)):
            raise ValueError('Invalid owner cleanse effect event')
        rows = _rows(event['effects'])
        self._last_sequence = seq
        if (checked_target == self._target and event['kind'] == self._target['kind']
                and event['entity'] == self._target['id'] and event['action'] == 1):
            self._ended_effects.update(rows)
        return self._result()

    def finish(self, status):
        """Close incomplete casting; no refund, inferred success or retry."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid owner cleanse finish status')
        self._state = status
        return self._state
