"""Pure ordered subset 73/74 plans, without send or arrival authority."""
from dataclasses import dataclass

from owner_move_plan import _participants
from selected_move_plan import build_selected_move_plan


@dataclass(frozen=True)
class SubsetMovePlan:
    """Frozen selected plans; each retains the complete effective roster."""
    _plans: tuple
    payloads: tuple

    def public(self):
        return {'actors': [plan.public()['actors'][0] for plan in self._plans]}

    def matches(self, records, motions):
        """Check the complete roster and every selected identity again.

        The caller still owns eligibility, collision, pending state and the
        final synchronous connection/epoch/write guard for EACH payload.
        Matching does not imply an atomic write, acknowledgement or arrival.
        """
        return all(plan.matches(records, motions) for plan in self._plans)


def build_subset_move_plan(records, motions, actors):
    """Encode 2..4 distinct current members in strict owner/pet slot order.

    Reuse single-member field, generation, target and complete-roster checks.
    Even a list covering the entire roster remains separate 73/74 bodies.
    No mutable inputs, private records or credentials are retained.
    """
    _participants(records, motions)
    if type(actors) is not list or not 2 <= len(actors) <= 4:
        raise ValueError('Invalid subset move actors')
    plans = []
    previous = -1
    for actor in actors:
        plan = build_selected_move_plan(records, motions, actor)
        slot = actor['slot']
        if slot <= previous:
            raise ValueError('Invalid subset move actor order')
        plans.append(plan)
        previous = slot
    return SubsetMovePlan(tuple(plans), tuple(plan.payload for plan in plans))
