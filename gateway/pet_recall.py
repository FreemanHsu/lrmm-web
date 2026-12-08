"""Pure, bounded owner recall evidence: applied 53 -> 8E -> received 67.

No transport, synthesized record, asset mutation, retry or persistence claim.
The adapter owns entry completeness, owner attribution and asset serialization.
See docs/tasks/T270-pet-recall-confirmation.md for the field comparison proof.
"""
import copy
import re

from pet_control import parse_pet_control, recall_request
from pet_lifecycle import PetLifecycle


def _integer(value, name):
    if type(value) is not int:
        raise ValueError(f'Invalid pet recall {name}')


def _snapshot(lifecycle):
    if type(lifecycle) is not PetLifecycle:
        raise ValueError('Pet recall requires an actual PetLifecycle')
    return lifecycle.snapshot()


def _record_matches(converted, received):
    """Compare received evidence without manufacturing a hypothetical 67.

    Budget differs between battle/pocket serialization; own duration/time is
    recalculated. Those bytes are deliberately not equated. Stats/state come
    from the latest projection, equipment durations from the actual 8E.
    Raw base fields also guard against lossy decoded-name equivalence.
    """
    old, new = converted['projection'], received['projection']
    old_raw = bytes.fromhex(old['origin']['record_hex'])
    new_raw = bytes.fromhex(new['origin']['record_hex'])
    fields = ('storage', 'slot', 'resource', 'sex', 'variant', 'level',
              'experience', 'base_experience', 'next_experience',
              'stats', 'synergy', 'equipment_slots', 'equipment_items',
              'equipment_durations')
    return (new['provenance'] == 'packet' and new['stats_current']
            and new['revision'] == 0
            and all(old['view'][key] == new['view'][key] for key in fields)
            and all(old_raw[start:end] == new_raw[start:end]
                    for start, end in ((2, 30), (31, 35), (90, 92))))


class PetRecall:
    """Observe every applied owner lifecycle event after preparing an intent.

    Receive sequence gaps are allowed (other packet families can interleave),
    but skipped lifecycle revisions conflict: no hidden occupancy/reuse cycle
    can be repaired by a later plausible snapshot. Terminal results latch.
    """

    def __init__(self, request_id, active_slot, lifecycle):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid pet recall request ID')
        payload = recall_request(active_slot)
        initial = _snapshot(lifecycle)
        source_key = f'0:{active_slot}'
        source = initial['records'].get(source_key)
        empty = [slot for slot in range(20) if f'1:{slot}' not in initial['records']]
        if initial['retired'] or source is None or not empty:
            raise ValueError('Pet recall source or destination conflict')
        view = source['projection']['view']
        if (type(view['equipment_slots']) is not int or not 0 <= view['equipment_slots'] <= 3
                or view['variant'] not in (0, 1)):
            raise ValueError('Unknown pet recall source profile')
        pocket_slot = empty[0]
        self._public = {'kind': 'pet_recall', 'request_id': request_id,
                        'active_slot': active_slot, 'pocket_slot': pocket_slot,
                        'source_generation': source['generation'],
                        'epoch': initial['epoch']}
        self._payload = payload
        self._source_key, self._target_key = source_key, f'1:{pocket_slot}'
        self._retired_key = str(active_slot)
        self._prefix = {f'1:{slot}': initial['records'][f'1:{slot}']
                        for slot in range(pocket_slot)}
        self._source, self._target = source, None
        self._last = initial
        self._stage, self._state = 'active', None

    @property
    def payload(self):
        """Immutable validated 8C body, without a client-chosen destination."""
        return self._payload

    def public(self):
        return copy.deepcopy(self._public)

    def _positions_match(self, snapshot, stage, source, target):
        records, retired = snapshot['records'], snapshot['retired']
        if any(records.get(key) != value for key, value in self._prefix.items()):
            return False
        if stage == 'active':
            return (records.get(self._source_key) == source
                    and self._retired_key not in retired
                    and self._target_key not in records)
        if stage == 'removed':
            return (self._source_key not in records
                    and retired.get(self._retired_key) == source
                    and self._target_key not in records)
        return (self._source_key not in records
                and self._retired_key not in retired
                and records.get(self._target_key) == target)

    def observe(self, body, before, after, epoch, sequence):
        """Return None/confirmed/conflict after exact replay of an applied body.

        Invalid fresh context/packet raises ValueError without accumulating
        evidence. Stale epoch/sequence is ignored before parsing. 53 and 8E
        alone never confirm; a mismatched target 67 irreversibly conflicts.
        """
        if self._state is not None:
            return self._state
        _integer(epoch, 'epoch')
        _integer(sequence, 'sequence')
        if epoch != self._public['epoch'] or sequence <= self._last['last_sequence']:
            return None
        pre, post = _snapshot(before), _snapshot(after)
        if (pre['epoch'] != epoch or post['epoch'] != epoch
                or post['last_sequence'] != sequence
                or pre['last_sequence'] is None or pre['last_sequence'] >= sequence
                or post['revision'] != pre['revision'] + 1
                or pre['revision'] < self._last['revision']
                or pre['last_sequence'] < self._last['last_sequence']
                or ((pre['last_sequence'] == self._last['last_sequence'])
                    != (pre['revision'] == self._last['revision']))):
            raise ValueError('Invalid pet recall lifecycle context')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid pet recall packet')
        body = bytes(body)
        event = None if body[0] == 0x67 else parse_pet_control(body)
        candidate = copy.copy(before)
        candidate.apply(body, epoch, sequence)
        if candidate.snapshot() != post:
            raise ValueError('Pet recall packet does not match lifecycle transition')

        stage, source, target, result = self._stage, self._source, self._target, None
        related = event is not None and event.get('active_slot') == self._public['active_slot']
        if pre != self._last or not self._positions_match(pre, stage, source, target):
            result = 'conflict'
        elif stage == 'active' and related and event['opcode'] == 0x53:
            stage = 'removed'
        elif stage in ('active', 'removed') and related and event['opcode'] in (0xbc, 0xbd):
            # BattleOffHench sends full BC before 53; retain the new values.
            source = (post['records'][self._source_key] if stage == 'active'
                      else post['retired'][self._retired_key])
        elif stage == 'removed' and related and event['opcode'] == 0x8e:
            if event['pocket_slot'] != self._public['pocket_slot']:
                result = 'conflict'
            else:
                target = post['records'][self._target_key]
                stage = 'converted'
        elif stage == 'converted' and body[0] == 0x67:
            received = post['records'].get(self._target_key)
            if received != target:
                if _record_matches(target, received):
                    target, result = received, 'confirmed'
                else:
                    result = 'conflict'
        elif related and event['opcode'] in (0x53, 0x8e, 0x8f):
            result = 'conflict'

        if not self._positions_match(post, stage, source, target):
            result = 'conflict'
        self._stage, self._source, self._target = stage, source, target
        self._last, self._state = post, result
        return result

    def finish_unconfirmed(self):
        """Latch uncertainty without retry, rollback or reconnect completion."""
        if self._state is None:
            self._state = 'unconfirmed'
        return self._state
