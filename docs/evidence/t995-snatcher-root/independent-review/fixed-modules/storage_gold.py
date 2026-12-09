"""Pure T509 gold evidence; no world writes, networking or recovery ACKs.

The owner isolates NPC/entry/session identity and all economic operations, then
supplies only actual applied BE and attributed F8 packets after the write barrier.
Both observations share one receive sequence. Neither contains a request ID.
"""
import re


GOLD_CAP = 4200000000


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


class StorageGoldTransfer:
    """Require two exact absolute balances preserving the frozen total.

    Either observation order is supported; repeated same-domain values never
    supply the other proof. Malformed inputs raise atomically. Old sequences and
    all post-terminal inputs are inert. The owner must check non-gold assets and
    current identity separately; a new catalog/entry cannot fill missing proof.
    """

    def __init__(self, request_id, direction, amount, gold, stored_gold, barrier):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid storage gold request ID')
        if type(direction) is not str or direction not in ('deposit', 'withdraw'):
            raise ValueError('Invalid storage gold direction')
        if not _integer(amount, 1, GOLD_CAP):
            raise ValueError('Invalid storage gold amount')
        if any(not _integer(value, 0, GOLD_CAP) for value in (gold, stored_gold)):
            raise ValueError('Invalid storage gold baseline')
        if not _integer(barrier, 0):
            raise ValueError('Invalid storage gold receive barrier')
        self._request_id, self._direction, self._amount = request_id, direction, amount
        self._gold_before, self._stored_before = gold, stored_gold
        self._last_sequence = barrier
        source, destination = ((gold, stored_gold) if direction == 'deposit'
                               else (stored_gold, gold))
        # Original server checks destination first, even if source is insufficient.
        self._expected_refusal = ((3 if direction == 'deposit' else 4)
                                  if amount > GOLD_CAP - destination
                                  else 9 if amount > source else None)
        self._possible = self._expected_refusal is None
        delta = -amount if direction == 'deposit' else amount
        self._expected_gold = gold + delta if self._possible else None
        self._expected_stored = stored_gold - delta if self._possible else None
        self._gold_observed = self._stored_observed = False
        self._state, self._reason, self._raw_result = 'pending', None, None

    def public(self):
        return {'kind': 'storage_gold', 'request_id': self._request_id,
                'direction': self._direction, 'amount': self._amount,
                'gold_before': self._gold_before, 'stored_gold_before': self._stored_before,
                'expected_gold_after': self._expected_gold,
                'expected_stored_gold_after': self._expected_stored,
                'transfer_possible': self._possible, 'gold_observed': self._gold_observed,
                'stored_gold_observed': self._stored_observed,
                'raw_result': self._raw_result, 'status': self._state,
                'reason': self._reason}

    def _new_event(self, sequence):
        if not _integer(sequence, 0):
            raise ValueError('Invalid storage gold receive sequence')
        return sequence > self._last_sequence

    def _close(self, status, reason):
        self._state, self._reason = status, reason
        return status

    def _result(self):
        if self._gold_observed and self._stored_observed:
            # Python integers keep totals up to 8.4 billion without u32 truncation.
            if self._expected_gold + self._expected_stored != self._gold_before + self._stored_before:
                return self._close('conflict', 'gold_total_changed')
            return self._close('confirmed', None)
        return None

    def observe_gold(self, value, sequence):
        """One applied BE absolute balance, never a snapshot or projected delta."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(sequence):
            return None
        if not _integer(value, 0, 4294967295):
            raise ValueError('Invalid storage gold observation')
        self._last_sequence = sequence
        if value == self._gold_before and not self._gold_observed:
            return None
        if not self._possible or value != self._expected_gold:
            return self._close('conflict', 'carried_gold_mismatch')
        self._gold_observed = True
        return self._result()

    def observe_reply(self, event, sequence):
        """One strict F8/0B/01 or uniquely attributed shared F8/05 refusal."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(sequence):
            return None
        if not isinstance(event, dict):
            raise ValueError('Invalid storage gold reply')
        if event.get('kind') == 'gold_update':
            if (set(event) != {'kind', 'action', 'mode', 'stored_gold'}
                    or not _integer(event['action'], 11, 11)
                    or not _integer(event['mode'], 1, 1)
                    or not _integer(event['stored_gold'], 0, 4294967295)):
                raise ValueError('Invalid storage gold success shape')
            self._last_sequence = sequence
            if not self._possible or event['stored_gold'] != self._expected_stored:
                return self._close('conflict', 'stored_gold_mismatch')
            self._stored_observed = True
            return self._result()
        if (set(event) != {'kind', 'action', 'mode', 'raw_result'}
                or event.get('kind') != 'item_refusal'
                or not _integer(event.get('action'), 5, 5)
                or not _integer(event.get('mode'), 0, 255)
                or not _integer(event.get('raw_result'), 0, 255)
                or event['mode'] != event['raw_result']):
            raise ValueError('Invalid storage gold refusal shape')
        self._last_sequence = sequence
        self._raw_result = mode = event['raw_result']
        if self._gold_observed or self._stored_observed:
            return self._close('conflict', 'refusal_after_gold_change')
        if mode == 2:
            # Entry requires an owned complete catalog; server now says unowned.
            return self._close('conflict', 'warehouse_ownership_changed')
        if mode in (3, 4, 9):
            if mode != self._expected_refusal:
                return self._close('conflict', 'refusal_baseline_mismatch')
            return self._close('rejected', 'destination_limit' if mode in (3, 4)
                               else 'insufficient_source')
        return self._close('unconfirmed', 'unrecognized_gold_refusal')

    def finish(self, status):
        """Timeout/disconnect closes uncertainty; never forge success or refusal."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid storage gold finish status')
        return self._close(status, 'incomplete_evidence' if status == 'unconfirmed'
                           else 'owner_continuity_conflict')
