"""Trusted observed skill-SP thresholds; T412 fixed read-only configuration.

Database snapshot only; real 46/47 remains authoritative, mismatch resyncs.
Values below are transcribed from the pinned report, never from HTTP requests.
"""
from copy import deepcopy

CONFIGURATION_SHA256 = '1ec6a5dff3b796ea64bf2611373c0dda4fcc912f273ed7d489d4f6a6857ecb00'
_PROFILES = {
    1: {'skill': 1, 'max_level': 7, 'thresholds': [3, 8, 16, 24, 35, 46, 60]},
    2: {'skill': 2, 'max_level': 7, 'thresholds': [3, 8, 16, 24, 35, 46, 60]},
    3: {'skill': 3, 'max_level': 5, 'thresholds': [4, 10, 20, 32, 45]},
    4: {'skill': 4, 'max_level': 6, 'thresholds': [30, 55, 75, 90, 100, 105]},
    5: {'skill': 5, 'max_level': 7, 'thresholds': [3, 8, 16, 26, 39, 55, 75]},
    6: {'skill': 6, 'max_level': 5, 'thresholds': [4, 13, 27, 46, 70]},
    7: {'skill': 7, 'max_level': 5, 'thresholds': [5, 12, 22, 35, 50]},
    8: {'skill': 8, 'max_level': 5, 'thresholds': [5, 13, 25, 42, 65]},
    9: {'skill': 9, 'max_level': 5, 'thresholds': [5, 15, 25, 40, 55]},
    10: {'skill': 10, 'max_level': 5, 'thresholds': [5, 15, 25, 40, 55]},
    11: {'skill': 11, 'max_level': 1, 'thresholds': [20]},
    12: {'skill': 12, 'max_level': 2, 'thresholds': [15, 45]},
    13: {'skill': 13, 'max_level': 2, 'thresholds': [15, 45]},
    14: {'skill': 14, 'max_level': 7, 'thresholds': [12, 14, 16, 18, 20, 22, 24]},
    15: {'skill': 15, 'max_level': 7, 'thresholds': [12, 14, 16, 18, 20, 22, 24]},
    16: {'skill': 16, 'max_level': 7, 'thresholds': [12, 14, 16, 18, 20, 22, 24]},
    17: {'skill': 17, 'max_level': 7, 'thresholds': [12, 14, 16, 18, 20, 22, 24]},
    18: {'skill': 18, 'max_level': 7, 'thresholds': [12, 14, 16, 18, 20, 22, 24]},
    19: {'skill': 19, 'max_level': 7, 'thresholds': [12, 14, 16, 18, 20, 22, 24]},
    20: {'skill': 20, 'max_level': 7, 'thresholds': [12, 14, 16, 18, 20, 22, 24]},
    21: {'skill': 21, 'max_level': 7, 'thresholds': [12, 14, 16, 18, 20, 22, 24]},
    22: {'skill': 22, 'max_level': 1, 'thresholds': [24]},
    23: {'skill': 23, 'max_level': 3, 'thresholds': [20, 45, 75]},
    24: {'skill': 24, 'max_level': 3, 'thresholds': [20, 45, 75]},
    25: {'skill': 25, 'max_level': 3, 'thresholds': [18, 39, 63]},
    26: {'skill': 26, 'max_level': 2, 'thresholds': [30, 65]},
    27: {'skill': 27, 'max_level': 3, 'thresholds': [18, 39, 63]},
    28: {'skill': 28, 'max_level': 3, 'thresholds': [18, 39, 63]},
    29: {'skill': 29, 'max_level': 2, 'thresholds': [30, 65]},
    30: {'skill': 30, 'max_level': 1, 'thresholds': [30]},
    31: {'skill': 31, 'max_level': 1, 'thresholds': [30]},
}


def profile(skill):
    """Return an independent trusted configuration or None for unknown IDs."""
    if type(skill) is not int:
        return None
    return deepcopy(_PROFILES.get(skill))
