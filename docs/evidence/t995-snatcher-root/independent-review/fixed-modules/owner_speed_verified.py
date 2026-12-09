"""Root independently verified28 DB rows; not runtime-memory or cast permission."""
from owner_speed_profiles import original_profile
CONFIGURATION_EVIDENCE = 'docs/evidence/t961-speed-configuration/profiles.json'
CONFIGURATION_SHA256 = '5e69c34a2573b74f4d7895e7950dc46946e3bba7dd458540b004e4721dcb2083'

def profile(skill, level):
    candidate = original_profile(skill, level)
    return candidate.session_parameters() if candidate is not None else None
