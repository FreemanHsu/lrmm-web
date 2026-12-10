"""One immutable owner-pet projection, without containers or lifecycle claims.

Only a complete received 67 supplies origin evidence. Conversion, state and BC/BD stats
derive a view, never another 67 or a hash. Neither origin hash nor revision is
a permanent pet identity. stats_current describes this view's received stats,
not completion of synergy refreshes, a transaction, or persistence.
"""
from dataclasses import dataclass
from types import MappingProxyType

from entry import pet_entry


def _uint(value, maximum, name):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'Invalid pet {name}')


def _address(storage, slot):
    _uint(storage, 1, 'storage')
    _uint(slot, 2 if storage == 0 else 19, 'slot')


def _values(values, count, maximum, name):
    # Bounded concrete sequences only; no coercion or caller-owned references.
    if type(values) not in (list, tuple) or len(values) != count:
        raise ValueError(f'Invalid pet {name}')
    for value in values:
        _uint(value, maximum, name)
    return tuple(values)


@dataclass(frozen=True, init=False, eq=False)
class PetView:
    """Use from_packet, converted, revived, updated_stats/stat/state, public().

    Each derivation is independent and leaves its source unchanged. Revision is
    local to a projection chain; a full new 67 starts at zero, even if identical.
    """
    _origin: object
    _view: object
    revision: int
    provenance: str
    stats_current: bool

    def __init__(self, body67):
        if not isinstance(body67, (bytes, bytearray)):
            raise ValueError('Invalid pet record type')
        body = bytes(body67)
        view = pet_entry(body)
        origin = {key: view[key] for key in
                  ('record_hex', 'raw_hash', 'storage', 'slot')}
        del view['record_hex'], view['raw_hash']
        record = body[1:]
        view.update(experience=str(int.from_bytes(record[37:45], 'little')),
                    base_experience=str(int.from_bytes(record[45:53], 'little')),
                    next_experience=str(int.from_bytes(record[53:61], 'little')))
        view.update(hp=view['stats'][10], max_hp=view['stats'][12],
                    synergy=record[100], equipment_slots=record[101],
                    equipment_items=tuple(int.from_bytes(record[i:i + 2], 'little')
                                          for i in (102, 108, 114)),
                    equipment_durations=tuple(int.from_bytes(record[i:i + 4], 'little')
                                              for i in (104, 110, 116)))
        self._initialize(origin, view, 0, 'packet', True)

    @classmethod
    def from_packet(cls, body67):
        """Parse exactly opcode 67 + 120 bytes, retaining the original evidence."""
        return cls(body67)

    def _initialize(self, origin, view, revision, provenance, stats_current):
        frozen_view = {key: tuple(value) if isinstance(value, (list, tuple)) else value
                       for key, value in view.items()}
        object.__setattr__(self, '_origin', MappingProxyType(dict(origin)))
        object.__setattr__(self, '_view', MappingProxyType(frozen_view))
        object.__setattr__(self, 'revision', revision)
        object.__setattr__(self, 'provenance', provenance)
        object.__setattr__(self, 'stats_current', stats_current)

    def _derived(self, view, provenance, stats_current):
        result = object.__new__(type(self))
        result._initialize(self._origin, view, self.revision + 1, provenance, stats_current)
        return result

    def public(self):
        """Return independent JSON-shaped evidence and view, including all arrays."""
        return {'origin': dict(self._origin),
                'view': {key: list(value) if isinstance(value, tuple) else value
                         for key, value in self._view.items()},
                'revision': self.revision, 'provenance': self.provenance,
                'stats_current': self.stats_current}

    def converted(self, storage, slot, durations):
        """Derive pocket->active with count durations, active->pocket with three.

        Existence, occupancy, generations and event attribution belong to the
        future lifecycle caller. Unknown equipment-slot profiles are rejected.
        """
        _address(self._view['storage'], self._view['slot'])
        _address(storage, slot)
        if storage == self._view['storage']:
            raise ValueError('Pet conversion must cross storage domains')
        count = self._view['equipment_slots']
        _uint(count, 3, 'equipment slot count')
        transmitted = count if storage == 0 else 3
        durations = _values(durations, transmitted, 0xffffffff, 'equipment durations')
        # Short 8F supplies only this prefix. The rest remains inherited from
        # the current projection, never invented as zero or new wire evidence.
        durations += self._view['equipment_durations'][transmitted:]
        view = dict(self._view)
        view.update(storage=storage, slot=slot, equipment_durations=durations)
        return self._derived(view, 'conversion', False)

    def revived(self):
        """Apply A4 to a current state1 pocket view; see T206/T215.

        The original client copies prior max HP/MP and clears record30's
        variant. A4 and owner 6E write the same original object+0x108 byte,
        so an existing status alias also becomes zero; this is not a made-up
        6E packet. A4 supplies no new full stats or origin record.
        """
        if self._view['storage'] != 1 or self._view['variant'] != 1:
            raise ValueError('Pet revival requires a state1 pocket view')
        view = dict(self._view)
        stats = list(view['stats'])
        stats[10:12] = stats[12:14]
        view.update(variant=0, stats=tuple(stats), hp=stats[10])
        if 'status' in view:
            view['status'] = 0
        return self._derived(view, 'revive', self.stats_current)

    def updated_stats(self, stats, synergy):
        """Apply one active-pet BC's fourteen u16 stats and full u8 synergy."""
        if self._view['storage'] != 0:
            raise ValueError('Pet stats update requires an active view')
        stats = _values(stats, 14, 0xffff, 'stats')
        _uint(synergy, 0xff, 'synergy')
        view = dict(self._view)
        view.update(stats=stats, hp=stats[10], max_hp=stats[12], synergy=synergy)
        return self._derived(view, 'stats', True)

    def _equipment_slot(self, slot):
        _address(self._view['storage'], self._view['slot'])
        _uint(slot, 2, 'equipment slot')
        _uint(self._view['equipment_slots'], 3, 'equipment capacity')
        if slot >= self._view['equipment_slots']:
            raise ValueError('Pet equipment slot is not open')
        _values(self._view['equipment_items'], 3, 0xffff, 'equipment items')
        _values(self._view['equipment_durations'], 3, 0xffffffff, 'equipment durations')

    def equipped(self, slot, item, duration):
        """Derive one received pocket 4E; only a later BC supplies full stats."""
        if self._view['storage'] != 1:
            raise ValueError('Pet equipment result requires a pocket view')
        self._equipment_slot(slot)
        _uint(item, 0xffff, 'equipment item')
        _uint(duration, 0xffffffff, 'equipment duration')
        if item == 0:
            raise ValueError('Pet equipment result has no item')
        items, durations = list(self._view['equipment_items']), list(self._view['equipment_durations'])
        items[slot], durations[slot] = item, duration
        view = dict(self._view, equipment_items=items, equipment_durations=durations)
        return self._derived(view, 'equipment', False)

    def removed_equipment(self, slot):
        """4C clears item/duration; expiry sends BC before it, not after it.

        Keep received-stat validity, including False. This packet supplies
        neither stats nor inventory return and cannot complete an intent.
        """
        self._equipment_slot(slot)
        items, durations = list(self._view['equipment_items']), list(self._view['equipment_durations'])
        items[slot] = durations[slot] = 0
        view = dict(self._view, equipment_items=items, equipment_durations=durations)
        return self._derived(view, 'equipment_removal', self.stats_current)

    def updated_equipment_duration(self, slot, duration):
        """Received 3D updates an existing item's timer, never its identity."""
        self._equipment_slot(slot)
        _uint(duration, 0xffffffff, 'equipment duration')
        if self._view['equipment_items'][slot] == 0:
            raise ValueError('Pet equipment timer has no current item')
        durations = list(self._view['equipment_durations'])
        durations[slot] = duration
        return self._derived(dict(self._view, equipment_durations=durations),
                             'equipment_duration', self.stats_current)

    def updated_pocket_stats(self, stats, synergy):
        """Received BC actor10..29; separate from active and retired BC rules."""
        if self._view['storage'] != 1:
            raise ValueError('Pocket pet stats require a pocket view')
        stats = _values(stats, 14, 0xffff, 'stats')
        _uint(synergy, 0xff, 'synergy')
        view = dict(self._view, stats=stats, hp=stats[10], max_hp=stats[12], synergy=synergy)
        return self._derived(view, 'pocket_stats', True)

    def updated_stat(self, index, value):
        """Apply one active-pet BD's absolute u16 stat, without a full refresh.

        A delta preserves existing stats_current: it cannot establish a full
        current set after conversion, even if all indices arrive separately.
        """
        if self._view['storage'] != 0:
            raise ValueError('Pet stat delta requires an active view')
        _uint(index, 13, 'stat index')
        _uint(value, 0xffff, 'stat value')
        stats = list(self._view['stats'])
        stats[index] = value
        view = dict(self._view)
        view.update(stats=tuple(stats), hp=stats[10], max_hp=stats[12])
        return self._derived(view, 'stat_delta', self.stats_current)

    def updated_state(self, status):
        """Apply an attributed active-pet u8 state without inventing recovery HP.

        T215 proves owner 6E and record30 share the original object+0x108;
        variant and the explicit status alias must agree. Death (1) clears both
        HP representations. Other states retain received stats; this event
        neither supplies a full refresh nor changes origin.
        """
        if self._view['storage'] != 0:
            raise ValueError('Pet state update requires an active view')
        _uint(status, 0xff, 'status')
        view = dict(self._view)
        view.update(status=status, variant=status)
        if status == 1:
            stats = list(view['stats'])
            stats[10] = 0
            view.update(stats=tuple(stats), hp=0)
        return self._derived(view, 'state', self.stats_current)

    def updated_experience(self, experience):
        """Apply a received active B6 absolute u64; origin remains original67."""
        if self._view['storage'] != 0:
            raise ValueError('Pet growth requires an active view')
        _uint(experience, 0xffffffffffffffff, 'experience')
        view = dict(self._view, experience=str(experience))
        return self._derived(view, 'experience', self.stats_current)

    def updated_level(self, level, base_experience, next_experience, stats):
        """B8 supplies level, two thresholds and full stats, but not current XP.

        Keep the server's actual MP (rather than duplicate the original UI's
        max-MP assignment). The original natural upgrade sender fills HP/MP
        before B8; no invented healing or changes to budget/synergy/free points.
        """
        if self._view['storage'] != 0:
            raise ValueError('Pet growth requires an active view')
        _uint(level, 0xffff, 'level')
        _uint(base_experience, 0xffffffffffffffff, 'base experience')
        _uint(next_experience, 0xffffffffffffffff, 'next experience')
        stats = _values(stats, 14, 0xffff, 'stats')
        view = dict(self._view, level=level, base_experience=str(base_experience),
                    next_experience=str(next_experience), stats=stats,
                    hp=stats[10], max_hp=stats[12])
        return self._derived(view, 'level', True)
