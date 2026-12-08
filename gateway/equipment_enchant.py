"""Original 875/311/319 enchant codecs and three-receipt, same-session intent.

The caller owns the shared economic lock, request history, write/RX floor,
epoch/entry ownership and actual 85 projection. No transport, world mutation,
retry, optimistic assets or recovered-snapshot acknowledgement lives here.
"""
from copy import deepcopy

from enchant_profiles import enchant_capability, enchant_target, ordinary_record

_POCKET_KEYS = frozenset(str(i) for i in range(80))


def _slot(value):
    if type(value) is not int or not 0 <= value < 80:
        raise ValueError('Invalid inventory slot')


def enchant_request(target_slot, material_slot):
    """Original C3 kind0: target precedes material; one material is consumed."""
    _slot(target_slot)
    _slot(material_slot)
    if target_slot == material_slot:
        raise ValueError('Enchant requires different inventory slots')
    return bytes((0xC3, 0, target_slot, material_slot))


def enchant_result(body):
    """Strict item C4 success (4B), refusal or consumed random failure (3B)."""
    if type(body) not in (bytes, bytearray) or len(body) not in (3, 4):
        raise ValueError('Invalid enchant result type or length')
    if body[0] != 0xC4 or body[2] != 0:
        raise ValueError('Invalid enchant result opcode or kind')
    if body[1] in (0, 2, 3, 4) and len(body) == 3:
        return {'result': body[1], 'target_slot': None}
    if body[1] == 1 and len(body) == 4:
        _slot(body[3])
        return {'result': 1, 'target_slot': body[3]}
    raise ValueError('Invalid enchant result value or length')


