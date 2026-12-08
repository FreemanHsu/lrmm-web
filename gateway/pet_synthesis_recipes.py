"""Verified ordinary type2 pairs involving the current four pet resources.

T655 observed 720 type2 rows and no type0/1 rows, nine matching directional
pairs, zero grade thresholds, and forbid=0 for all associated species.
This is deliberately a configuration coverage subset, never a random result.
Actual current C2, source eligibility and all asset gates remain mandatory.
"""

CONFIG_REPORT_SHA256 = '02d6329768adf573803f15553d9d8c076fd5e6d1943e225bb9e1d55424f2ca68'
_PAIRS = {
    (29, 208): 33,
    (77, 327): 196,
    (101, 341): 181,
    (208, 21): 269,
    (208, 195): 269,
    (208, 213): 69,
    (208, 249): 69,
    (208, 272): 269,
    (258, 208): 272,
}
_BASE_LEVELS = {21: 9, 29: 20, 33: 29, 69: 21, 77: 38, 101: 18,
                181: 24, 195: 14, 196: 48, 208: 16, 213: 13, 249: 15,
                258: 15, 269: 26, 272: 20, 278: 35, 327: 38, 341: 38}


def synthesis_profile(main, sub, query):
    if not all(type(row) is dict for row in (main, sub, query)):
        return None
    pair = (main.get('resource'), sub.get('resource'))
    if any(type(value) is not int or not 1 <= value <= 65535 for value in pair):
        return None
    result = _PAIRS.get(pair)
    if result is None:
        return None
    # Zero mixnum thresholds cannot require guessing an unmapped grade field.
    # These values do not override the live query or assign a result pet.
    return dict(profile_id=f't655-type2-{pair[0]}-{pair[1]}-{result}-v1',
        result_resource=result, main_base_level=_BASE_LEVELS[pair[0]],
        sub_base_level=_BASE_LEVELS[pair[1]])
