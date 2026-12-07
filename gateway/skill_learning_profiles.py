"""Trusted T420 observed learning costs; actual 46/BE/49 remain authoritative.

Only prerequisite-free skill1 is currently evidenced. Other skills are outside
this provider, not declared unavailable in the original game. No HTTP overrides.
"""
CONFIGURATION_SHA256 = 'e5900fbc7e411f0eb5c80a17e454b2112832b0332eebc1c16c6e1d67161f0e31'


def profile(skill):
    if type(skill) is not int or skill != 1:
        return None
    return dict(skill=1, prerequisite_group=0, learning_gold=3000, learning_sp=0)
