"""T1217/T1244 bounded1018/1027: C4 kind2, source85, target85.

Only pure packet/record validation and an immutable operation preimage live here.
The caller owns the shared lock, write/RX floor, entry, actual projection and IO.
Original SynergyItem 080a81b1..080a8243 does not roll back a failed removal.
"""
from copy import deepcopy

from equipment_enchant import enchant_request
from equipment_profiles import profile as equipment_profile

_FIELDS = frozenset(('slot', 'item', 'count', 'option', 'option_level',
                     'duration', 'synergy', 'synergy_level'))
_POCKET_KEYS = frozenset(str(i) for i in range(80))
_CAPABILITY = {'profile_id': 'ordinary-synergy-upgrade-1018-v1',
               'material_item': 1018, 'target_items': [9004], 'quantity': 1,
               'min_level': 1, 'max_level': 24, 'random': True}

_BLESSED_CAPABILITY = {'profile_id': 'blessed-synergy-upgrade-1027-v1',
                       'material_item': 1027, 'target_items': [9003], 'quantity': 1,
                       'min_level': 1, 'max_level': 24, 'random': False}


def synergy_capability(material_item=1018):
    if type(material_item) is not int:
        return None
    if material_item == 1018:
        return deepcopy(_CAPABILITY)
    if material_item == 1027:
        return deepcopy(_BLESSED_CAPABILITY)
    return None


def synergy_capabilities():
    return {'profiles': [synergy_capability(1018), synergy_capability(1027)]}


def _slot(value):
    if type(value) is not int or not 0 <= value < 80:
        raise ValueError('Invalid inventory slot')


def _record(record, slot):
    if (type(slot) is not int or not 0 <= slot < 80
            or type(record) is not dict or set(record) != _FIELDS
            or any(type(v) is not int for v in record.values())
            or record['slot'] != slot):
        return False
    return (0 <= record['item'] <= 0xffff and 0 <= record['count'] <= 0xffff
            and 0 <= record['duration'] <= 0xffffffff
            and all(0 <= record[k] <= 255 for k in
                    ('option', 'option_level', 'synergy', 'synergy_level')))


def synergy_material(record, slot, material_item=1018):
    return (synergy_capability(material_item) is not None
            and _record(record, slot) and record['item'] == material_item
            and 1 <= record['count'] <= 999
            and all(record[k] == 0 for k in _FIELDS - {'slot', 'item', 'count'}))


def synergy_target(record, slot, material_item=1018):
    capability = synergy_capability(material_item)
    if not (capability is not None and _record(record, slot)
            and record['item'] in capability['target_items']
            and record['count'] == 1 and record['duration'] == 0
            and 1 <= record['synergy_level'] <= 24):
        return False
    item = capability['target_items'][0]
    trusted = equipment_profile(item)
    if item == 9003 and (type(trusted) is not dict
            or trusted.get('equip_type') != 14 or trusted.get('require_level') != 140
            or trusted.get('require_type') != 0 or trusted.get('require_value') != 0
            or [trusted.get('block_part'+str(i)) for i in range(2)] != [2, 0]
            or trusted.get('restrict_type') != 2
            or any(trusted.get(k) != 0 for k in ('ech_type6', 'ech_typenum6', 'ech_x6'))):
        return False
    return (type(trusted) is dict and trusted.get('idx') == item
            and trusted.get('type') == 1 and trusted.get('maxCnt') == 0
            and [trusted.get('equip_part'+str(i)) for i in range(3)] == [2 if item == 9003 else 6, 0, 0]
            and trusted.get('duration_type') == 0 and trusted.get('duration') == 0)


def synergy_result(body):
    """Original four-byte C4/result/kind2/target, never old kind0."""
    if (type(body) not in (bytes, bytearray) or len(body) != 4
            or body[0] != 0xc4 or body[1] not in (0, 2, 5, 6) or body[2] != 2):
        raise ValueError('Invalid synergy result type, length, opcode, result or kind')
    _slot(body[3])
    return {'result': body[1], 'target_slot': body[3]}


def _pocket_shape(pocket):
    if (type(pocket) is not dict
            or any(type(k) is not str or k not in _POCKET_KEYS for k in pocket)):
        raise ValueError('Expected a canonical string-keyed pocket')


def _pocket_records(pocket):
    return all(_record(v, int(k)) for k, v in pocket.items())


