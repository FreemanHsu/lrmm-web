"""Fixed skill13 levels matched by T876's current read-only configuration.

This evidence proves configuration only, not a cast or saved result.
"""
CONFIGURATION_EVIDENCE = 'docs/evidence/t876-area-damage-config-01.json'
CONFIGURATION_SHA256 = '0e957543b3937ce01eff64e9b7186a755b18be0eed6b0ba657d898ba38bcb788'


def profile(level):
    if type(level) is not int or level not in (1, 2):
        return None
    return dict(skill=13, level=level, target='monster',
                mp_cost=70 if level == 1 else 100, max_distance=8,
                target_range=4, cooldown_ms=6000 if level == 1 else 4500,
                duration_ms=0)


def validated_profile(value):
    expected = profile(value.get('level')) if type(value) is dict else None
    if (expected is None or set(value) != set(expected)
            or any(type(value[k]) is not type(v) or value[k] != v
                   for k, v in expected.items())):
        raise ValueError('Invalid area-damage profile')
    return expected
