"""T935 original NPC256/skill9 candidate; never a trusted permission provider.

Current skill9 learning fields AND prerequisite upgradeType/maxLevel rows need
independent deployment verification. The original path has three choices and
paid choice202; it must not enter NPC267's five-choice/201 service. The existing
SkillLearningIntent rejects group2; its guard must not be bypassed by zeroing it.
No transport, asset mutation, current configuration or live-learning claims.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class AdvancedLearningProfile:
    skill: int
    name: str
    npc_resource: int
    path: tuple
    confirm_choice: int
    cancel_choice: int
    learning_gold: int
    learning_sp: int
    prerequisite_group: int
    prerequisite_levels: tuple

    def configuration(self):
        return dict(skillIndex=self.skill, rquireUpdateType=self.prerequisite_group,
                    learningGold=self.learning_gold, learningSP=self.learning_sp)

    def session_parameters(self):
        """Retain group2; requires an explicitly implemented advanced adapter."""
        return dict(skill=self.skill, prerequisite_group=self.prerequisite_group,
                    learning_gold=self.learning_gold, learning_sp=self.learning_sp)

    def prerequisite_configuration(self):
        return tuple(dict(skillIndex=skill, upgradeType=self.prerequisite_group,
                          maxLevel=level) for skill, level in self.prerequisite_levels)

    def matching_prerequisites(self, skills, *, snapshot_complete):
        """IDs of original full-level prerequisites in a complete unlearned view.

        Pure precheck only: caller binds fresh 4A to current owner/epoch and
        independently verified prerequisite configuration. Never reads catalog
        availability as learned skills or infers missing snapshots as empty.
        """
        if snapshot_complete is not True or type(skills) is not list or len(skills) > 31:
            return ()
        learned = {}
        for row in skills:
            if type(row) is not dict or row.keys() != {'skill', 'level', 'allocated_sp'}:
                return ()
            for key, low, high in (('skill', 1, 31), ('level', 0, 9), ('allocated_sp', 0, 65535)):
                if type(row[key]) is not int or not low <= row[key] <= high:
                    return ()
            if row['skill'] in learned:
                return ()
            learned[row['skill']] = row['level']
        if self.skill in learned:
            return ()
        return tuple(skill for skill, level in self.prerequisite_levels
                     if learned.get(skill) == level)


_PROFILE = AdvancedLearningProfile(9, '虚弱术', 256, (1, 3, 22), 202, 203,
                                   70000, 0, 2, ((1, 7), (2, 7), (5, 7), (7, 5)))


def original_profile(skill):
    return _PROFILE if type(skill) is int and skill == 9 else None


def _exact_row(row, expected):
    return (type(row) is dict and row.keys() == expected.keys()
            and all(type(row[key]) is int and row[key] == value for key, value in expected.items()))


def classify_configuration(row, *, row_count):
    """Exact four-column candidate match, not proof of deployment provenance."""
    if type(row_count) is int and row_count == 1 and _exact_row(row, _PROFILE.configuration()):
        return _PROFILE
    return None


def classify_prerequisites(rows, *, row_count):
    """Require all four unique named group/max-level rows; order is irrelevant."""
    if type(row_count) is not int or row_count != 4 or type(rows) is not list or len(rows) != 4:
        return None
    remaining = {row['skillIndex']: row for row in _PROFILE.prerequisite_configuration()}
    for row in rows:
        if type(row) is not dict or type(row.get('skillIndex')) is not int:
            return None
        expected = remaining.pop(row['skillIndex'], None)
        if expected is None or not _exact_row(row, expected):
            return None
    return _PROFILE


def matching_paths(prefix):
    """Contiguous original prefix only; entity/revision ownership is external."""
    if (type(prefix) is tuple and len(prefix) <= len(_PROFILE.path)
            and all(type(choice) is int for choice in prefix)
            and _PROFILE.path[:len(prefix)] == prefix):
        return (_PROFILE,)
    return ()


def profile_for_path(path):
    matches = matching_paths(path)
    return _PROFILE if matches and path == _PROFILE.path else None


def service(skill):
    """Detached original service candidate; source verification is not permission."""
    p = original_profile(skill)
    if p is None:
        return None
    return dict(resource=p.npc_resource, map='057', path=p.path,
                confirm_choice=p.confirm_choice, cancel_choice=p.cancel_choice)


def prerequisite_ready(skills, *, complete):
    """Explicit completeness is mandatory; caller still verifies current config."""
    return bool(_PROFILE.matching_prerequisites(skills, snapshot_complete=complete))
