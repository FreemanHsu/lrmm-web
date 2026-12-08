"""T700 bounded NPC267 learning candidates, not an authorization provider.

Current configuration must be independently observed before a trusted provider
uses these values. Paths are ordered original choices BEFORE economic choice201;
callers must bind every observed transition to NPC/entity/revision/entry identity.
No Lua execution, transport, balance mutation or inference from server text.
"""
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class LearningProfile:
    skill: int
    name: str
    path: tuple
    learning_gold: int
    learning_sp: int = 0
    prerequisite_group: int = 0

    def configuration(self):
        """Expected original four columns; not proof of current DB or memory."""
        return dict(skillIndex=self.skill, rquireUpdateType=self.prerequisite_group,
                    learningGold=self.learning_gold, learningSP=self.learning_sp)

    def session_parameters(self):
        """Existing SkillLearningIntent shape; only a trusted provider enables it."""
        return dict(skill=self.skill, prerequisite_group=self.prerequisite_group,
                    learning_gold=self.learning_gold, learning_sp=self.learning_sp)


_PROFILES = MappingProxyType({
    1: LearningProfile(1, '回避术', (1, 53, 72, 82, 121), 3000),
    2: LearningProfile(2, '强击术', (1, 53, 74, 83, 121), 5000),
    3: LearningProfile(3, '反击术', (1, 53, 72, 84, 121), 4000),
    7: LearningProfile(7, '遮蔽术', (1, 53, 72, 88, 121), 4000),
})


def original_profile(skill):
    """Immutable candidate only, including the already supported skill1 path."""
    return _PROFILES.get(skill) if type(skill) is int else None


def classify_configuration(row, *, row_count):
    """Exact current row check; provenance is the trusted caller's obligation.

    row_count comes from an independently bounded query. Missing, duplicate,
    additional columns, bool/float/string substitutes and any drift close this
    candidate. Nonzero prerequisite groups need a different implementation.
    """
    if type(row_count) is not int or row_count != 1 or type(row) is not dict:
        return None
    candidate = original_profile(row.get('skillIndex'))
    if candidate is None:
        return None
    expected = candidate.configuration()
    if (row.keys() != expected.keys()
            or any(type(row[key]) is not int or row[key] != value
                   for key, value in expected.items())):
        return None
    return candidate


def matching_paths(prefix):
    """Candidates for a contiguous observed prefix; never reconstruct history.

    Empty tuple starts a new chain; choice1 reset/context validity is the
    caller's responsibility. An invalid, crossed or economic path returns ().
    Strict tuple/int checks prevent bool and loose-value equality matching.
    """
    if (type(prefix) is not tuple or len(prefix) > 5
            or any(type(choice) is not int for choice in prefix)):
        return ()
    return tuple(p for p in _PROFILES.values() if p.path[:len(prefix)] == prefix)


def profile_for_path(path):
    """Resolve exactly five observed choices, excluding final paid choice201."""
    matches = matching_paths(path)
    return matches[0] if matches and len(path) == len(matches[0].path) else None
