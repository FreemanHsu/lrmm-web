"""Pure ordinary NPC skill-learning receipts; no requests or transport.

T418 establishes 49's four defined bytes and LearnSkill's 46/BE/49 results.
The adapter supplies trusted configuration, complete current skills, the RX
floor and exclusive session ownership. It also binds the original NPC choice
and A7 completion; these receipts alone do not establish attribution or saving.
"""
import copy
import re
import struct

from shop import gold_update
from skill_allocation import allocation_result
from skills import skill_list, skill_points
from advanced_skill_learning_family import prerequisite_ready


_SEQUENCE_CAP = 2 ** 53 - 1


def _integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'Invalid skill learning {name}')


def learned_skill(packet):
    """Parse exact 49: skill/level/u16 allocated SP; discard undefined tail."""
    if (not isinstance(packet, (bytes, bytearray)) or len(packet) != 9
            or packet[0] != 0x49):
        raise ValueError('Invalid learned skill packet')
    skill, level, allocated_sp = struct.unpack_from('<BBH', packet, 1)
    _integer(skill, 1, 31, 'result skill')
    _integer(level, 0, 9, 'result level')
    return dict(skill=skill, level=level, allocated_sp=allocated_sp)


class SkillLearningIntent:
    """Require all three matching receipts after the floor, including zero cost.

    Prerequisite-free profiles and exact skill9/group2 are supported. Known competing
    skill operations conflict, not confirm. Invalid relevant packets change no
    state; unrelated opcodes are left to their caller's parsers. Terminal states
    are stable, including against malformed or late input. There is no cancel,
    retry, refund, payload, or A7-text success/refusal inference here.
    """

    def __init__(self, request_id, skill, expected, profile, *, sequence):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid skill learning request ID')
        _integer(skill, 1, 31, 'skill')
        _integer(sequence, 0, _SEQUENCE_CAP, 'receive floor')
        if type(expected) is not dict or set(expected) != {'gold', 'skill_points', 'skills'}:
            raise ValueError('Invalid skill learning expected fields')
        _integer(expected['gold'], 0, 0xffffffff, 'expected gold')
        _integer(expected['skill_points'], 0, 65535, 'expected skill points')
        rows = expected['skills']
        if type(rows) is not list or len(rows) > 31:
            raise ValueError('Invalid skill learning expected skills')
        seen = set()
        for row in rows:
            if type(row) is not dict or set(row) != {'skill', 'level', 'allocated_sp'}:
                raise ValueError('Invalid skill learning expected skill fields')
            _integer(row['skill'], 1, 31, 'expected skill')
            _integer(row['level'], 0, 9, 'expected skill level')
            _integer(row['allocated_sp'], 0, 65535, 'expected allocated SP')
            if row['skill'] in seen or row['skill'] == skill:
                raise ValueError('Duplicate or already learned skill')
            seen.add(row['skill'])
        if type(profile) is not dict or set(profile) != {
                'skill', 'prerequisite_group', 'learning_gold', 'learning_sp'}:
            raise ValueError('Invalid skill learning profile fields')
        _integer(profile['skill'], 1, 31, 'profile skill')
        if type(profile['prerequisite_group']) is not int or (profile['prerequisite_group'] != 0
                and not (skill in (9, 10) and profile['prerequisite_group'] == 2
                         and prerequisite_ready(rows, complete=True, skill=skill))):
            raise ValueError('Unsupported or unmet skill learning prerequisite')
        if skill in (9, 10) and profile['prerequisite_group'] != 2:
            raise ValueError('Advanced prerequisite cannot be bypassed')
        _integer(profile['learning_gold'], 0, 0xffffffff, 'learning gold')
        _integer(profile['learning_sp'], 0, 65535, 'learning SP')
        if (profile['skill'] != skill or profile['learning_gold'] > expected['gold']
                or profile['learning_sp'] > expected['skill_points']):
            raise ValueError('Invalid skill learning profile or available balance')
        self._profile = copy.deepcopy(profile)
        self._target = dict(gold=expected['gold'] - profile['learning_gold'],
                            skill_points=expected['skill_points'] - profile['learning_sp'],
                            skill=dict(skill=skill, level=0, allocated_sp=profile['learning_sp']))
        self._public = dict(kind='learn_skill', request_id=request_id, skill=skill,
                            expected=copy.deepcopy(expected))
        self._sequence = sequence
        self._state = 'pending'
        self._observed = None

    def public(self):
        return copy.deepcopy(dict(self._public, status=self._state, observed=self._observed))

    def observe(self, body, *, sequence):
        if self._state != 'pending':
            return self._state
        _integer(sequence, 0, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid skill learning observation packet')
        opcode = body[0]
        if opcode not in (0x46, 0xbe, 0x49, 0x47, 0x4a):
            return None
        observed = copy.deepcopy(self._observed)
        outcome = None
        if opcode in (0x47, 0x4a):
            # Validate the whole competing packet before latching a conflict.
            (allocation_result if opcode == 0x47 else skill_list)(body)
            outcome = 'conflict'
        else:
            if observed is None:
                observed = dict(gold=None, skill_points=None, skill=None)
            if opcode == 0x49:
                row = learned_skill(body)
                if row != self._target['skill']:
                    outcome = 'conflict'
                observed['skill'] = row
            else:
                field = 'gold' if opcode == 0xbe else 'skill_points'
                value = (gold_update if opcode == 0xbe else skill_points)(body)
                target = self._target[field]
                if (value not in (self._public['expected'][field], target)
                        or (observed[field] == target and value != target)):
                    outcome = 'conflict'
                observed[field] = value
            if outcome is None and observed == self._target:
                outcome = 'confirmed'
        # All decoding and classification finished before evidence/floor change.
        self._observed = observed
        self._sequence = sequence
        if outcome is not None:
            self._state = outcome
        return outcome

    def finish(self, status='unconfirmed'):
        """Close incomplete evidence without manufacturing success or refusal."""
        if self._state != 'pending':
            return self._state
        if type(status) is not str or status not in ('conflict', 'unconfirmed'):
            raise ValueError('Invalid skill learning finish status')
        self._state = status
        return status
