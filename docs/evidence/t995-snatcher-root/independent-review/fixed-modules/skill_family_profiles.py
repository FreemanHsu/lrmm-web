"""T692 pure, bounded configuration for character self timed-effect skills.

These are ORIGINAL SNAPSHOT candidates, not live capabilities. Callers must
supply independently trusted current configuration; no HTTP profile is valid.
No transport, world mutation, success probability, effect strength or clock.
"""
from dataclasses import dataclass
from types import MappingProxyType

# Each tuple: consumedMp, requireSP, continuityTime, coolTime. Exact MYD rows;
# notably skill2 level4 costs26, and skill7 duration can exceed shared cooldown.
_ROWS = MappingProxyType({
    1: ((7,3,3000,5000), (12,8,3000,4500), (18,16,3500,5000),
        (25,24,3500,4500), (33,35,4000,5000), (43,46,4000,4500), (55,60,4500,5000)),
    2: ((7,3,3000,4500), (12,8,3000,4000), (18,16,3500,4500),
        (26,24,3500,4000), (35,35,4000,4500), (46,46,4000,4000), (60,60,4500,4500)),
    3: ((10,4,3500,4000), (20,10,3500,4000), (30,20,4500,5000),
        (40,32,4500,5000), (50,45,5500,6000)),
    7: ((10,5,3300,3000), (20,12,4100,4000), (30,22,4900,5000),
        (40,35,5700,6000), (50,50,6500,7000)),
})
_EFFECTS = MappingProxyType({1: 1, 2: 2, 3: 3, 7: 5})
_TARGETS = MappingProxyType({1: ('t1110000', 't1110000'),
    2: ('t1110000', 't1110000'), 3: ('t1110000', 't1111110'),
    7: ('t1111110', 't1111110')})


@dataclass(frozen=True)
class SelfTimedEffectProfile:
    skill: int
    level: int
    mp_cost: int
    required_sp: int
    duration_ms: int
    cooldown_ms: int
    effect: int
    target_class: str
    pk_target_class: str

    def configuration(self):
        """Fresh exact named-field expectations for the trusted DB provider.

        requireSP is a learning/allocation threshold, never a casting debit.
        Self-only remains a delivery boundary even when masks allow others.
        """
        return dict(skill_data=dict(skill_index=self.skill, level=self.level,
            consumedMp=self.mp_cost, maxTargetDistance=8, targetRange=0,
            requireSP=self.required_sp, continuityTime=self.duration_ms,
            coolTime=self.cooldown_ms), skill_property=dict(skillIndex=self.skill,
            targetRangeClass=0, positiveEffect=1, effectIndex=self.effect,
            effectingStat=0, targetClass=self.target_class,
            pkTargetClass=self.pk_target_class))

    def session_parameters(self):
        """Candidate parameters only; this method does not enable a session."""
        return dict(skill=self.skill, level=self.level, target='self',
            mp_cost=self.mp_cost, effect=self.effect,
            cooldown_ms=self.cooldown_ms, duration_ms=self.duration_ms)


def original_profile(skill, level):
    """Return one immutable original candidate, or None outside this family."""
    if type(skill) is not int or type(level) is not int:
        return None
    rows = _ROWS.get(skill)
    if rows is None or not 1 <= level <= len(rows):
        return None
    return SelfTimedEffectProfile(skill, level, *rows[level-1], _EFFECTS[skill], *_TARGETS[skill])


def _exact(actual, expected):
    return (type(actual) is dict and actual.keys() == expected.keys()
        and all(type(actual[key]) is type(value) and actual[key] == value
                for key, value in expected.items()))


def classify_configuration(skill_data, skill_property, *, data_count, property_count):
    """Fail closed on missing/duplicate/drifted current configuration.

    Counts must come from a bounded independent query, not the supplied list's
    length. This validates values, not provenance: only root's trusted provider
    may call it to build a capability. Runtime-loaded values remain unproved.
    """
    if (type(data_count) is not int or data_count != 1
            or type(property_count) is not int or property_count != 1
            or type(skill_data) is not dict):
        return None
    profile = original_profile(skill_data.get('skill_index'), skill_data.get('level'))
    if profile is None:
        return None
    expected = profile.configuration()
    if not (_exact(skill_data, expected['skill_data'])
            and _exact(skill_property, expected['skill_property'])):
        return None
    return profile


def effect_slot_available(profile, effects):
    """Conservative preflight on the caller's CURRENT complete self effects.

    Caller must already bind kind/entity/epoch/character. An occupied slot may
    reject replacement without sending45; duration is not a local countdown.
    Empty/ended45 alone is insufficient: complete must originate from66.
    """
    if (type(profile) is not SelfTimedEffectProfile
            or original_profile(profile.skill, profile.level) is None
            or not _exact(vars(profile), vars(original_profile(profile.skill, profile.level)))
            or type(effects) is not dict or effects.get('complete') is not True
            or type(effects.get('effects')) is not list):
        return False
    seen = set()
    for row in effects['effects']:
        if (type(row) is not dict or set(row) != {'skill', 'effect'}
                or any(type(row[k]) is not int or not 0 <= row[k] <= 255 for k in row)
                or row['effect'] in seen):
            return False
        seen.add(row['effect'])
    return profile.effect not in seen
