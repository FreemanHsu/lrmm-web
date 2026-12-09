"""T962 original skill28 candidates, with no deployment or cast permission.

T959 supplies the original Data/Property expectations. The independent host
provider must verify current configuration and bind fresh owner/learned/effect
state before enabling a session. No I/O, clocks, world writes or T697 license.
"""
from dataclasses import dataclass


ORIGINAL_EVIDENCE = 'docs/evidence/t959-owner-speed-contract/source.json'
blocked_effect_slots = (12, 13)
# consumedMp, requireSP, continuityTime, coolTime: explicit original rows.
_ROWS = ((50, 18, 240000, 15000), (60, 39, 360000, 20000),
         (70, 63, 480000, 25000))


@dataclass(frozen=True)
class OwnerSpeedProfile:
    skill: int
    level: int
    mp_cost: int
    required_sp: int
    duration_ms: int
    cooldown_ms: int
    effect: int = 13

    @property
    def blocked_effect_slots(self):
        return blocked_effect_slots

    def configuration(self):
        """Fresh exact configured fields; requireSP is not a casting debit.

        The original display name is outside the independently checked DB
        fields. No claim about the current configured name is made here.
        """
        return dict(skill_data=dict(skill_index=self.skill, level=self.level,
            consumedMp=self.mp_cost, maxTargetDistance=8, targetRange=0,
            requireSP=self.required_sp, continuityTime=self.duration_ms,
            coolTime=self.cooldown_ms), skill_property=dict(skillIndex=28,
            targetClass='t1111110', pkTargetClass='t1111110',
            targetRangeClass=0, positiveEffect=2, effectIndex=13,
            effectingStat=0, maxLevel=3, upgradeType=3, rquireUpdateType=0,
            learningGold=10000, learningSP=0))

    def session_parameters(self):
        """Seven candidate parameters only, never a default capability."""
        return dict(skill=self.skill, level=self.level, target='self',
            mp_cost=self.mp_cost, effect=self.effect,
            cooldown_ms=self.cooldown_ms, duration_ms=self.duration_ms)


def original_profile(skill, level):
    """Return a frozen candidate only for exact integer 28 and levels 1..3."""
    if (type(skill) is not int or skill != 28 or type(level) is not int
            or not 1 <= level <= len(_ROWS)):
        return None
    return OwnerSpeedProfile(skill, level, *_ROWS[level - 1])


def _exact(actual, expected):
    return (type(actual) is dict and actual.keys() == expected.keys()
        and all(type(actual[key]) is type(value) and actual[key] == value
                for key, value in expected.items()))


def classify_configuration(skill_data, skill_property, *, data_count, property_count):
    """Reject missing, duplicate, mistyped or drifted configuration rows.

    Counts must independently establish one Data row for this level and one
    Property row. This checks values, not their provenance or total level count;
    the trusted provider must separately reject extra/missing levels and verify
    all three rows. Neither this function nor the original candidate enables I/O.
    """
    if (type(data_count) is not int or data_count != 1
            or type(property_count) is not int or property_count != 1
            or type(skill_data) is not dict):
        return None
    profile = original_profile(skill_data.get('skill_index'), skill_data.get('level'))
    if profile is None:
        return None
    expected = profile.configuration()
    return (profile if _exact(skill_data, expected['skill_data'])
        and _exact(skill_property, expected['skill_property']) else None)


def _uint(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def effect_slot_available(profile, effects):
    """Require complete owner effects with both ice/speed slots vacant.

    Caller must bind this public state to the current epoch/entity/character;
    structural validation alone cannot prove freshness. complete must originate
    from66, never a local timer or an ended45. Unknown skill IDs still occupy
    their slots. No prediction of cancellation, replacement or expiry is made.
    """
    if type(profile) is not OwnerSpeedProfile:
        return False
    candidate = original_profile(profile.skill, profile.level)
    if candidate is None or not _exact(vars(profile), vars(candidate)):
        return False
    if (type(effects) is not dict or set(effects) != {
            'epoch', 'kind', 'entity', 'complete', 'effects', 'known_absent'}
            or type(effects['epoch']) is not int or effects['epoch'] < 0
            or type(effects['kind']) is not int or effects['kind'] != 3
            or not _uint(effects['entity'], 65535)
            or effects['complete'] is not True
            or type(effects['effects']) is not list
            or type(effects['known_absent']) is not list):
        return False
    occupied = set()
    for row in effects['effects']:
        if (type(row) is not dict or set(row) != {'skill', 'effect'}
                or not _uint(row['skill'], 255) or not _uint(row['effect'], 255)
                or row['effect'] in occupied):
            return False
        occupied.add(row['effect'])
    seen = set(occupied)
    for slot in effects['known_absent']:
        if not _uint(slot, 255) or slot in seen:
            return False
        seen.add(slot)
    return occupied.isdisjoint(blocked_effect_slots)
