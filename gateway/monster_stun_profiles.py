"""Exact target-skill family verified by root; no arbitrary skill expansion."""
CONFIGURATION_EVIDENCE = 'docs/evidence/t752-target-skill-family-config-01.json'
CONFIGURATION_SHA256 = '62a5ffc0a547479f6911fddb6792de2bd90d84143d41e6850df5f41a5545a9d0'

# T749 original rows, matched by the current eleven-row configuration check.
_PARAMETERS = ((40, 6000, 4000), (50, 6000, 4500), (60, 5500, 4500), (70, 6500, 5000), (80, 6000, 5000), (90, 6500, 5500))


def profile(level=6):
    """Return a fresh trusted profile, or None for an unknown exact integer."""
    if type(level) is not int or not 1 <= level <= len(_PARAMETERS):
        return None
    values = _PARAMETERS[level - 1]
    result = dict(skill=4, level=level, target='monster', mp_cost=values[0],
                  max_distance=8, cooldown_ms=values[1])
    result['duration_ms'] = values[2]
    return result


def validated_profile(value):
    """Validate an internal caller's full profile without bool/int coercion."""
    if type(value) is not dict:
        raise ValueError('Invalid target skill profile')
    expected = profile(value.get('level'))
    if (expected is None or set(value) != set(expected)
            or any(type(value[k]) is not type(v) or value[k] != v
                   for k, v in expected.items())):
        raise ValueError('Invalid target skill profile')
    return expected
