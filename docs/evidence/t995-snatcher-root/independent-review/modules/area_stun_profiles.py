"""Fixed original skill11/lv1 profile matched by root current read-only query."""
CONFIGURATION_EVIDENCE = 'docs/evidence/t774-area-stun-config-01.json'
CONFIGURATION_SHA256 = '363d3f051d53e3c863a927ba8b4acb612973c047533f64daa71ce766a652f3b1'

def profile(level=1):
    if type(level) is not int or level != 1:
        return None
    return dict(skill=11, level=1, target='monster', mp_cost=110, max_distance=4,
                target_range=4, cooldown_ms=6000, duration_ms=4500)

def validated_profile(value):
    expected = profile()
    if (type(value) is not dict or set(value) != set(expected)
            or any(type(value[k]) is not type(v) or value[k] != v for k,v in expected.items())):
        raise ValueError('Invalid area stun profile')
    return expected
