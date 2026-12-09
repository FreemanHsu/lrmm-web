"""One bounded revive intent: received absolute BE, then applied owner A4.

No transport, pricing algorithm, asset mutation, retry or persistence claim.
The adapter owns the verified fee, type4 NPC/range, current entry/service,
complete asset snapshots, shared lock, request deduplication and recovery.
"""
import copy
import re

from pet_lifecycle import PetLifecycle
from pet_revive import revive_one_request
from shop import gold_update


def _integer(value, maximum, name):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'Invalid pet revive {name}')


def _request_id(value):
    if (type(value) is not str
            or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value) is None):
        raise ValueError('Invalid pet revive request ID')


def _equal(left, right):
    """Exact JSON comparison, including bool/int and int/float distinctions."""
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return (left.keys() == right.keys()
                and all(type(key) is str and _equal(left[key], right[key])
                        for key in left))
    if type(left) is list:
        return len(left) == len(right) and all(map(_equal, left, right))
    return type(left) in (str, int, bool, type(None)) and left == right


def _snapshot(lifecycle):
    if type(lifecycle) is not PetLifecycle:
        raise ValueError('Pet revive requires an actual PetLifecycle')
    return lifecycle.snapshot()


def _service(value):
    fields = {'service', 'npc', 'mode', 'tax_ratio_raw', 'resource',
              'request_id', 'revision'}
    if type(value) is not dict or set(value) != fields:
        raise ValueError('Invalid pet revive service fields')
    if type(value['service']) is not str or value['service'] != 'pet_revive':
        raise ValueError('Invalid pet revive service kind')
    for field, maximum in (('npc', 63), ('mode', 0), ('tax_ratio_raw', 255),
                           ('resource', 65535), ('revision', 2 ** 53 - 1)):
        _integer(value[field], maximum, field)
    if value['resource'] == 0 or value['revision'] == 0:
        raise ValueError('Invalid pet revive service identity')
    _request_id(value['request_id'])


class PetReviveIntent:
    """Observe every BE and applied owner lifecycle event after the RX floor.

    Inputs are already attributed to one connection/entry by the adapter.
    Replay validates lifecycle transitions, not a server transaction identity.
    A4 has no serial/request ID: unchanged source generation and continuous
    observation are essential. Terminal outcomes latch; real assets must still
    be applied independently, including after timeout or conflict.
    """

    def __init__(self, request_id, pocket_slot, lifecycle, *, expected_source,
                 service, expected_service, fee, gold, sequence):
        _request_id(request_id)
        _service(service)
        _service(expected_service)
        if not _equal(service, expected_service):
            raise ValueError('Pet revive service changed')
        payload = revive_one_request(service['npc'], service['tax_ratio_raw'], pocket_slot)
        _integer(fee, 0xffffffff, 'verified fee')
        _integer(gold, 0xffffffff, 'gold baseline')
        _integer(sequence, 2 ** 53 - 1, 'receive floor')
        initial = _snapshot(lifecycle)
        _integer(initial['epoch'], 2 ** 53 - 1, 'epoch')
        source_key = f'1:{pocket_slot}'
        source = initial['records'].get(source_key)
        if (source is None or initial['retired']
                or not _equal(source, expected_source)):
            raise ValueError('Pet revive source changed or unavailable')
        view, projection = source['projection']['view'], source['projection']
        if (view['storage'] != 1 or view['slot'] != pocket_slot
                or type(view['variant']) is not int or view['variant'] != 1
                or projection['stats_current'] is not True):
            raise ValueError('Pet revive requires current complete variant1 source')
        _integer(view['level'], 65535, 'source level')
        _integer(view['equipment_slots'], 3, 'source equipment slots')
        if (initial['last_sequence'] is None or sequence < initial['last_sequence']
                or fee > gold):
            raise ValueError('Pet revive receive floor or balance conflict')
        self._payload = payload
        self._public = {
            'kind': 'pet_revive', 'request_id': request_id,
            'pocket_slot': pocket_slot, 'source_generation': source['generation'],
            'epoch': initial['epoch'], 'npc': service['npc'],
            'resource': service['resource'], 'tax_ratio_raw': service['tax_ratio_raw'],
            'service_request_id': service['request_id'],
            'service_revision': service['revision'], 'fee': fee, 'gold_before': gold,
        }
        self._source_key, self._source = source_key, source
        self._last, self._sequence, self._gold = initial, sequence, gold
        self._gold_observed, self._state = False, None

    @property
    def payload(self):
        """Validated immutable 9F bytes; access is neither sending nor approval."""
        return self._payload

    def public(self):
        """Frozen intent metadata, never an invented post-payment balance."""
        return copy.deepcopy(self._public)

    def observe(self, body, before, after, epoch, sequence, *, gold_before, gold_after):
        """Return None/confirmed/conflict; malformed fresh input raises atomically.

        For BE supply unchanged lifecycle before/after plus the real balance
        transition. For owner events supply actual lifecycle versions and the
        observed balance. Same receive event/old epoch is ignored; a fresh
        equal BE remains a real absolute-value observation, not a second debit.
        """
        if self._state is not None:
            return self._state
        _integer(epoch, 2 ** 53 - 1, 'epoch')
        _integer(sequence, 2 ** 53 - 1, 'sequence')
        if epoch != self._public['epoch'] or sequence <= self._sequence:
            return None
        _integer(gold_before, 0xffffffff, 'gold before')
        _integer(gold_after, 0xffffffff, 'gold after')
        pre, post = _snapshot(before), _snapshot(after)
        if (pre['epoch'] != epoch or post['epoch'] != epoch
                or pre['last_sequence'] is None or pre['last_sequence'] >= sequence
                or pre['revision'] < self._last['revision']
                or pre['last_sequence'] < self._last['last_sequence']
                or ((pre['last_sequence'] == self._last['last_sequence'])
                    != (pre['revision'] == self._last['revision']))):
            raise ValueError('Invalid pet revive lifecycle context')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid pet revive observation packet')
        body = bytes(body)
        is_gold = body[0] == 0xbe
        if is_gold:
            if gold_update(body) != gold_after or pre != post:
                raise ValueError('Pet revive BE does not match applied transition')
        else:
            replay = copy.copy(before)
            replay.apply(body, epoch, sequence)
            if replay.snapshot() != post:
                raise ValueError('Pet revive packet does not match lifecycle transition')

        result, observed = None, self._gold_observed
        if (pre != self._last or pre['records'].get(self._source_key) != self._source
                or gold_before != self._gold):
            result = 'conflict'
        elif is_gold:
            expected = self._public['gold_before'] - self._public['fee']
            if gold_after == expected:
                observed = True  # Includes fee0, but only on an actual BE.
            elif gold_after != self._public['gold_before'] or observed:
                result = 'conflict'
            # Unchanged BE before a positive debit is not a refusal or proof.
        elif gold_after != gold_before:
            result = 'conflict'
        elif body[0] == 0xa4:
            result = ('confirmed' if observed and body[1] == self._public['pocket_slot']
                      else 'conflict')
        elif post['records'].get(self._source_key) != self._source:
            result = 'conflict'
        self._last, self._sequence, self._gold = post, sequence, gold_after
        self._gold_observed, self._state = observed, result
        return result

    def finish_unconfirmed(self):
        """Latch send/timeout/disconnect uncertainty without retry or rollback."""
        if self._state is None:
            self._state = 'unconfirmed'
        return self._state
