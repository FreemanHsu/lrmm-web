"""Original skill10 candidates; no deployment or learned-state authorization.

T949 independently decoded the five original Data rows and Property effect7.
The host must verify deployment and fresh learned level before using these
candidates. No default level or verified provider is supplied here.
"""
ORIGINAL_EVIDENCE = 'docs/evidence/t949-owner-bind/source.json'
CURRENT_CONFIGURATION_VERIFIED = False
# Explicit original Data rows: MP, nominal duration, shared cooldown (ms).
_PARAMETERS = ((40, 5500, 6000), (50, 6000, 6500), (60, 6500, 7000),
               (70, 7000, 7500), (80, 7500, 8000))


def profile(level):
    """Return a fresh original candidate, deliberately requiring a level."""
    if type(level) is not int or not 1 <= level <= len(_PARAMETERS):
        return None
    cost, duration, cooldown = _PARAMETERS[level - 1]
    return dict(skill=10, level=level, target='monster', mp_cost=cost,
                max_distance=8, duration_ms=duration, cooldown_ms=cooldown)


def validated_profile(value):
    """Validate exact original fields and types, without authorizing a cast."""
    if type(value) is not dict:
        raise ValueError('Invalid owner-bind original profile')
    expected = profile(value.get('level'))
    if (expected is None or set(value) != set(expected)
            or any(type(value[k]) is not type(v) or value[k] != v
                   for k, v in expected.items())):
        raise ValueError('Invalid owner-bind original profile')
    return expected
