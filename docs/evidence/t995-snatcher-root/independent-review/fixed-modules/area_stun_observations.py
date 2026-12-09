"""Skill11 server reports for one known monster generation, not complete effects.

The caller binds the current receive context and the identity frozen before 98.
A success row does not carry ApplySkillEffectiveTime's bool or actual duration.
"""
from copy import deepcopy
from monster_skill_observations import MonsterSkillObservations, _integer
from skill_effects import _event


class AreaStunObservations:
    def __init__(self, epoch, target):
        # Share existing exact monster identity validation, not its skill4 state.
        proof = MonsterSkillObservations(epoch, target).public()
        self._epoch, self._target = proof['epoch'], proof['target']
        self._target_id = int(self._target['key'][2:])
        self._sequence = 0
        self._reported_success = self._end_observed = False

    def public(self):
        return deepcopy(dict(epoch=self._epoch, target=self._target, complete=False,
                             reported_success=self._reported_success,
                             end_observed=self._end_observed, sequence=self._sequence))

    def _fresh(self, sequence):
        if not _integer(sequence, 0):
            raise ValueError('Invalid area report receive sequence')
        return sequence > self._sequence

    def observe_report(self, result, sequence):
        if not self._fresh(sequence):
            return self.public()
        if type(result) is not int or result not in (1, 14):
            raise ValueError('Unknown area stun target result')
        self._sequence = sequence
        if result == 1:
            self._reported_success, self._end_observed = True, False
        # A later resisted cast does not prove that an earlier effect ended.
        return self.public()

    def observe_end(self, parsed45, sequence):
        if not self._fresh(sequence):
            return self.public()
        rows = _event(parsed45)
        matches = parsed45['kind'] == 4 and parsed45['entity'] == self._target_id
        if matches and parsed45['action'] != 1:
            raise ValueError('Unknown area stun end action')
        self._sequence = sequence
        if matches and any(skill == 11 for effect, skill in rows):
            self._reported_success, self._end_observed = False, True
        return self.public()

    def invalidate(self):
        self._reported_success = self._end_observed = False
        return self.public()
