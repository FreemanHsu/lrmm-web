"""Partial pet skill15 observations for one monster generation; never a snapshot.

The host routes trusted matching manual success99 and current-generation 45 once,
under its epoch/client/world/zone and receive barrier. A new entry (including
6C), removal or connection requires a new instance; packets carry no generation.
There is no timer, HP mutation, cast acknowledgement or complete-state source.
"""
import copy
import re

from skill_effects import _event


_SAFE_INTEGER = 2 ** 53 - 1


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


class PetStunObservations:
    """Only 45 (skill15, effect4) ends this independent pet observation.

    Missing skills are unknown; ended_skills only records observed ends.
    Every valid fresh input advances one watermark, even unrelated 45.
    Invalid fresh input is atomic, and stale input cannot resurrect state.
    """

    def __init__(self, epoch, target):
        if not _integer(epoch, 0):
            raise ValueError('Invalid monster skill epoch')
        if (not isinstance(target, dict)
                or set(target) != {'key', 'resource', 'entry_generation'}
                or not isinstance(target['key'], str)
                or re.fullmatch(r'4:(0|[1-9][0-9]{0,3})', target['key']) is None
                or int(target['key'][2:]) > 1023
                or not _integer(target['resource'], 1, 65535)
                or not _integer(target['entry_generation'], 1, _SAFE_INTEGER)):
            raise ValueError('Invalid monster skill target')
        self._epoch = epoch
        self._target = copy.deepcopy(target)
        self._target_id = int(target['key'][2:])
        self._sequence = 0
        self._active = set()
        self._ended = set()

    def public(self):
        return {'epoch': self._epoch, 'target': copy.deepcopy(self._target),
                'complete': False, 'active_skills': sorted(self._active),
                'ended_skills': sorted(self._ended), 'sequence': self._sequence}

    def _new_event(self, sequence):
        if not _integer(sequence, 0):
            raise ValueError('Invalid monster skill sequence')
        return sequence > self._sequence

    def observe_success(self, sequence):
        """Host matches the first current manual pet15 success99, never late MP."""
        if not self._new_event(sequence):
            return self.public()
        self._sequence = sequence
        self._active.add(15)
        self._ended.discard(15)
        return self.public()

    def observe_end(self, parsed45, sequence):
        """Apply only a current kind4/id/action1 end, by the exact skill/effect pair.

        Matching unknown actions clear to unknown without acknowledging a cast.
        No action, including action0, is accepted as a monster start.
        """
        if not self._new_event(sequence):
            return self.public()
        rows = _event(parsed45)
        matches = parsed45['kind'] == 4 and parsed45['entity'] == self._target_id
        self._sequence = sequence
        if matches and parsed45['action'] != 1:
            return self.invalidate()
        if matches and (4, 15) in rows:
            self._active.discard(15)
            self._ended.add(15)
        return self.public()

    def invalidate(self):
        """Clear observations but retain the receive watermark and unknown scope.

        This is not a new lifecycle. The host must replace this object for a
        new generation and filter old contexts before routing any packet.
        """
        self._active.clear()
        self._ended.clear()
        return self.public()
