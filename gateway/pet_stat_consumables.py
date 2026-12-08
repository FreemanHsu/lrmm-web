"""T743/T854 ordinary item -> own active pet, pure profiles and observation only.

The adapter owns owner/context identity, complete authoritative pet projection,
shared asset lock/ID deduplication, successful write guard, and the RX barrier.
It must invalidate before removal/replacement/death, disconnect or entry change.
Only actual current 85/BD packets belong here; recovery never acknowledges use.
"""
import copy

from consumable_profiles import consumable_profile, ordinary_consumable
from delayed_consumable_provider import profile as delayed_profile

PROFILE_ID = 'ordinary-own-active-pet-stat-zero-delay-v1'
ITEMS = (3704, 3705, 8101, 8127, 8143, 8144, 8205, 8344, 8345, 9391)
DELAYED_PROFILE_ID = 'ordinary-own-active-pet-stat-delayed-v1'
# T853 approved this exact T849 subset; future character IDs are not pet approval.
DELAYED_ITEMS = (
    164, 165, 166, 167, 168, 169, 186, 187, 299, 301, 302, 303, 304, 305,
    306, 307, 308, 1191, 1192, 1196, 4272, 4273, 4336, 4337, 4338, 4339,
    4366, 4367, 4368, 4370, 4372, 4373, 4374, 4375, 4376, 4377, 4378,
    4379, 4380, 4381, 5900, 5901, 5902, 5903, 8227, 8228, 8254, 8255,
    8585, 8617, 8618, 8619, 8620, 8659, 8660, 8661,
)


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def pet_consumable_profile(item):
    """Explicit old ten and trusted delayed56; never inherit future profiles."""
    if type(item) is not int:
        return None
    if item in DELAYED_ITEMS:
        result = delayed_profile(item)
        if result is None:
            return None
        result = copy.deepcopy(result)
        result.update(profile_id=DELAYED_PROFILE_ID, target='own_active_pet')
        result['evidence'].update(
            pet_source='T853 pinned own-active-pet branch and 56 original target rows',
            pet_scope_evidence='docs/tasks/T853-delayed-pet-scope.md',
            live_pet_use_verified=False,
        )
        return result
    if item not in ITEMS:
        return None
    result = consumable_profile(item)
    result.update(profile_id=PROFILE_ID, target='own_active_pet')
    result['evidence'] = {
        'source': 'T743 pinned own-active-pet branch and ten original item rows',
        'live_pet_use_verified': False,
    }
    return result


def pet_consumable_profiles():
    return [pet_consumable_profile(item) for item in (*ITEMS, *DELAYED_ITEMS)]


def pet_stat_use_request(source, slot):
    """84 + source inventory slot + OWN ACTIVE slot, not pocket/resource/entity."""
    if not _integer(source, 0, 79) or not _integer(slot, 0, 2):
        raise ValueError('Invalid pet consumable inventory or active slot')
    return bytes((0x84, source, slot))


def _target(target):
    if (type(target) is not dict or set(target) != {'slot', 'generation', 'resource'}
            or not _integer(target['slot'], 0, 2)
            or not _integer(target['generation'], 1)
            or not _integer(target['resource'], 1, 65535)):
        raise ValueError('Invalid current active pet identity')


