"""Pure single-member 73/74 plans; no send, arrival, or readiness authority.

The caller owns connection/epoch, eligibility, passability, pending state, and
the final write lock. Local lifecycle generations never enter the wire body.
"""
from dataclasses import dataclass

from owner_move_plan import _participants


def _integer(value, minimum, maximum, name):
    if (type(value) is not int or value < minimum
            or (maximum is not None and value > maximum)):
        raise ValueError(f'Invalid selected move {name}')


@dataclass(frozen=True)
class SelectedMovePlan:
    """Immutable roster identity, selected actor, and independent wire body."""
    _roster: tuple
    _actor: tuple
    payload: bytes

    def public(self):
        slot, generation, target = self._actor
        return {'actors': [{'slot': slot, 'generation': generation,
                            'target': list(target)}]}

    def matches(self, records, motions):
        """Revalidate the entire effective roster and selected identity.

        Call synchronously under the caller's write lock alongside its current
        connection/epoch/world/ready checks, with no intervening await. This
        cannot establish movement success or identify later 75/76 replies.
        """
        try:
            current = _participants(records, motions)
        except ValueError:
            return False
        return current == self._roster and self._actor[:2] in current


def build_selected_move_plan(records, motions, actor):
    """Validate one exact actor and encode 73 x y or 74 activeSlot x y.

    UI slot 0 selects the owner; UI slots 1..3 select active pet slots 0..2.
    Only members of the strict current variant-0 consuming roster may move.
    HP/MP/effects do not infer a variant. Inputs and private tails are not kept.
    """
    roster = _participants(records, motions)
    if not isinstance(actor, dict) or set(actor) != {'slot', 'generation', 'target'}:
        raise ValueError('Invalid selected move actor fields')
    slot, generation, target = (actor[name] for name in
                                ('slot', 'generation', 'target'))
    _integer(slot, 0, 3, 'actor slot')
    _integer(generation, 0, None, 'actor generation')
    if type(target) is not list or len(target) != 2:
        raise ValueError('Invalid selected move target')
    for coordinate in target:
        _integer(coordinate, 0, 255, 'target coordinate')
    if (slot, generation) not in roster:
        raise ValueError('Conflicting selected move actor identity')
    frozen_actor = (slot, generation, tuple(target))
    payload = (bytes((0x73, *target)) if slot == 0
               else bytes((0x74, slot - 1, *target)))
    return SelectedMovePlan(roster, frozen_actor, payload)
