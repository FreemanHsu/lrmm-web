"""Trusted bounded NPC267 learning configuration, independently allowlisted.

T703 verified current 1/2/3/7 fields against T700 original evidence. T757
verified current 4/8 fields; T756 supplies their original menus and common
LearnSkill mechanism, not decoded original MYD learning-field equality.
Actual46/BE/49/A7 remain authoritative; DB observation is not server memory
or an economic receipt. Adding a candidate never grants provider permission.
"""
from types import MappingProxyType
from skill_learning_family import classify_configuration
from advanced_skill_learning_family import original_profile as advanced_original_profile

CONFIGURATION_SHA256 = 'f8adfa68efde5c4fbae11c90f0ca126dbdb08110af771868b523c53722fc9fc2'
TARGET_CONFIGURATION_SHA256 = '4562774c949c9f510968df08e6156688350248862a36c30897c17d56cec6fd0c'

ADVANCED_CONFIGURATION_EVIDENCE = 'docs/evidence/t937-weaken-configuration/profiles.json'
ADVANCED_CONFIGURATION_SHA256 = '52ff2b9d62ba84837cc7ac0d106738900cb442a412522350ef41484a6667d8f6'
ADVANCED_PREREQUISITES_EVIDENCE = 'docs/evidence/t937-weaken-configuration/prerequisites.json'
ADVANCED_PREREQUISITES_SHA256 = 'afff3592220c93ce35ff3565d5b97ae4fe99813dac440718ffa7bdfb1e8a407d'

# Exact observed group/GP/SP rows, separate from the candidate directory.
_CONFIGURATIONS = MappingProxyType({
    1: (0, 3000, 0), 2: (0, 5000, 0), 3: (0, 4000, 0),
    4: (0, 30000, 0), 7: (0, 4000, 0), 8: (0, 6000, 0),
})


def _verified_candidate(skill):
    if type(skill) is int and skill == 9:
        return advanced_original_profile(9)
    if type(skill) is not int or skill not in _CONFIGURATIONS:
        return None
    group, gold, sp = _CONFIGURATIONS[skill]
    return classify_configuration(dict(skillIndex=skill, rquireUpdateType=group,
                                       learningGold=gold, learningSP=sp), row_count=1)


def profile(skill):
    candidate = _verified_candidate(skill)
    return candidate.session_parameters() if candidate is not None else None


def paths():
    """Detached trusted directory; callers still prove observed menu history."""
    return {skill: candidate.path for skill in (*_CONFIGURATIONS, 9)
            if (candidate := _verified_candidate(skill)) is not None}
