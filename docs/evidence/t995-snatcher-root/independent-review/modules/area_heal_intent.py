"""Pure area-heal evidence for a frozen owner and own active-pet context.

The session owns epoch, lifecycle, current level, write barrier, shared lock,
cooldown and recovery. It must finish on any frozen identity change, before
routing further stats. Only successfully projected current BC/BD are inputs;
fresh entry/recovery snapshots cannot fill old evidence. This class never
projects HP, estimates net healing, sends, retries, or grants permission.
"""
import copy

from area_heal_profiles import validated_profile


_SAFE_INTEGER = 2 ** 53 - 1
_IDENTITY = {'kind', 'id', 'generation', 'resource'}


def _integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def _fields(value, bounds):
    return isinstance(value, dict) and all(
        _integer(value.get(key), *limits) for key, limits in bounds.items())


def _identity(value, source_id):
    if (type(value) is not dict or set(value) != _IDENTITY
            or not _integer(value['kind'], 0, 3)
            or not _integer(value['id'], 0, 1023) or value['id'] != source_id):
        return False
    if value['kind'] == 3:
        return (_integer(value['generation'], 0, 0)
                and _integer(value['resource'], 0, 0))
    return (_integer(value['generation'], 1, _SAFE_INTEGER)
            and _integer(value['resource'], 1, 65535))


