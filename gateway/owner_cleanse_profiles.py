"""T999 original skill25 candidates, never deployment/learned permission.

25 is cleanse, not pet heal17. It expires active effect8/15, not effect9;
effect10/duration0 is not a requirement for a 45 start. Unpoisoned targets may
still consume MP successfully. Casting and observed slot endings are separate.
"""
ORIGINAL_EVIDENCE = 'docs/evidence/t999-owner-cleanse-contract/source.json'
CURRENT_CONFIGURATION_VERIFIED = False
_PARAMETERS = ((40, 3000), (50, 4000), (60, 5000))


def profile(level):
    """Return a fresh original candidate; an explicit level is mandatory."""
    if type(level) is not int or not 1 <= level <= len(_PARAMETERS):
        return None
    cost, cooldown = _PARAMETERS[level - 1]
    return dict(skill=25, level=level, target='self_or_owned_pet', mp_cost=cost,
                max_distance=8, duration_ms=0, cooldown_ms=cooldown)


def validated_profile(value):
    """Validate exact original fields/types without granting authorization."""
    if type(value) is not dict:
        raise ValueError('Invalid owner-cleanse original profile')
    expected = profile(value.get('level'))
    if (expected is None or set(value) != set(expected)
            or any(type(value[k]) is not type(v) or value[k] != v
                   for k, v in expected.items())):
        raise ValueError('Invalid owner-cleanse original profile')
    return expected
