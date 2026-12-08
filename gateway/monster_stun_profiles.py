"""Fixed4/lv6 configuration verified by root; no arbitrary skill expansion."""
CONFIGURATION_EVIDENCE = 'docs/evidence/t739-monster-stun-config-01.json'
CONFIGURATION_SHA256 = '224e7f663f84e2c846c4d6accab9ff9339e200beabcef65e5ea6e801e7fb5655'


def profile():
    return dict(skill=4, level=6, target='monster', mp_cost=90,
                max_distance=8, cooldown_ms=6500, duration_ms=5500)
