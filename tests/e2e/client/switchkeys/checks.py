"""Pure checks. Both ordinary characters are level 1."""
import re

COMMON = 'fireball heal nova chorus focus weaken stun bite'.split()
# template, ninth slot, learned skill, numeric key, display name, MP
PLAYERS = {'A': (0, 'cleave', 'heal', '2', '治疗术', 6),
           'B': (3, 'renewal', 'focus', '5', '战意', 7)}


def group(value):
    if not re.fullmatch('switchkeys[1-9][0-9]*', value):
        raise ValueError('fresh numbered switchkeys group required')
    return value


def mapping(actor, rows, trained):
    _, career, skill, _, _, _ = PLAYERS[actor]
    assert [r['key'] for r in rows[:9]] == COMMON + [career]
    keys = [r['key'] for r in rows]
    assert len(keys) == len(set(keys)) and PLAYERS['B' if actor == 'A' else 'A'][1] not in keys
    for i, r in enumerate(rows):
        assert r['id'] == 'quick-' + r['key']
        assert r['caption'] == (str(i+1)+' ' if i < 9 else '') + r['name']
        assert r['title'] == f"{r['name']} · {r['mp']} MP"
        active = trained and r['key'] == skill
        assert r['level'] == int(active) and r['disabled'] == (not active)
    _, _, _, digit, name, mp = PLAYERS[actor]
    assert (rows[int(digit)-1]['name'], rows[int(digit)-1]['mp']) == (name, mp)


def sequence(rows):
    expected = []
    for turn, actor in enumerate('ABA'):
        skill = PLAYERS[actor][2]
        if turn < 2:
            expected.extend([(actor, 'grant', 'gold'), (actor, 'learn', skill)])
        expected.append((actor, 'cast', skill))
    assert [(r['actor'], r['action'], r['value']) for r in rows] == expected
    ids = {r['request_id'] for r in rows}
    assert len(ids) == 7 and all(ids)