class EquipmentEnchant:
    def __init__(self, request_id, material_slot, material, target_slot, target):
        enchant_request(target_slot, material_slot)
        if (type(request_id) is not str or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_')
                           for c in request_id)):
            raise ValueError('Invalid request ID')
        if (not ordinary_record(material, material_slot, material=True)
                or not enchant_target(target, target_slot, material['item'])):
            raise ValueError('Expected supported ordinary enchant records')
        self._request_id = request_id
        self._material_slot, self._target_slot = material_slot, target_slot
        self._material, self._target = deepcopy(material), deepcopy(target)
        self._profile = enchant_capability(material['item'])
        self._random_target_seen = set()
        self._random_target_changed = None
        self._after = {
            'material': (dict(material, count=material['count'] - 1)
                         if material['count'] > 1 else None),
            'target': dict(target, option=self._profile['option'],
                           option_level=self._profile['option_level']),
        }
        self._observed = {'material': False, 'target': False, 'result': None}
        self._changed = {'material': False, 'target': False}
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
        return deepcopy({
            'kind': 'enchant_item', 'request_id': self.request_id,
            'profile_id': self._profile['profile_id'],
            'material_slot': self.material_slot, 'material': self._material,
            'target_slot': self.target_slot, 'target': self._target,
            'status': self._terminal or 'pending', 'expected_after': self._after,
            'observed': self._observed,
        })

    @staticmethod
    def _validate_pocket(pocket):
        if type(pocket) is not dict:
            raise ValueError('Expected a string-keyed pocket')
        if any(type(key) is not str or key not in _POCKET_KEYS for key in pocket):
            raise ValueError('Invalid pocket slot key')

    def _asset_state(self, pocket, name, slot, before):
        key = str(slot)
        if key not in pocket:
            return 'after' if self._after[name] is None else 'conflict'
        record = pocket[key]
        # Exact field types prevent bool/float equality from forging a receipt.
        if (type(record) is not dict or set(record) != set(before)
                or any(type(value) is not int for value in record.values())):
            return 'conflict'
        if record == before:
            return 'before'
        if record == self._after[name]:
            return 'after'
        return 'conflict'

    def _states(self, pocket):
        return {
            'material': self._asset_state(pocket, 'material', self.material_slot,
                                          self._material),
            'target': self._asset_state(pocket, 'target', self.target_slot,
                                        self._target),
        }

    def _advance(self, states, slot=None, result=None):
        if result is not None:
            previous = self._observed['result']
            self._observed['result'] = deepcopy(result)
            if previous is not None and previous != result:
                self._terminal = 'conflict'
                return self._terminal
        if any(state == 'conflict' or (self._changed[name] and state != 'after')
               for name, state in states.items()):
            self._terminal = 'conflict'
            return self._terminal
        for name, source_slot in (('material', self.material_slot),
                                  ('target', self.target_slot)):
            if states[name] == 'after':
                self._changed[name] = True
                if slot == source_slot:
                    self._observed[name] = True
        receipt = self._observed['result']
        if receipt is not None:
            if receipt['result'] == 0:
                self._terminal = 'conflict' if any(self._changed.values()) else 'rejected'
            elif receipt['target_slot'] != self.target_slot:
                self._terminal = 'conflict'
            elif self._observed['material'] and self._observed['target']:
                self._terminal = 'confirmed'
        return self._terminal

    def observe(self, pocket, slot=None, full=False):
        """A projected actual 85 supplies only its own slot's evidence."""
        if self._terminal is not None:
            return self._terminal
        self._validate_pocket(pocket)
        if type(full) is not bool:
            raise ValueError('Invalid full snapshot flag')
        if slot is not None:
            _slot(slot)
        if full:
            self._terminal = 'unconfirmed'
            return self._terminal
        if self._profile['random']:
            return self._advance_random(pocket, slot=slot)
        return self._advance(self._states(pocket), slot=slot)

    def observe_result(self, pocket, result):
        """Accept a strict decoded, currently attributable C4 item receipt."""
        if self._terminal is not None:
            return self._terminal
        self._validate_pocket(pocket)
        if (type(result) is not dict or set(result) != {'result', 'target_slot'}
                or type(result['result']) is not int or result['result'] not in (0, 1, 2, 3, 4)):
            raise ValueError('Invalid enchant result observation')
        if result['result'] != 1:
            if result['target_slot'] is not None:
                raise ValueError('Non-success must not contain a target slot')
        else:
            _slot(result['target_slot'])
        if self._profile['random']:
            return self._advance_random(pocket, result=result)
        if result['result'] not in (0, 1):
            self._terminal = 'conflict'
            return self._terminal
        return self._advance(self._states(pocket), result=result)

    def _advance_random(self, pocket, slot=None, result=None):
        """Match actual result and both85 receipts, including unchanged target85.

        311 result2 consumes material while retaining the target. Result3 also
        destroys201(rank3);5910(rank0 without rank row) cannot take that branch.
        319 upgrades only201 from1/1 to1/2; result4 clears its option to0/0.
        C4 result0 remains a refusal without consumption. A new68 never supplies
        a receipt; duplicates cannot turn unknown or confirmed into a new action.
        """
        if result is not None:
            old = self._observed['result']
            self._observed['result'] = deepcopy(result)
            if old is not None and old != result:
                return self.finish('conflict')
        material = self._asset_state(pocket, 'material', self.material_slot, self._material)
        target = pocket.get(str(self.target_slot))
        success = dict(self._target, option=self._profile['option'],
                       option_level=self._profile['option_level'])
        cleared = dict(self._target, option=0, option_level=0)
        upgrade = self._profile['material_item'] == 319
        if str(self.target_slot) not in pocket:
            target_state = 'destroyed' if self._target['item'] == 201 else 'conflict'
        elif (type(target) is not dict or set(target) != set(self._target)
                or any(type(v) is not int for v in target.values())):
            target_state = 'conflict'
        else:
            target_state = ('before' if target == self._target else
                            'success' if target == success else
                            'cleared' if upgrade and target == cleared else 'conflict')
        if (material == 'conflict' or target_state == 'conflict'
                or self._changed['material'] and material != 'after'
                or self._random_target_changed is not None and target_state != self._random_target_changed):
            return self.finish('conflict')
        if material == 'after':
            self._changed['material'] = True
            if slot == self.material_slot:self._observed['material'] = True
        if target_state != 'before':
            self._random_target_changed = target_state
            self._changed['target'] = True
        if slot == self.target_slot:self._random_target_seen.add(target_state)
        receipt = self._observed['result']
        if receipt is None:
            # A before-image85 cannot predict a random failure result.
            self._observed['target'] = target_state != 'before' and target_state in self._random_target_seen
            return None
        code = receipt['result']
        if code == 0:
            self._terminal = 'conflict' if any(self._changed.values()) else 'rejected'
            return self._terminal
        if (code == 1 and receipt['target_slot'] != self.target_slot
                or code == 3 and self._target['item'] != 201
                or code == 4 and not upgrade):
            return self.finish('conflict')
        expected_state = {1:'success', 2:'before', 3:'destroyed', 4:'cleared'}[code]
        self._after['target'] = deepcopy({1:success, 2:self._target, 3:None, 4:cleared}[code])
        if target_state not in ('before', expected_state):
            return self.finish('conflict')
        self._observed['target'] = target_state == expected_state and expected_state in self._random_target_seen
        if self._observed['material'] and self._observed['target']:
            self._terminal = 'confirmed'
        return self._terminal

    def finish(self, status):
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Only unresolved terminal outcomes may be forced')
        if self._terminal is None:
            self._terminal = status
        return self._terminal
