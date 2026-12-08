"""Trusted T703 current learning configuration, matched to T700 original paths.

Only prerequisite-free1/2/3/7 are enabled. Actual46/BE/49/A7 remain authoritative;
current database observation is neither server memory nor an economic receipt.
"""
from skill_learning_family import original_profile

CONFIGURATION_SHA256 = 'f8adfa68efde5c4fbae11c90f0ca126dbdb08110af771868b523c53722fc9fc2'


def profile(skill):
    candidate = original_profile(skill)
    return candidate.session_parameters() if candidate is not None else None


def paths():
    """Detached trusted directory; callers still prove observed menu history."""
    return {skill: original_profile(skill).path for skill in (1, 2, 3, 7)}
