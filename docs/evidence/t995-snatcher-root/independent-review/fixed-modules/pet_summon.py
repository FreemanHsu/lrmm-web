"""One ordinary-pet summon intent, proved by received 8F then full BC.

No transport, container mutation, synthesized 67, reconnect completion or pet
identity claim. The future adapter owns readiness, expected selection, asset
serialization and client/world/zone attribution. See CONTRACTS T145.
"""
import copy
import re

from pet_control import parse_pet_control, summon_request
from pet_lifecycle import PetLifecycle


def _integer(value, name):
    if type(value) is not int:
        raise ValueError(f'Invalid pet summon {name}')


def _snapshot(lifecycle):
    # A dict (even a snapshot-shaped one) is not an applied lifecycle.
    if type(lifecycle) is not PetLifecycle:
        raise ValueError('Pet summon requires an actual PetLifecycle')
    return lifecycle.snapshot()


class PetSummon:
    """Observe actual lifecycle transitions; all terminal outcomes latch.

    Before/after must be distinct versions, e.g. copy.copy(lifecycle) before
    lifecycle.apply. Validation replays only the supplied original body into a
    separate shallow copy: PetLifecycle replaces its state atomically and its
    records/projections are immutable. Neither caller container is modified.
    A rejected 90 remains rejected even if contradictory late packets arrive;
    the adapter must independently apply those packets and recover as needed.
    """

    def __init__(self, request_id, pocket_slot, active_slot, lifecycle):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid pet summon request ID')
        payload = summon_request(pocket_slot, active_slot)
        initial = _snapshot(lifecycle)
        _integer(initial['epoch'], 'epoch')
        source_key, target_key = f'1:{pocket_slot}', f'0:{active_slot}'
        source = initial['records'].get(source_key)
        if initial['retired'] or source is None or target_key in initial['records']:
            raise ValueError('Pet summon source or destination conflict')
        # Original MixCore creates state0 with HP0; summon checks state, not HP>0.
        view = source['projection']['view']
        if (view['variant'] != 0 or type(view['equipment_slots']) is not int
                or not 0 <= view['equipment_slots'] <= 3
                or type(view['hp']) is not int or not 0 <= view['hp'] <= 65535):
            raise ValueError('Pet summon requires an ordinary state0 source with valid HP and 0..3 equipment slots')
        self._public = {'kind': 'pet_summon', 'request_id': request_id,
                        'pocket_slot': pocket_slot, 'active_slot': active_slot,
                        'source_generation': source['generation'],
                        'epoch': initial['epoch']}
        self._payload = payload
        self._source_key, self._target_key = source_key, target_key
        self._source = source
        self._target = None
        self._last_sequence = initial['last_sequence']
        self._last_revision = initial['revision']
        self._state = None

    @property
    def payload(self):
        """The validated immutable 8D body; accessing it does not send it."""
        return self._payload

    def public(self):
        return copy.deepcopy(self._public)

    def _precondition(self, snapshot):
        return (snapshot['records'].get(self._source_key) == self._source
                and self._target_key not in snapshot['records']
                and str(self._public['active_slot']) not in snapshot['retired'])

    def _converted(self, snapshot):
        target = snapshot['records'].get(self._target_key)
        return (self._source_key not in snapshot['records']
                and target is not None
                and target['generation'] == self._target['generation']
                and target['projection']['origin'] == self._source['projection']['origin']
                and str(self._public['active_slot']) not in snapshot['retired'])

    def observe(self, body, before, after, epoch, sequence):
        """Return None/confirmed/rejected/conflict after an applied owner packet.

        Invalid fresh input raises ValueError atomically. Old epoch/sequence is
        ignored before parsing. Successful validation does not itself prove an
        intent: source/target versions and the ordered 8F/BC pair are required.
        """
        if self._state is not None:
            return self._state
        _integer(epoch, 'epoch')
        _integer(sequence, 'sequence')
        if (epoch != self._public['epoch']
                or self._last_sequence is not None and sequence <= self._last_sequence):
            return None
        pre, post = _snapshot(before), _snapshot(after)
        if (pre['epoch'] != epoch or post['epoch'] != epoch
                or post['last_sequence'] != sequence
                or pre['last_sequence'] is None or pre['last_sequence'] >= sequence
                or post['revision'] != pre['revision'] + 1
                or pre['revision'] < self._last_revision
                or self._last_sequence is not None
                and (pre['last_sequence'] < self._last_sequence
                     or (pre['last_sequence'] == self._last_sequence)
                     != (pre['revision'] == self._last_revision))):
            raise ValueError('Invalid pet summon lifecycle context')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid pet summon packet')
        body = bytes(body)
        event = None if body[0] == 0x67 else parse_pet_control(body)
        candidate = copy.copy(before)
        candidate.apply(body, epoch, sequence)
        if candidate.snapshot() != post:
            raise ValueError('Pet summon packet does not match lifecycle transition')

        # Everything above is validation; no evidence/barrier was accumulated.
        result, target = None, self._target
        if target is None:
            if not self._precondition(pre):
                result = 'conflict'
            elif (event is not None and event['opcode'] == 0x8f
                  and event['pocket_slot'] == self._public['pocket_slot']
                  and event['active_slot'] == self._public['active_slot']):
                # Exact replay also checks conversion durations, projection
                # revision, fresh generation, origin and complete containers.
                target = post['records'][self._target_key]
            elif not self._precondition(post):
                result = 'conflict'
            elif (event is not None and event['opcode'] == 0x90
                  and event['pocket_slot'] == self._public['pocket_slot']):
                result = 'rejected'
        else:
            if (not self._converted(pre) or not self._converted(post)
                    or pre['records'].get(self._target_key) != target):
                result = 'conflict'
            elif (event is not None and event['opcode'] == 0x90
                  and event['pocket_slot'] == self._public['pocket_slot']):
                result = 'conflict'
            else:
                target = post['records'][self._target_key]
                if (event is not None and event['opcode'] == 0xbc
                        and event['active_slot'] == self._public['active_slot']):
                    result = 'confirmed'
        self._last_sequence, self._last_revision = sequence, post['revision']
        self._target, self._state = target, result
        return result

    def finish_unconfirmed(self):
        """Latch timeout/send uncertainty without retrying or undoing assets."""
        if self._state is None:
            self._state = 'unconfirmed'
        return self._state
