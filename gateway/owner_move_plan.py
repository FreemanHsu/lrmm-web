"""Pure owner 72 planning; lifecycle generations never enter the wire body.

The caller owns readiness, epoch/connection identity, traversability, and the
actual write lock. A matching plan proves only the current consuming roster,
not arrival, movement success, or attribution of later server replies.
"""
from dataclasses import dataclass

from protocol import movement


_POCKET_KEYS = frozenset(f'1:{slot}' for slot in range(20))


def _integer(value, minimum, maximum, name):
    if (type(value) is not int or value < minimum
            or (maximum is not None and value > maximum)):
        raise ValueError(f'Invalid owner move {name}')


def _participants(records, motions):
    if not isinstance(records, dict) or not isinstance(motions, dict):
        raise ValueError('Invalid owner move containers')
    active = {}
    for key, record in records.items():
        if type(key) is not str:
            raise ValueError('Invalid owner move record key')
        if key in _POCKET_KEYS:
            # Pocket contents and their generations cannot consume 72 bytes.
            continue
        if key not in ('0:0', '0:1', '0:2'):
            raise ValueError('Invalid owner move record key')
        if not isinstance(record, dict):
            raise ValueError('Invalid owner move active record')
        generation = record.get('generation')
        _integer(generation, 1, None, 'active generation')
        projection = record.get('projection')
        view = projection.get('view') if isinstance(projection, dict) else None
        if not isinstance(view, dict):
            raise ValueError('Invalid owner move active view')
        storage, slot, variant = (view.get(name) for name in
                                  ('storage', 'slot', 'variant'))
        _integer(storage, 0, 0, 'active storage')
        _integer(slot, 0, 2, 'active slot')
        _integer(variant, 0, 1, 'active variant')
        if key != f'0:{slot}':
            raise ValueError('Conflicting owner move active address')
        active[slot + 1] = (generation, variant)

    for slot, motion in motions.items():
        _integer(slot, 0, 3, 'motion slot')
        if not isinstance(motion, dict):
            raise ValueError('Invalid owner move motion')
        generation = motion.get('generation')
        _integer(generation, 0, None, 'motion generation')
        if slot and (slot not in active or active[slot][0] != generation):
            raise ValueError('Conflicting owner move motion generation')
    if 0 not in motions:
        raise ValueError('Missing owner move player motion')
    result = [(0, motions[0]['generation'])]
    for slot, (generation, variant) in sorted(active.items()):
        if variant == 0:
            if slot not in motions:
                raise ValueError('Missing owner move pet motion')
            result.append((slot, generation))
    return tuple(result)


@dataclass(frozen=True)
class OwnerMovePlan:
    """Immutable output of build_owner_move_plan; public() owns its arrays."""
    _actors: tuple
    payload: bytes

    def public(self):
        return {'actors': [{'slot': slot, 'generation': generation,
                            'target': list(target)}
                           for slot, generation, target in self._actors]}

    def matches(self, records, motions):
        """Fail closed on invalid input or changed consuming slot/generation.

        Call synchronously under the connection's write lock alongside the
        caller's epoch/client/world/zone/ready checks, with no intervening await.
        """
        try:
            current = _participants(records, motions)
        except ValueError:
            return False
        return current == tuple((slot, generation)
                                for slot, generation, _ in self._actors)


def build_owner_move_plan(records, motions, actors):
    """Validate an exact, explicit target list and encode real-slot order.

    Active variant 0 consumes a target; variant 1 does not. Other variants are
    unsupported even if HP/effects would appear to prevent motion. Targets are
    u8 cells, with map/passability policy left to the caller. Input is untouched.
    """
    participants = _participants(records, motions)
    if type(actors) is not list:
        raise ValueError('Invalid owner move actors')
    requested = {}
    for actor in actors:
        if not isinstance(actor, dict) or set(actor) != {'slot', 'generation', 'target'}:
            raise ValueError('Invalid owner move actor fields')
        slot, generation, target = (actor[name] for name in
                                    ('slot', 'generation', 'target'))
        _integer(slot, 0, 3, 'actor slot')
        _integer(generation, 0, None, 'actor generation')
        if type(target) is not list or len(target) != 2:
            raise ValueError('Invalid owner move target')
        for coordinate in target:
            _integer(coordinate, 0, 255, 'target coordinate')
        if slot in requested:
            raise ValueError('Duplicate owner move actor')
        requested[slot] = (generation, tuple(target))
    if set(requested) != {slot for slot, _ in participants}:
        raise ValueError('Conflicting owner move participants')
    ordered = []
    for slot, generation in participants:
        if requested[slot][0] != generation:
            raise ValueError('Conflicting owner move actor generation')
        ordered.append((slot, generation, requested[slot][1]))
    return OwnerMovePlan(tuple(ordered), movement([item[2] for item in ordered]))