class PetStatItemUse:
    """Exact source85 decrement and target-generation stat BD, in either order.

An unchanged/full stat can count; no asserted causal delta or local stat write.
The original server tests explicit death status, not HP > 0. This finite model
supports status0 (including HP0) only. Unknown statuses are not assumed alive.
All outcomes latch, and a shared sequence watermark rejects stale/duplicate RX.
"""
    def __init__(self, request_id, source, item, *, target, pet, barrier):
        if (type(request_id) is not str or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id)):
            raise ValueError('Invalid pet consumable request ID')
        _target(target)
        pet_stat_use_request(source, target['slot'])
        if (ordinary_consumable(item, source) is None
                or pet_consumable_profile(item['item']) is None):
            raise ValueError('Expected complete ordinary pet consumable source')
        if (type(pet) is not dict
                or set(pet) != {'status', 'hp', 'mp', 'max_hp', 'max_mp'}
                or any(type(v) is not int for v in pet.values())
                or pet['status'] != 0
                or not 0 <= pet['hp'] <= pet['max_hp'] <= 65535
                or pet['max_hp'] == 0
                or not 0 <= pet['mp'] <= pet['max_mp'] <= 65535):
            raise ValueError('Expected current status0 pet and complete HP/MP')
        if not _integer(barrier, 0):
            raise ValueError('Invalid pet consumable RX barrier')
        self._request_id = request_id
        self._source = source
        self._item = copy.deepcopy(item)
        self._target = copy.deepcopy(target)
        self._pet = copy.deepcopy(pet)
        self._profile = pet_consumable_profile(item['item'])
        self._sequence = barrier
        self._status = 'pending'
        self._consumed = False
        self._value = None

    @property
    def request_id(self):
        return self._request_id

    @property
    def source(self):
        return self._source

    def public(self):
        profile = self._profile
        before, maximum = self._pet[profile['stat']], self._pet[profile['maximum_stat']]
        return copy.deepcopy({
            'kind': 'use_pet_stat', 'request_id': self._request_id,
            'source_slot': self._source, 'item': self._item,
            'target': self._target, 'pet_before': self._pet,
            'profile_id': profile['profile_id'], 'stat': profile['stat'],
            'stat_index': profile['stat_index'], 'status': self._status,
            'state_before': {'before': before, 'maximum': maximum,
                             'expected_after': min(maximum, 65535, before + profile['amount'])},
            'observed': {'source': self._consumed, 'stat': self._value is not None,
                         'value': self._value},
        })

    def _fresh(self, sequence):
        if not _integer(sequence, 0):
            raise ValueError('Invalid pet consumable receive sequence')
        return sequence > self._sequence

    def _source_result(self, pocket):
        if type(pocket) is not dict:
            return 'conflict'
        key = str(self._source)
        if key not in pocket:
            return 'consumed' if self._item['count'] == 1 else 'conflict'
        current = pocket[key]
        if (type(current) is not dict or set(current) != set(self._item)
                or any(type(v) is not int for v in current.values())):
            return 'conflict'
        if current == self._item:
            return 'unchanged'
        if self._item['count'] > 1 and current == dict(self._item, count=self._item['count'] - 1):
            return 'consumed'
        return 'conflict'

    def _result(self, pocket):
        source = self._source_result(pocket)
        if source == 'conflict' or self._consumed and source != 'consumed':
            self._status = 'conflict'
        elif self._consumed and self._value is not None:
            self._status = 'confirmed'
        return None if self._status == 'pending' else self._status

    def _opcode(self, opcode, expected, sequence):
        if type(opcode) is not int:
            raise ValueError('Invalid pet consumable evidence opcode')
        if opcode in (0x67, 0x68, 0xBC):
            self._sequence = sequence
            return self.finish('unconfirmed')
        if opcode != expected:
            raise ValueError('Expected actual source85 or petBD evidence')
        return None

    def observe_source(self, pocket, slot, sequence, *, opcode):
        """Caller supplies authoritative inventory AFTER a real applied 85."""
        if self._status != 'pending':
            return self._status
        if not self._fresh(sequence):
            return None
        result = self._opcode(opcode, 0x85, sequence)
        if result:
            return result
        if not _integer(slot, 0, 79):
            raise ValueError('Invalid observed inventory slot')
        self._sequence = sequence
        if slot == self._source:
            source = self._source_result(pocket)
            if source == 'consumed':
                self._consumed = True
        return self._result(pocket)

    def observe_pet_stat(self, pocket, target, index, value, sequence, *, opcode):
        """Only current own-pet BD; caller resolves its local lifecycle identity.

        A different generation/resource in the selected slot ends this window.
        Other slots/stat indices advance RX but cannot supply the required stat.
        """
        if self._status != 'pending':
            return self._status
        if not self._fresh(sequence):
            return None
        result = self._opcode(opcode, 0xBD, sequence)
        if result:
            return result
        _target(target)
        if not _integer(index, 0, 13) or not _integer(value, 0, 65535):
            raise ValueError('Invalid absolute pet stat observation')
        self._sequence = sequence
        if target['slot'] == self._target['slot']:
            if target != self._target:
                return self.finish('unconfirmed')
            if index == self._profile['stat_index']:
                self._value = value
        return self._result(pocket)

    def finish(self, status):
        """Invalidation/timeout never retries or promotes incomplete evidence."""
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid pet consumable finish status')
        if self._status == 'pending':
            self._status = status
        return self._status
