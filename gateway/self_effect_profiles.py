"""Trusted current configuration for T692 self timed-effect family.
T697 observed all 24 exact rows in one SELECT and normal console logout.
Not proof of server process memory, actual cast success or complete visuals.
"""
from skill_family_profiles import original_profile
CONFIGURATION_EVIDENCE = 'docs/evidence/t697-current-config-02.json'
CONFIGURATION_SHA256 = '802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb'


def profile(skill, level):
    candidate = original_profile(skill, level)
    return candidate.session_parameters() if candidate is not None else None
