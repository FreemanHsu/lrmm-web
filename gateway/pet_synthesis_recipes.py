"""Verified directional ordinary type2 recipes.

T655 observed 720 type2 rows and no type0/1 rows, nine matching directional
pairs. T1802 verified twelve more directions and their 23 species. Both
selections and the 14 phase 8 additions have zero grade thresholds and
forbid=0 for all related species.
This is deliberately a configuration coverage subset, never a random result.
Actual current C2, source eligibility and all asset gates remain mandatory.
"""

CONFIG_REPORT_SHA256 = '02d6329768adf573803f15553d9d8c076fd5e6d1943e225bb9e1d55424f2ca68'
ROUTE_REPORT_SHA256 = '08fa1e9a612259f79d1685a531e7201bda511d18f4bf1876144766c6b6c0c969'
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
# Preserve the reviewed selection order for offline query-digest replay.
_ROUTE_PAIRS = {
    (2, 85): 53,
    (194, 213): 29,
    (194, 216): 29,
    (258, 249): 259,
    (257, 216): 259,
    (197, 193): 137,
    (236, 227): 240,
    (213, 215): 263,
    (121, 216): 227,
    (197, 57): 137,
    (121, 245): 227,
    (25, 121): 29,
}
PHASE8_REPORT_SHA256 = '7925a8f76cb9289aab5c3ae18f4e3b6c4a68fefd3209f11b1f681eec102777c2'
_PHASE8_PAIRS = {
    (194, 220): 33,
    (65, 214): 69,
    (65, 101): 69,
    (101, 29): 181,
    (101, 259): 185,
    (101, 247): 185,
    (101, 214): 221,
    (101, 33): 223,
    (29, 220): 263,
    (29, 272): 263,
    (194, 258): 263,
    (65, 29): 269,
    (257, 220): 272,
    (258, 195): 272,
}
_BASE_LEVELS = {
    65: 19, 185: 27, 214: 17, 220: 15, 221: 20, 223: 30, 247: 11,
    2: 1, 21: 9, 25: 11, 29: 20, 33: 29, 53: 5, 57: 7, 69: 21, 77: 38, 85: 3,
    101: 18, 121: 7, 137: 21, 181: 24, 193: 11, 194: 15, 195: 14, 196: 48,
    197: 11, 208: 16, 213: 13, 215: 11, 216: 13, 227: 25, 236: 24, 240: 33,
    245: 7, 249: 15, 257: 13, 258: 15, 259: 25, 263: 26, 269: 26, 272: 20,
    278: 35, 327: 38, 341: 38,
}


def synthesis_profile(main, sub, query):
    if not all(type(row) is dict for row in (main, sub, query)):
        return None
    pair = (main.get('resource'), sub.get('resource'))
    if any(type(value) is not int or not 1 <= value <= 65535 for value in pair):
        return None
    version, result = 't655', _PAIRS.get(pair)
    if result is None:
        version, result = 't1802', _ROUTE_PAIRS.get(pair)
    if result is None:
        version, result = 'phase8', _PHASE8_PAIRS.get(pair)
    if result is None:
        return None
    # Zero mixnum thresholds cannot require guessing an unmapped grade field.
    # These values do not override the live query or assign a result pet.
    return dict(profile_id=f'{version}-type2-{pair[0]}-{pair[1]}-{result}-v1',
        result_resource=result, main_base_level=_BASE_LEVELS[pair[0]],
        sub_base_level=_BASE_LEVELS[pair[1]])
