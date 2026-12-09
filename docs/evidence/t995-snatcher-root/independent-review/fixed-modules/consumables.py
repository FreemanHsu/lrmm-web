"""Single-use ordinary 3704 HP potion intent, without transport or world writes.

See docs/research/hp-item-use.md. Confirmation describes observed pocket/HP
state; the wire protocol has no transaction ID proving precise causality.
"""
import copy


def hp_use_request(slot: int) -> bytes:
    """Encode opcode 0x84 for the fixed character target (3)."""
    if type(slot) is not int or not 0 <= slot < 80:
        raise ValueError('Invalid inventory slot')
    return bytes((0x84, slot, 3))


class HpItemUse:
    """Observe authoritative updates applied by the caller to a string-keyed pocket.

    Only a source-slot update or full snapshot establishes source observation.
    The caller supplies character HP events through observe_hp. Neither method
    changes inventory or HP, and unchanged/full HP is not a rejection signal.
    Epoch, request-ID validation/deduplication, locking and recovery belong to
    the caller; discard this intent when the session changes or it completes.
    """
    _ZERO_FIELDS = ('duration', 'option', 'option_level', 'synergy', 'synergy_level')
    _FIELDS = ('slot', 'item', 'count', *_ZERO_FIELDS)

    @classmethod
    def _valid_item(cls, item, source):
        return (
            isinstance(item, dict)
            and set(item) == set(cls._FIELDS)
            and all(type(item[field]) is int for field in cls._FIELDS)
            and item['slot'] == source
            and item['item'] == 3704
            and 1 <= item['count'] <= 999
            and all(item[field] == 0 for field in cls._ZERO_FIELDS)
        )

    def __init__(self, request_id, source, item):
        hp_use_request(source)
        if not self._valid_item(item, source):
            raise ValueError('Expected an ordinary 3704 HP potion source record')
        self.request_id = copy.deepcopy(request_id)
        self.source = source
        self._item = copy.deepcopy(item)
        self.observed_slot: bool = False
        self.hp_value: int | None = None

    def public(self) -> dict:
        """Return isolated request fields, stable across observation events."""
        return copy.deepcopy({
            'kind': 'use_hp',
            'request_id': self.request_id,
            'source_slot': self.source,
            'item': self._item,
        })

    def _result(self, pocket):
        if not self.observed_slot:
            return None
        current = pocket.get(str(self.source))
        if current is None:
            if self._item['count'] != 1:
                return 'conflict'
        else:
            if not self._valid_item(current, self.source):
                return 'conflict'
            if current['count'] == self._item['count']:
                return None
            if current['count'] != self._item['count'] - 1:
                return 'conflict'
        return 'confirmed' if self.hp_value is not None else None

    def observe(self, pocket: dict, slot: int | None = None,
                full: bool = False) -> str | None:
        if full is not True and not (type(slot) is int and slot == self.source):
            return None
        self.observed_slot = True
        return self._result(pocket)

    def observe_hp(self, pocket: dict, value: int) -> str | None:
        if type(value) is not int or not 0 <= value <= 65535:
            raise ValueError('Invalid absolute HP value')
        self.hp_value = value
        return self._result(pocket)


class StatItemUse:
    """Single ordinary HP/MP use, proven by actual source85 and character BD.

    The adapter supplies only packets after its successful write guard/RX floor,
    already projected into the authoritative pocket. 68/BC recovery snapshots
    must not substitute for either original response. No transport or retries.
    Confirmation means exact source decrement plus matching-stat observation;
    the protocol has no transaction ID proving the stat update's causality.
    """
    def __init__(self, request_id, source, item, *, player):
        from consumable_profiles import ordinary_consumable, consumption_state
        hp_use_request(source)
        profile = ordinary_consumable(item, source)
        if profile is None:
            raise ValueError('Expected a supported ordinary character HP/MP consumable')
        self.request_id = copy.deepcopy(request_id)
        self.source = source
        self._item = copy.deepcopy(item)
        self._profile = profile
        self._state = consumption_state(profile, player)
        self.stat_index = profile['stat_index']
        self.stat_value = None
        self.observed_slot = False
        self._consumed = False
        self._terminal = None

    def public(self):
        return copy.deepcopy({
            'kind': 'use_stat', 'request_id': self.request_id,
            'source_slot': self.source, 'item': self._item,
            'profile_id': self._profile['profile_id'],
            'stat': self._profile['stat'], 'stat_index': self.stat_index,
            'state_before': self._state,
            'observed': {'source': self._consumed, 'stat': self.stat_value is not None,
                         'value': self.stat_value},
        })

    def _source_result(self, pocket):
        if not isinstance(pocket, dict):
            return 'conflict'
        current = pocket.get(str(self.source))
        if self._item['count'] == 1 and str(self.source) not in pocket:
            return 'consumed'
        if current == dict(self._item, count=self._item['count'] - 1) and self._item['count'] > 1:
            # dict equality alone accepts bool/float; retain exact protocol types.
            if isinstance(current, dict) and all(type(v) is int for v in current.values()):
                return 'consumed'
        if current == self._item and isinstance(current, dict) and all(type(v) is int for v in current.values()):
            return 'unchanged'
        return 'conflict'

    def _result(self, pocket):
        if self._terminal:
            return self._terminal
        if self._consumed and self._source_result(pocket) != 'consumed':
            self._terminal = 'conflict'
            return self._terminal
        if self._consumed and self.stat_value is not None:
            return 'confirmed'
        return None

    def observe(self, pocket, slot=None, full=False):
        if self._terminal:
            return self._terminal
        if full is True:
            self._terminal = 'unconfirmed'
            return self._terminal
        if type(slot) is not int or slot != self.source:
            return None
        self.observed_slot = True
        result = self._source_result(pocket)
        if result == 'conflict':
            self._terminal = 'conflict'
        elif result == 'consumed':
            self._consumed = True
        return self._result(pocket)

    def observe_stat(self, pocket, actor, index, value):
        if self._terminal:
            return self._terminal
        if type(actor) is not int or actor != 3 or type(index) is not int or index != self.stat_index:
            return None
        if type(value) is not int or not 0 <= value <= 65535:
            raise ValueError('Invalid absolute character stat value')
        # Preserve actual absolute state, including concurrent regeneration or
        # damage; expected_after is a static preview, never a replacement value.
        self.stat_value = value
        return self._result(pocket)

    def finish(self, status):
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Only unresolved terminal outcomes may be forced')
        if self._terminal is None:
            self._terminal = status
        return self._terminal


def stat_use_request(slot):
    """Same original 84/slot/character3 codec; no arbitrary target input."""
    return hp_use_request(slot)
