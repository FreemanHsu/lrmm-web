"""Explicit self-only candidate routing; no configuration authority or I/O."""
from skill_family_profiles import original_profile as legacy_profile
from skill_family_profiles import effect_slot_available as legacy_slot_available
from owner_speed_profiles import original_profile as speed_profile
from owner_speed_profiles import effect_slot_available as speed_slot_available

from owner_haste_profiles import original_profile as haste_profile
from owner_haste_profiles import effect_slot_available as haste_slot_available

SKILLS = (1, 2, 3, 7, 28, 29)

def original_profile(skill, level):
    if type(skill) is not int:
        return None
    if skill == 29:
        return haste_profile(skill, level)
    return speed_profile(skill, level) if skill == 28 else legacy_profile(skill, level)

def effect_slot_available(profile, effects):
    if profile is None:
        return False
    if getattr(profile, 'skill', None) == 29:
        return haste_slot_available(profile, effects)
    if getattr(profile, 'skill', None) == 28:
        return speed_slot_available(profile, effects)
    return legacy_slot_available(profile, effects)
