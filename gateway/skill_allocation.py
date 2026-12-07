"""Pure single-skill flag0 allocation and bounded 46/47 receipt evidence.

The adapter owns trusted configuration, learned-skill membership, serialization,
current session/entry identity, transport and recovery. No prediction writes the
world, and a receipt does not prove unique attribution or persisted state.
"""
import copy
import re
import struct


_SEQUENCE_CAP = 2 ** 53 - 1


def _integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'Invalid skill allocation {name}')


def allocation_request(skill, points):
    """Encode one existing skill, count1/flag0; no raw packet escape hatch."""
    _integer(skill, 1, 31, 'skill')
    _integer(points, 1, 65535, 'points')
    return struct.pack('<BBBBH', 0x48, 1, 0, skill, points)


def allocation_result(body):
    """Parse a complete server47, dropping each success row's undefined tail."""
    if not isinstance(body, (bytes, bytearray)) or len(body) < 2 or body[0] != 0x47:
        raise ValueError('Invalid skill allocation result packet')
    body = bytes(body)
    if body[1] == 1:
        if len(body) != 2:
            raise ValueError('Invalid skill allocation global rejection length')
        return dict(status=1, success=[], failure=[])
    if body[1] != 0 or len(body) < 4:
        raise ValueError('Invalid skill allocation result layout')
    count = body[2]
    if count > 32 or len(body) < 4 + 8 * count:
        raise ValueError('Invalid skill allocation success count')
    success, failure, seen = [], [], set()
    at = 3
    for _ in range(count):
        skill, level, allocated_sp = struct.unpack_from('<BBH', body, at)
        _integer(skill, 1, 31, 'result skill')
        _integer(level, 0, 9, 'result level')
        if skill in seen:
            raise ValueError('Duplicate skill allocation result skill')
        seen.add(skill)
        success.append(dict(skill=skill, level=level, allocated_sp=allocated_sp))
        at += 8
    count = body[at]
    at += 1
    if count > 32 or len(body) != at + 2 * count:
        raise ValueError('Invalid skill allocation failure count')
    for _ in range(count):
        skill, reason = body[at:at + 2]
        _integer(skill, 1, 31, 'result skill')
        if skill in seen:
            raise ValueError('Duplicate skill allocation result skill')
        seen.add(skill)
        failure.append(dict(skill=skill, reason=reason))
        at += 2
    return dict(status=0, success=success, failure=failure)


class SkillAllocationIntent:
    """Latch a result only from complete matching receipts above the RX floor.

    Invalid current packets raise without changing evidence or sequence. Stale
    input is ignored, and terminal states are stable even against malformed input.
    """

    def __init__(self, request_id, skill, points, expected, profile, *, sequence):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid skill allocation request ID')
        payload = allocation_request(skill, points)
        _integer(sequence, 0, _SEQUENCE_CAP, 'receive floor')
        if type(expected) is not dict or set(expected) != {'level', 'allocated_sp', 'skill_points'}:
            raise ValueError('Invalid skill allocation expected fields')
        _integer(expected['level'], 0, 9, 'expected level')
        for field in ('allocated_sp', 'skill_points'):
            _integer(expected[field], 0, 65535, 'expected ' + field)
        if type(profile) is not dict or set(profile) != {'skill', 'max_level', 'thresholds'}:
            raise ValueError('Invalid skill allocation profile fields')
        _integer(profile['skill'], 1, 31, 'profile skill')
        _integer(profile['max_level'], 1, 9, 'maximum level')
        thresholds = profile['thresholds']
        if type(thresholds) is not list or len(thresholds) != profile['max_level']:
            raise ValueError('Invalid skill allocation thresholds')
        for threshold in thresholds:
            _integer(threshold, 0, 65535, 'threshold')
        thresholds = tuple(thresholds)
        if any(a > b for a, b in zip(thresholds, thresholds[1:])):
            raise ValueError('Invalid skill allocation threshold order')
        level = expected['level']
        allocated = expected['allocated_sp']
        if profile['skill'] != skill or level >= profile['max_level']:
            raise ValueError('Invalid skill allocation profile or current level')
        if points > expected['skill_points'] or allocated + points > 65535:
            raise ValueError('Invalid skill allocation available points or overflow')
        target = allocated + points
        new_level = level
        for candidate in range(level + 1, profile['max_level'] + 1):
            if target < thresholds[candidate - 1]:
                break
            new_level = candidate
        spent = thresholds[-1] - allocated if new_level == profile['max_level'] else points
        if not 0 < spent <= points:
            raise ValueError('Invalid skill allocation consumption')
        preview = dict(level=new_level, allocated_sp=allocated + spent,
                       spent=spent, remaining=expected['skill_points'] - spent)
        # No state is published until all constructor inputs and arithmetic pass.
        self._payload = payload
        self._preview = preview
        self._public = dict(kind='allocate_skill_sp', request_id=request_id,
                            skill=skill, points=points, expected=copy.deepcopy(expected))
        self._sequence = sequence
        self._state = 'pending'
        self._observed = None

    @property
    def payload(self):
        return self._payload

    @property
    def preview(self):
        return self._preview.copy()

    def public(self):
        return copy.deepcopy(dict(self._public, status=self._state, observed=self._observed))

    def observe(self, body, *, sequence):
        if self._state != 'pending':
            return self._state
        _integer(sequence, 0, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid skill allocation observation packet')
        if body[0] not in (0x46, 0x47):
            return None
        observed = copy.deepcopy(self._observed) if self._observed is not None else dict(
            skill_points=None, result=None)
        outcome = None
        if body[0] == 0x46:
            if len(body) != 3:
                raise ValueError('Invalid skill allocation balance length')
            balance = struct.unpack('<H', body[1:])[0]
            if (balance not in (self._public['expected']['skill_points'], self._preview['remaining'])
                    or (observed['skill_points'] == self._preview['remaining']
                        and balance != self._preview['remaining'])):
                outcome = 'conflict'
            observed['skill_points'] = balance
        else:
            result = allocation_result(body)
            if observed['result'] is not None and observed['result'] != result:
                outcome = 'conflict'
            observed['result'] = result
            success = dict(skill=self._public['skill'], level=self._preview['level'],
                           allocated_sp=self._preview['allocated_sp'])
            if result['status'] == 1:
                rejected = True
            elif result['success'] == [success] and not result['failure']:
                rejected = False
            elif (not result['success'] and len(result['failure']) == 1
                  and result['failure'][0]['skill'] == self._public['skill']
                  and result['failure'][0]['reason'] in (1, 2, 3)):
                rejected = True
            else:
                outcome, rejected = 'conflict', False
            if rejected and outcome is None:
                outcome = ('conflict' if observed['skill_points'] == self._preview['remaining']
                           else 'rejected')
        if (outcome is None and observed['skill_points'] == self._preview['remaining']
                and observed['result'] is not None):
            outcome = 'confirmed'
        # Parsing/classification is complete before changing evidence or floor.
        self._observed = observed
        self._sequence = sequence
        if outcome is not None:
            self._state = outcome
        return outcome

    def finish(self, status='unconfirmed'):
        """Close incomplete evidence; never manufacture a success or refusal."""
        if self._state != 'pending':
            return self._state
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid skill allocation finish status')
        self._state = status
        return status
