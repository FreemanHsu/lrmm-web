"""Root independently verified29 DB rows; not runtime-memory or cast permission."""
from owner_haste_profiles import original_profile
CONFIGURATION_EVIDENCE = 'docs/evidence/t978-haste-configuration/profiles.json'
CONFIGURATION_SHA256 = '293757b68377410597a20c1404a91efa74fec09942cf2e3ca30e9008256f27d1'

def profile(skill, level):
    candidate = original_profile(skill, level)
    return candidate.session_parameters() if candidate is not None else None
