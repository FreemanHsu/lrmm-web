"""Original skill5 candidates; no deployment or learned-state authorization.

T991 establishes HP absorption, not gold or item theft. Effect0 and duration0
do not create a persistent effect or require a 45 start/end notification.
The host must verify deployment and the fresh learned level independently.
"""
ORIGINAL_EVIDENCE = 'docs/evidence/t991-owner-snatcher-contract/source.json'
CURRENT_CONFIGURATION_VERIFIED = False
_PARAMETERS = ((20, 5500), (30, 5500), (40, 5000), (50, 5000),
               (60, 4500), (70, 4500), (80, 4000))


def profile(level):
    """Return a fresh original candidate, deliberately requiring a level."""
    if type(level) is not int or not 1 <= level <= len(_PARAMETERS):
        return None
    cost, cooldown = _PARAMETERS[level - 1]
    return dict(skill=5, level=level, target='monster', mp_cost=cost,
                max_distance=8, duration_ms=0, cooldown_ms=cooldown)


def validated_profile(value):
    """Validate exact original fields/types without authorizing a cast."""
    if type(value) is not dict:
        raise ValueError('Invalid owner-snatcher original profile')
    expected = profile(value.get('level'))
    if (expected is None or set(value) != set(expected)
            or any(type(value[k]) is not type(v) or value[k] != v
                   for k, v in expected.items())):
        raise ValueError('Invalid owner-snatcher original profile')
    return expected
