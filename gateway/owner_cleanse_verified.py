"""Root-verified current25 rows; not runtime-memory or fresh cast permission."""
from owner_cleanse_profiles import profile as original_profile
CONFIGURATION_EVIDENCE = 'docs/evidence/t1001-cleanse-configuration/profiles.json'
CONFIGURATION_SHA256 = '606fcf63ac5e28b86965d5da23bdf97732084f29a82089ad7623a264597c9bd3'

def profile(level):
    return original_profile(level)
