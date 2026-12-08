"""Fixed8/lv5 current configuration; not a cast or all-monster permission."""
CONFIGURATION_EVIDENCE='docs/evidence/t726-fireball-config-01.json'
CONFIGURATION_SHA256='73e3213ee021acff52ffb9bce92026ac40dbd47cfffa631ba2ed30449805612a'

def profile():
    return dict(skill=8,level=5,target='monster',mp_cost=65,max_distance=8,cooldown_ms=3500)
