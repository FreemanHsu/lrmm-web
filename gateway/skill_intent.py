"""Pure fixed self-heal evidence tracking; no transport or world writes.

The caller owns one pending operation, request-ID deduplication and the same
client/world/epoch guard. It supplies parsed own BD/BC updates and 99 alarms,
with receive sequence numbers above the pre-send barrier. Unconfirmed or
conflicting results require a new authoritative epoch, never a blind resend.
"""
import copy


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


class SelfHeal:
    """Observe skill 6/lv5 on self without inferring attribute causality.

    HP/MP observations count even at unchanged absolute values. They can be
    natural events, so only a prior successful 99 contradicts a rejection.
    Every terminal result is latched, including against late malformed input.
    """

    def __init__(self, request_id, entity_id: int, barrier: int):
        if not _integer(entity_id, 0, 1023):
            raise ValueError('Invalid self-heal entity')
        if not _integer(barrier, 0):
            raise ValueError('Invalid self-heal sequence barrier')
        self.request_id = copy.deepcopy(request_id)
        self._entity_id = entity_id
        self._barrier = barrier
        self._state = 'pending'
        self._hp_observed = False
        self._mp_observed = False
        self._success_observed = False
        self._raw_result = None

    def public(self) -> dict:
        """Return isolated public evidence, never identities or stat values."""
        result = {'kind': 'self_heal', 'request_id': self.request_id,
                  'skill': 6, 'level': 5, 'target': 'self', 'status': self._state,
                  'hp_observed': self._hp_observed,
                  'mp_observed': self._mp_observed,
                  'success_observed': self._success_observed}
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        return copy.deepcopy(result)

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError('Invalid self-heal receive sequence')
        return seq > self._barrier

    def _result(self):
        if self._success_observed and self._hp_observed and self._mp_observed:
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_stats(self, values: dict, seq: int) -> str | None:
        """Observe an atomic validated set of absolute own stats (BD or BC)."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if not isinstance(values, dict) or any(
                not _integer(index, 0, 13) or not _integer(value, 0, 65535)
                for index, value in values.items()):
            raise ValueError('Invalid self-heal stat observation')
        self._hp_observed |= 10 in values
        self._mp_observed |= 11 in values
        return self._result()

    def observe_alarm(self, parsed99: dict, seq: int) -> str | None:
        """Associate only matching parsed 99 with this unique pending request."""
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
            raise ValueError('Invalid parsed self-heal alarm')
        if (parsed99['caster_kind'] != 3 or parsed99['target_kind'] != 3
                or parsed99['target_id'] != self._entity_id or parsed99['skill'] != 6):
            return None
        self._raw_result = parsed99['raw_result']
        if self._raw_result == 1:
            self._success_observed = True
        elif self._raw_result in (2, 4, 6):
            self._state = 'conflict' if self._success_observed else 'rejected'
            return self._state
        else:
            # Unknown results may have changed MP or cooldown. No local refund.
            self._state = 'unconfirmed'
            return self._state
        return self._result()

    def finish(self, status: str) -> str:
        """Close an incomplete window after timeout, send error or invalidation."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid self-heal finish status')
        self._state = status
        return self._state