class AreaHeal:
    """Require actual95 list, adjacent MP debit and each listed own row's HP.

    Pre-95 HP is retained; other frozen objects need no HP if absent from95.
    All channels share one RX watermark. Bad fresh input raises atomically,
    valid unrelated input consumes its sequence, and terminal receipts latch.
    """

    def __init__(self, request_id, target, before_mp, barrier, *, source_id,
                 owned_targets, profile):
        self._profile = validated_profile(profile)
        if (not isinstance(request_id, str) or not 1 <= len(request_id) <= 80
                or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id)):
            raise ValueError('Invalid area-heal request ID')
        if not _integer(source_id, 0, 1023):
            raise ValueError('Invalid area-heal source ID')
        if not _identity(target, source_id):
            raise ValueError('Invalid area-heal target')
        if type(owned_targets) is not list or not 1 <= len(owned_targets) <= 4:
            raise ValueError('Invalid area-heal owned targets')
        owned = {}
        for item in owned_targets:
            if type(item) is not dict or set(item) != _IDENTITY | {'hp', 'max_hp'}:
                raise ValueError('Invalid area-heal owned target')
            identity = {k: item[k] for k in _IDENTITY}
            if (not _identity(identity, source_id) or item['kind'] in owned
                    or not _integer(item['max_hp'], 1, 65535)
                    or not _integer(item['hp'], 0, item['max_hp'])):
                raise ValueError('Invalid area-heal owned target')
            owned[item['kind']] = copy.deepcopy(item)
        if (3 not in owned or target['kind'] not in owned
                or any(owned[target['kind']][k] != target[k] for k in _IDENTITY)):
            raise ValueError('Invalid area-heal frozen center or self')
        if not _integer(before_mp, self._profile['mp_cost'], 65535):
            raise ValueError('Invalid area-heal MP preimage')
        if not _integer(barrier, 0):
            raise ValueError('Invalid area-heal sequence barrier')
        self.request_id = request_id
        self._target = copy.deepcopy(target)
        self._source_id = source_id
        self._owned = owned
        self._hp_observed = set()
        self._before_mp = self._last_mp = before_mp
        self._last_sequence = barrier
        self._state = 'pending'
        self._mp_observed = False
        self._area_observed = False
        self._rows = []
        self._raw_result = None

    def _public_rows(self):
        results = []
        for row in self._rows:
            target = (self._owned.get(row['kind'])
                      if row['id'] == self._source_id else None)
            results.append(row | {
                'target': {k: target[k] for k in _IDENTITY} if target else None,
                'hp_observed': row['kind'] in self._hp_observed if target else None})
        return results

    def public(self):
        result = dict(kind='area_heal', request_id=self.request_id, skill=12,
                      level=self._profile['level'], target=self._target,
                      expected={'mp': self._before_mp, 'cost': self._profile['mp_cost']},
                      status=self._state, mp_observed=self._mp_observed,
                      area_observed=self._area_observed, results=self._public_rows())
        if self._raw_result is not None:
            result['raw_result'] = self._raw_result
        return copy.deepcopy(result)

    def _new_event(self, seq):
        if not _integer(seq, 0):
            raise ValueError('Invalid area-heal receive sequence')
        return seq > self._last_sequence

    @staticmethod
    def _validate_stats(values):
        if not isinstance(values, dict) or any(
                not _integer(index, 0, 13) or not _integer(value, 0, 65535)
                for index, value in values.items()):
            raise ValueError('Invalid area-heal stat observation')

    def _result(self):
        if (self._state == 'pending' and self._mp_observed and self._area_observed
                and all(row['id'] != self._source_id or row['kind'] in self._hp_observed
                        for row in self._rows)):
            self._state = 'confirmed'
        return None if self._state == 'pending' else self._state

    def observe_owner_stats(self, values, seq):
        """Observe both HP and MP of the same BC atomically at its one seq."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        self._validate_stats(values)
        if 10 in values and values[10] > self._owned[3]['max_hp']:
            raise ValueError('Invalid area-heal owner HP observation')
        self._last_sequence = seq
        if 10 in values:
            self._hp_observed.add(3)
        if 11 in values:
            self._mp_observed |= self._last_mp - values[11] == self._profile['mp_cost']
            self._last_mp = values[11]
        return self._result()

    def observe_pet_stats(self, slot, generation, values, seq):
        """Only current own-pet projection; foreign same-slot stats never route here."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        if not _integer(slot, 0, 2) or not _integer(generation, 1, _SAFE_INTEGER):
            raise ValueError('Invalid area-heal pet observation')
        self._validate_stats(values)
        target = self._owned.get(slot)
        matches = target is not None and generation == target['generation']
        if matches and 10 in values and values[10] > target['max_hp']:
            raise ValueError('Invalid area-heal pet HP observation')
        self._last_sequence = seq
        if target is not None and not matches:
            self._state = 'unconfirmed'
        elif matches and 10 in values:
            self._hp_observed.add(slot)
        return self._result()

    def observe_area(self, parsed95, seq):
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        bounds = {'source_kind': (0, 4), 'source_id': (0, 8191),
                  'target_kind': (0, 4), 'target_id': (0, 65535),
                  'raw_result': (0, 255), 'skill': (1, 31), 'level': (0, 255)}
        row_bounds = {'kind': (0, 4), 'id': (0, 8191),
                      'raw_result': (0, 255), 'value': (0, 65535)}
        if (not _fields(parsed95, bounds) or type(parsed95.get('results')) is not list
                or len(parsed95['results']) > 65535
                or any(not _fields(row, row_bounds) for row in parsed95['results'])):
            raise ValueError('Invalid parsed area-heal result')
        rows = [{key: row[key] for key in row_bounds} for row in parsed95['results']]
        self._last_sequence = seq
        if not (parsed95['source_kind'] == 3 and parsed95['source_id'] == self._source_id
                and parsed95['target_kind'] == self._target['kind']
                and parsed95['target_id'] == self._target['id']
                and parsed95['skill'] == 12 and parsed95['level'] == self._profile['level']):
            return None
        result = parsed95['raw_result']
        ambiguous = (result != 1 or any(row['raw_result'] != 1 or row['kind'] == 4 for row in rows)
                     or len({(r['kind'], r['id']) for r in rows}) != len(rows)
                     or any(r['id'] == self._source_id and r['kind'] not in self._owned
                            for r in rows))
        changed = self._area_observed and rows != self._rows
        self._raw_result = result
        self._rows = rows
        if ambiguous or changed:
            self._state = 'unconfirmed'
        else:
            self._area_observed = True
        return self._result()

    def observe_alarm(self, parsed99, seq):
        """Only known early refusals 2/4/6; successful95 never needs a99."""
        if self._state != 'pending':
            return self._state
        if not self._new_event(seq):
            return None
        bounds = {'caster_kind': (0, 3), 'target_kind': (0, 4),
                  'target_id': (0, 1023), 'skill': (1, 31), 'raw_result': (0, 255)}
        if not _fields(parsed99, bounds):
            raise ValueError('Invalid parsed area-heal alarm')
        self._last_sequence = seq
        if not (parsed99['caster_kind'] == 3 and parsed99['target_kind'] == self._target['kind']
                and parsed99['target_id'] == self._target['id'] and parsed99['skill'] == 12):
            return None
        self._raw_result = parsed99['raw_result']
        if self._raw_result in (2, 4, 6):
            self._state = ('conflict' if self._mp_observed or self._area_observed
                           else 'rejected')
        else:
            self._state = 'unconfirmed'
        return self._result()

    def finish(self, status):
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid area-heal finish status')
        self._state = status
        return self._state
