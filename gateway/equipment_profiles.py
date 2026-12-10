"""Bounded ordinary profiles observed by T387/T1243, never client permissions."""

EVIDENCE_SHA256 = '1aabc8865782aa83e79d2dbf6ee8a150f25062b70e081c1d036e95adf3e412fd'
PROFILE = 't387-' + EVIDENCE_SHA256
_LEVELS = {5910: 5, 6162: 102, 9004: 140}
HELMET_EVIDENCE_SHA256 = '052a7984fb58375dd20148206d0048216d12f642de4b3e5b6afd2425c9658e65'
HELMET_PROFILE = 't1243-' + HELMET_EVIDENCE_SHA256
# Same type0 mask; the fresh configuration evidence also observed it explicitly.
HERO_MASK_EVIDENCE_SHA256 = HELMET_EVIDENCE_SHA256


def profile(item):
    if type(item) is not int:
        return None
    if item == 9003:
        return dict(idx=9003, type=1, maxCnt=0, require_level=140,
                    require_type=0, require_value=0, equip_type=14,
                    equip_part0=2, equip_part1=0, equip_part2=0,
                    block_part0=2, block_part1=0, duration=0, duration_type=0,
                    restrict_type=2, ech_type6=0, ech_typenum6=0, ech_x6=0,
                    configuration_profile=HELMET_PROFILE)
    if item not in _LEVELS:
        return None
    return dict(idx=item, type=1, maxCnt=0, require_level=_LEVELS[item],
                require_type=0, require_value=0, equip_type=23,
                equip_part0=6, equip_part1=0, equip_part2=0,
                block_part0=6, block_part1=0, duration=0, duration_type=0,
                restrict_type=2, ech_type6=0, ech_typenum6=0, ech_x6=0,
                configuration_profile=PROFILE)


def hero_mask(hero_type):
    return 201318434 if type(hero_type) is int and hero_type == 0 else None
