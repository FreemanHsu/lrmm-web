"""T713 current fixed6/lv5 config, including original own-pet target masks.
Current DB evidence is not a cast result or all-resource target permission.
"""
CONFIGURATION_EVIDENCE='docs/evidence/t713-pet-heal-config-01.json'
CONFIGURATION_SHA256='712428bf42dd6bffe4d6286dd67b9e9889eb277ab16e9ea7b1d44957f7d5fada'

def profile():
    return dict(skill=6,level=5,target='own_active_pet',mp_cost=70,max_distance=8,cooldown_ms=4000)
