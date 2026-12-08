"""Fixed skill12 levels matched by T861's current read-only configuration.

Configuration evidence does not assert a successful cast or recovery.
"""
CONFIGURATION_EVIDENCE = 'docs/evidence/t861-area-heal-config-01.json'
CONFIGURATION_SHA256 = '8f55e40005c6e09fc5ec33f4ec45b5e612e9640cfb10613a6fecccce96ca54bd'


def profile(level):
    if type(level) is not int or level not in (1, 2):
        return None
    return dict(skill=12, level=level, target='own_area_center',
                mp_cost=70 if level == 1 else 100, max_distance=8,
                target_range=4, cooldown_ms=6000 if level == 1 else 5000,
                duration_ms=0)


def validated_profile(value):
    expected = profile(value.get('level')) if type(value) is dict else None
    if (expected is None or set(value) != set(expected)
            or any(type(value[k]) is not type(v) or value[k] != v
                   for k, v in expected.items())):
        raise ValueError('Invalid area-heal profile')
    return expected
