"""Ordinary equipment from bounded server and original static item records."""
from types import MappingProxyType

EVIDENCE_SHA256 = '1aabc8865782aa83e79d2dbf6ee8a150f25062b70e081c1d036e95adf3e412fd'
PROFILE = 't387-' + EVIDENCE_SHA256
HELMET_EVIDENCE_SHA256 = '052a7984fb58375dd20148206d0048216d12f642de4b3e5b6afd2425c9658e65'
HELMET_PROFILE = 't1243-' + HELMET_EVIDENCE_SHA256
# Same type0 mask; the fresh configuration evidence also observed it explicitly.
HERO_MASK_EVIDENCE_SHA256 = HELMET_EVIDENCE_SHA256
# T372 original MYD and T377 original item.sct agree. T378 observed only
# the sale-related subset on the deployment, not its complete wear rules.
STARTER_EVIDENCE_SHA256 = '2f2a3000ba6a147ed33cda1d7408937461251615e2b762aa31e02342bc7594a2'
STARTER_PROFILE = 'starter-static-' + STARTER_EVIDENCE_SHA256
STARTER_ITEMS = (5904, 5905, 5906, 5907, 5908, 5909)
# Level, equip type, ordered parts 0/1, evidence. In these rows only,
# block_part0/1 match equip_part0/1 and the third candidate is always zero.
_RULES = MappingProxyType({
    5904: (5, 14, 2, 0, STARTER_PROFILE),
    5905: (5, 15, 3, 0, STARTER_PROFILE),
    5906: (5, 21, 5, 0, STARTER_PROFILE),
    5907: (5, 20, 4, 0, STARTER_PROFILE),
    5908: (5, 24, 7, 8, STARTER_PROFILE),
    5909: (5, 25, 9, 10, STARTER_PROFILE),
    5910: (5, 23, 6, 0, PROFILE),
    6162: (102, 23, 6, 0, PROFILE),
    9004: (140, 23, 6, 0, PROFILE),
    9003: (140, 14, 2, 0, HELMET_PROFILE),
})


def profile(item):
    if type(item) is not int or item not in _RULES:
        return None
    level, equip_type, first, second, evidence = _RULES[item]
    return dict(idx=item, type=1, maxCnt=0, require_level=level,
                require_type=0, require_value=0, equip_type=equip_type,
                equip_part0=first, equip_part1=second, equip_part2=0,
                block_part0=first, block_part1=second, duration=0, duration_type=0,
                restrict_type=2, ech_type6=0, ech_typenum6=0, ech_x6=0,
                configuration_profile=evidence)


def hero_mask(hero_type):
    return 201318434 if type(hero_type) is int and hero_type == 0 else None
