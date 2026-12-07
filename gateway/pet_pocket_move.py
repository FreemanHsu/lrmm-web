"""Bounded pocket move/swap evidence from actual ordered owner 67/91 packets.

Only unchanged full packet records are supported. No transport, optimistic
mutation, synthetic record, time calculation, rejection ACK or save claim.
The adapter owns complete entry/owner context and exclusive asset operations.
"""
import copy
import re

from pet_control import parse_pet_control
from pet_lifecycle import PetLifecycle


def _integer(value, name):
    if type(value) is not int:
        raise ValueError(f'Invalid pet pocket move {name}')


def _snapshot(lifecycle):
    if type(lifecycle) is not PetLifecycle:
        raise ValueError('Pet pocket move requires an actual PetLifecycle')
    return lifecycle.snapshot()


def _packet_record(record):
    projection = record['projection']
    view, origin = projection['view'], projection['origin']
    if (projection['provenance'] != 'packet' or projection['revision'] != 0
            or not projection['stats_current'] or view['variant'] not in (0, 1)
            or type(view['equipment_slots']) is not int
            or not 0 <= view['equipment_slots'] <= 3
            or origin['storage'] != 1 or view['storage'] != 1
            or origin['slot'] != view['slot']):
        raise ValueError('Unsupported pet pocket move record profile')
    return bytes.fromhex(origin['record_hex'])


def _distinguishing_bytes(raw):
    # Time fields can change on refresh; never use them to disambiguate an
    # otherwise indistinguishable swap from a failure's unchanged enumeration.
    return raw[2:92] + raw[100:104] + raw[108:110] + raw[114:116]


class PetPocketMove:
    """One immutable intent plus a terminal-latching observation accumulator.

    Empty target: source 91 then target 67. Occupied target: source 67 carrying
    the old target, then target 67 carrying the old source. Both fresh records
    must match all 118 non-address bytes, including all time/equipment fields.
    No inferred identity exists beyond this bounded observation. Same visible
    pets, derived projections and changing time fields remain unsupported.
    """

    def __init__(self, request_id, source_slot, target_slot, lifecycle):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid pet pocket move request ID')
        for value in (source_slot, target_slot):
            _integer(value, 'slot')
            if not 0 <= value < 20:
                raise ValueError('Invalid pet pocket move slot')
        if source_slot == target_slot:
            raise ValueError('Pet pocket move requires distinct slots')
        initial = _snapshot(lifecycle)
        source_key, target_key = f'1:{source_slot}', f'1:{target_slot}'
        source, target = (initial['records'].get(key) for key in (source_key, target_key))
        if source is None or initial['retired']:
            raise ValueError('Pet pocket move source or retired conflict')
        source_raw = _packet_record(source)
        target_raw = None if target is None else _packet_record(target)
        if (target_raw is not None
                and _distinguishing_bytes(source_raw) == _distinguishing_bytes(target_raw)):
            raise ValueError('Indistinguishable pet pocket swap is unsupported')
        self._public = {'kind': 'pet_pocket_move', 'request_id': request_id,
                        'source_slot': source_slot, 'target_slot': target_slot,
                        'source_generation': source['generation'],
                        'target_generation': None if target is None else target['generation'],
                        'epoch': initial['epoch']}
        self._payload = bytes((0x83, 1, source_slot, target_slot))
        self._keys = (source_key, target_key)
        self._original = (source, target)
        self._raw = (source_raw, target_raw)
        self._positions = (source, target)
        self._last = initial
        self._stage, self._state = 0, None

    @property
    def payload(self):
        return self._payload

    def public(self):
        return copy.deepcopy(self._public)

    def observe(self, body, before, after, epoch, sequence):
        """Observe every applied lifecycle body; None/confirmed/conflict only.

        Exact replay authenticates the supplied before/after transition; it
        does not authenticate server identity. Invalid fresh input raises
        atomically. Stale epoch/sequence is ignored before parsing. Skipped
        lifecycle revisions and same-byte replacement generations conflict.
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
            raise ValueError('Invalid pet pocket move lifecycle context')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid pet pocket move packet')
        body = bytes(body)
        event = None if body[0] == 0x67 else parse_pet_control(body)
        replay = copy.copy(before)
        replay.apply(body, epoch, sequence)
        if replay.snapshot() != post:
            raise ValueError('Pet pocket move packet does not match lifecycle transition')

        positions, stage, result = list(self._positions), self._stage, None
        if (pre != self._last
                or any(pre['records'].get(k) != v for k, v in zip(self._keys, positions))):
            result = 'conflict'
        else:
            key = None
            if body[0] == 0x67:
                key = f'{body[1]}:{body[2]}'
            elif event['opcode'] == 0x91:
                key = f"1:{event['pocket_slot']}"
            if key in self._keys:
                expected_key = self._keys[stage]
                expected_raw = self._raw[1 - stage]
                received = post['records'].get(key)
                if key != expected_key:
                    result = 'conflict'
                elif expected_raw is None:
                    if body[0] != 0x91 or received is not None:
                        result = 'conflict'
                elif (body[0] != 0x67 or body[3:] != expected_raw[2:]
                      or received is None):
                    result = 'conflict'
                if result is None:
                    positions[stage] = received
                    stage += 1
                    if stage == 2:
                        result = 'confirmed'
            if any(post['records'].get(k) != v for k, v in zip(self._keys, positions)):
                result = 'conflict'
        self._positions, self._stage = tuple(positions), stage
        self._last, self._state = post, result
        return result

    def finish_unconfirmed(self):
        """Latch disconnect/timeout uncertainty; never retry or undo assets."""
        if self._state is None:
            self._state = 'unconfirmed'
        return self._state
