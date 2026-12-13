"""Ordinary equipment from bounded server and original static item records."""
from types import MappingProxyType

EVIDENCE_SHA256 = '1aabc8865782aa83e79d2dbf6ee8a150f25062b70e081c1d036e95adf3e412fd'
PROFILE = 't387-' + EVIDENCE_SHA256
HELMET_EVIDENCE_SHA256 = '052a7984fb58375dd20148206d0048216d12f642de4b3e5b6afd2425c9658e65'
HELMET_PROFILE = 't1243-' + HELMET_EVIDENCE_SHA256
# T1243 also observed the type0 mask explicitly. Types 1..3 use static s_hero.
HERO_MASK_EVIDENCE_SHA256 = HELMET_EVIDENCE_SHA256
_HERO_MASKS = (201318434, 201318480, 201318532, 201318664)
# T372 original MYD and T377 original item.sct agree. T378 observed only
# the sale-related subset on the deployment, not its complete wear rules.
STARTER_EVIDENCE_SHA256 = '2f2a3000ba6a147ed33cda1d7408937461251615e2b762aa31e02342bc7594a2'
STARTER_PROFILE = 'starter-static-' + STARTER_EVIDENCE_SHA256
STARTER_ITEMS = (5904, 5905, 5906, 5907, 5908, 5909)

# Digest of the 75 normalized s_item rows and four masks. See the independent
# source verification in tools/review_world_equipment.py. No live DB claim.
WORLD_EVIDENCE_SHA256 = 'ad3de647498faa0e91aa04a4706de3a66c606baf7c16428458824311e8d377e2'
WORLD_PROFILE = 'world-static-' + WORLD_EVIDENCE_SHA256
# Keep the original 75 identities stable. This digest covers only 6101..6111
# and the same four masks, using review_world_equipment.fingerprint.
TIGER_EVIDENCE_SHA256 = '364881d290e384732fde88dd14ca9c667f794e409518373b79787a363add1676'
TIGER_PROFILE = 'tiger-static-' + TIGER_EVIDENCE_SHA256
# First and alternate slot, in original order. For these records only,
# block_part0/1 equal equip_part0/1 and equip_part2 is always zero.
_SLOTS = MappingProxyType({
    1: (1, 0), 2: (1, 0), 3: (1, 0), 4: (1, 0),
    14: (2, 0), 15: (3, 0), 20: (4, 0), 21: (5, 0), 23: (6, 0),
    24: (7, 8), 25: (9, 10),
})


def _world_rules():
    # Level, equip_type, exact server restrict_type, provenance. The groups
    # have different item order and level breaks, including the pirate set.
    rows = {}
    for base, kind in ((189, 1), (199, 4), (209, 3), (219, 2)):
        for offset, level in enumerate((0, 5, 12, 22)):
            rows[base + offset] = (level, kind, 0, WORLD_PROFILE)
    for base, level in ((5911, 8), (5922, 13), (5933, 18), (5944, 23)):
        for offset, kind in enumerate((1, 4, 2, 3)):
            rows[base + offset] = (level, kind, 2, WORLD_PROFILE)
    for base, armor, accessory in ((5915, 10, 10), (5926, 15, 15), (5937, 21, 22)):
        for offset, kind in enumerate((14, 15, 21, 20, 24, 25, 23)):
            rows[base + offset] = (armor if offset < 4 else accessory, kind, 2, WORLD_PROFILE)
    for base, level in ((8346, 0), (8357, 10)):
        for offset, kind in enumerate((1, 4, 3, 2, 14, 21, 20, 15, 25, 23, 24)):
            rows[base + offset] = (level, kind, 14, WORLD_PROFILE)
    for item, kind in enumerate((14, 15, 21, 20, 24, 25, 23, 1, 4, 2, 3), start=6101):
        level = 31 if item <= 6104 else 32 if item <= 6107 else 33
        rows[item] = (level, kind, 2, TIGER_PROFILE)
    return rows


_RULES = MappingProxyType({
    5904: (5, 14, 2, STARTER_PROFILE),
    5905: (5, 15, 2, STARTER_PROFILE),
    5906: (5, 21, 2, STARTER_PROFILE),
    5907: (5, 20, 2, STARTER_PROFILE),
    5908: (5, 24, 2, STARTER_PROFILE),
    5909: (5, 25, 2, STARTER_PROFILE),
    5910: (5, 23, 2, PROFILE),
    6162: (102, 23, 2, PROFILE),
    9004: (140, 23, 2, PROFILE),
    9003: (140, 14, 2, HELMET_PROFILE),
    **_world_rules(),
})
ITEMS = tuple(_RULES)


def profile(item):
    if type(item) is not int or item not in _RULES:
        return None
    level, equip_type, restrict, evidence = _RULES[item]
    first, second = _SLOTS[equip_type]
    return dict(idx=item, type=1, maxCnt=0, require_level=level,
                require_type=0, require_value=0, equip_type=equip_type,
                equip_part0=first, equip_part1=second, equip_part2=0,
                block_part0=first, block_part1=second, duration=0, duration_type=0,
                restrict_type=restrict, ech_type6=0, ech_typenum6=0, ech_x6=0,
                configuration_profile=evidence)


def hero_mask(hero_type):
    if type(hero_type) is int and 0 <= hero_type < len(_HERO_MASKS):
        return _HERO_MASKS[hero_type]
    return None
