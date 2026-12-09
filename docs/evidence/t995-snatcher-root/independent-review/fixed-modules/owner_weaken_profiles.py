"""Original skill9 candidates only; no current configuration or learned claim.

The host must independently verify deployment rows and the fresh learned level
before passing a profile to OwnerWeaken or exposing a capability. Validation
here checks exact original values, never authorizes a request.
"""
ORIGINAL_EVIDENCE = 'tests/fixtures/owner_weaken_contract.json'
CURRENT_CONFIGURATION_VERIFIED = False
# Explicit original Data rows: MP, duration, shared cooldown (milliseconds).
_PARAMETERS = ((40, 5500, 6000), (50, 6000, 6500), (60, 6500, 7000),
               (70, 7000, 7500), (80, 7500, 8000))


def profile(level):
    """Fresh original candidate; there is deliberately no default level."""
    if type(level) is not int or not 1 <= level <= len(_PARAMETERS):
        return None
    cost, duration, cooldown = _PARAMETERS[level - 1]
    return dict(skill=9, level=level, target='monster', mp_cost=cost,
                max_distance=8, duration_ms=duration, cooldown_ms=cooldown)


def validated_profile(value):
    """Exact internal candidate validation, without bool/int coercion."""
    if type(value) is not dict:
        raise ValueError('Invalid owner-weaken original profile')
    expected = profile(value.get('level'))
    if (expected is None or set(value) != set(expected)
            or any(type(value[k]) is not type(v) or value[k] != v
                   for k, v in expected.items())):
        raise ValueError('Invalid owner-weaken original profile')
    return expected
