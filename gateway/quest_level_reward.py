"""Original Q_AddExp → AddExp. Verify each B8 → 46 before the absolute B6.

The host first applies packets to the world. These pure functions only validate
a proposed prefix. They never assign XP, stats, SP or a level to the world.
See T1609 and tests/assets/test_quest_collection_sources.py.
"""
from bisect import bisect_right

from player_growth import player_growth_notice
from quest_action import _integer
from quest_guild import _counter
from skills import skill_points

NEXT = (
    0, 14, 54, 139, 290, 530, 889, 1400, 2100, 3028, 4402, 6550, 9422, 13104, 17757,
    23569, 30753, 39848, 51299, 65136, 81751, 102368, 127144, 156754, 193506, 239082,
    292971, 356475, 431088, 518526, 620762, 740921, 874300, 1021824, 1184451, 1363170,
    1558999, 1772989, 2007498, 2263771, 2543093, 2846783, 3176198, 3532730, 3917808, 4334679,
)


def requires_levels(hero, reward):
    xp, limit = _counter(hero['experience']), _counter(hero['next_experience'])
    if xp >= limit:
        raise ValueError('请等待角色经验同步')
    return xp + reward >= limit


def check_growth(expected, reward):
    hero, growth = expected['hero'], expected.get('growth')
    if not requires_levels(hero, reward):
        if 'growth' in expected:
            raise ValueError('多余的升级前像')
        return None
    if type(growth) is not dict or set(growth) != {'free_points', 'skill_points', 'base_experience'}:
        raise ValueError('请核对升级前的经验和点数')
    level = hero['level']
    xp = _counter(hero['experience'])
    target = bisect_right(NEXT, xp + reward)
    if (not 1 <= level < target < len(NEXT) or _counter(growth['base_experience']) != NEXT[level-1]
            or xp < NEXT[level-1] or _counter(hero['next_experience']) != NEXT[level]):
        raise ValueError('角色升级阈值不符')
    _integer(growth['free_points'], 65535 - (target - level) * 5, 'free points')
    _integer(growth['skill_points'], 65535 - (target - level), 'skill points')
    return target


def advance_level(body, expected, target, prior):
    """The compact public record holds the most recent verified level prefix."""
    growth = expected['growth']
    if body[0] == 0x46:
        if prior is None or prior['skill_points'] is not None:
            raise ValueError('多余的技能点更新')
        points = skill_points(body)
        if points != growth['skill_points'] + prior['level'] - expected['hero']['level']:
            raise ValueError('技能点增量不符')
        return dict(prior, skill_points=points)
    if prior and prior['skill_points'] is None:
        raise ValueError('缺少本级技能点')
    level = (prior or expected['hero'])['level'] + 1
    row = player_growth_notice(body)
    if (not row or level > target or row['level'] != level
            or row['base_experience'] != str(NEXT[level-1]) or row['next_experience'] != str(NEXT[level])
            or row['free_points'] != growth['free_points'] + 5 * (level - expected['hero']['level'])
            or not row['hp'] or row['stats'][10:12] != row['stats'][12:14]):
        raise ValueError('升级回执与奖励不符')
    return dict(level=level, free_points=row['free_points'], skill_points=None,
                base_experience=row['base_experience'], next_experience=row['next_experience'])