class SynergyUpgrade:
    def __init__(self, request_id, material_slot, material, target_slot, target, pocket):
        enchant_request(target_slot, material_slot)
        if (type(request_id) is not str or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id)):
            raise ValueError('Invalid request ID')
        _pocket_shape(pocket)
        material_item = material.get('item') if type(material) is dict else None
        if (not synergy_material(material, material_slot, material_item)
                or not synergy_target(target, target_slot, material_item)
                or not _pocket_records(pocket)
                or pocket.get(str(material_slot)) != material
                or pocket.get(str(target_slot)) != target):
            raise ValueError('Expected complete pocket and supported synergy records')
        self._profile = synergy_capability(material_item)
        self._request_id = request_id
        self._material_slot, self._target_slot = material_slot, target_slot
        self._material, self._target = deepcopy(material), deepcopy(target)
        self._before = deepcopy(pocket)
        self._current = deepcopy(pocket)
        self._after = {'material': dict(material, count=material['count']-1)
                       if material['count'] > 1 else None, 'target': None}
        self._observed = {'material': False, 'target': False, 'result': None}
        self._terminal = None

    @property
    def request_id(self):
        return self._request_id

    @property
    def material_slot(self):
        return self._material_slot

    @property
    def target_slot(self):
        return self._target_slot

    def public(self):
        return deepcopy({'kind': 'synergy_upgrade_item', 'request_id': self.request_id,
                         'profile_id': self._profile['profile_id'],
                         'material_slot': self.material_slot, 'material': self._material,
                         'target_slot': self.target_slot, 'target': self._target,
                         'status': self._terminal or 'pending', 'expected_after': self._after,
                         'observed': self._observed})

    def writable(self, pocket):
        """Only the unchanged complete preimage before any result may be sent."""
        try:
            _pocket_shape(pocket)
        except ValueError:
            return False
        return (self._terminal is None and self._observed['result'] is None
                and _pocket_records(pocket) and pocket == self._before)

    def observe(self, pocket, slot=None, full=False):
        if self._terminal is not None:
            return self._terminal
        _pocket_shape(pocket)
        if type(full) is not bool:
            raise ValueError('Invalid full snapshot flag')
        if slot is not None:
            _slot(slot)
        if full:
            return self.finish('unconfirmed')
        if not _pocket_records(pocket):
            return self.finish('conflict')
        if pocket == self._current:
            return None  # Exact duplicate/no-op is never a missing receipt.
        if self._observed['result'] is None:
            return self.finish('conflict')
        name = 'target' if self._observed['material'] else 'material'
        required_slot = self.target_slot if name == 'target' else self.material_slot
        expected = deepcopy(self._current)
        if self._after[name] is None:
            expected.pop(str(required_slot))
        else:
            expected[str(required_slot)] = self._after[name]
        if slot != required_slot or pocket != expected:
            return self.finish('conflict')
        self._current = deepcopy(pocket)
        self._observed[name] = True
        if name == 'target':
            self._terminal = 'confirmed'
        return self._terminal

    def observe_result(self, pocket, result):
        if self._terminal is not None:
            return self._terminal
        _pocket_shape(pocket)
        if (type(result) is not dict or set(result) != {'result', 'target_slot'}
                or type(result['result']) is not int or result['result'] not in (0, 2, 5, 6)):
            raise ValueError('Invalid synergy result observation')
        _slot(result['target_slot'])
        previous = self._observed['result']
        if previous is not None:
            # Keep the actual first result and ordered prefix on contradiction.
            if previous != result or not _pocket_records(pocket) or pocket != self._current:
                return self.finish('conflict')
            return None
        self._observed['result'] = deepcopy(result)
        code = result['result']
        if (result['target_slot'] != self.target_slot
                or code == 2 and (not self._profile['random'] or self._target['synergy_level'] == 1)):
            return self.finish('conflict')
        self._after['target'] = dict(self._target, synergy_level=self._target['synergy_level'] + (1 if code == 0 else -1)) if code in (0, 2) else deepcopy(self._target)
        if not _pocket_records(pocket) or pocket != self._before:
            return self.finish('conflict')
        if code in (5, 6):
            self._terminal = 'rejected'
        return self._terminal

    def finish(self, status):
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Only unresolved terminal outcomes may be forced')
        if self._terminal is None:
            self._terminal = status
        return self._terminal
