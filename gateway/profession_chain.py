"""Read-only D008–D010 profession plans. No dispatch, ACK or persistence.

Reviewed static branch paths are in profession_session. Even the initial
contact (choice 1) can award a quest. Never use this
module to authorize a request. See docs/evidence/client-phase-9/profession.md.
"""
from pet_view import PetView
from quest_action import _expected, _integer
from quest_consumption import _complete_inventory
from quest_guild import HERO_FIELDS, _counter
from quest_guild_hunt import _first_free
from quest_level_reward import NEXT, check_growth

SOURCE_SHA256 = '9b68b1c9301993ba8f1f6594ce26cc97bf76cfac6fe86e537c3cca6fd5bf037c'
RESOURCE = 265
MENTORS = {0: (269, (152, 47)), 1: (RESOURCE, (88, 131)), 2: (322, (70, 126))}
DITT_SHA256 = 'c03e7c9a955e48fd7699b48b472b7703e1de5c7372e5f6c0804b8431baf7704d'
FINN_SHA256 = '55f9b8dec241410b7792160151b85b48f132d80b3aa30230794832d09c97f9b4'
_FINN = {
    (None, None): (126, 'accept', 42, 320, 1, 0),
    (1, None): (126, 'submit', 1, 321, 1, 600),
    (2, None): (127, 'accept', 82, 322, 30, 0),
    (2, 1): (127, 'submit', 92, 323, 30, 20000),
}
# (120 state, 121 state) -> quest, action, candidate selector, switch, level, XP
_STEPS = {
    (None, None): (120, 'accept', 52, 303, 1, 0),
    (1, None): (120, 'submit', 1, 304, 10, 600),
    (2, None): (121, 'accept', 72, 305, 30, 0),
    (2, 1): (121, 'submit', 151, 306, 30, 20000),
}
_ATTRS = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def _snapshot(value):
    required = {'role_type', 'quests', 'hero', 'inventory', 'gold'}
    if (type(value) is not dict or not required <= value.keys()
            or value.keys() - required - {'roster', 'growth', 'deployed', 'ditt_source'}):
        raise ValueError('请核对职业任务前像')
    if 'ditt_source' in value and (value['role_type']!=0 or 'deployed' not in value
                                   or value['quests'].get('115')!=1):
        raise ValueError('请核对迪特的交付记录')
    if 'roster' in value:
        _first_free(value['roster'], removing=True)
    if 'deployed' in value:
        active = value['deployed']
        if (value['role_type'] != 0 or 'roster' not in value or type(active) is not dict
                or not active.keys() <= {'0:0', '0:1', '0:2'}):
            raise ValueError('请核对出战宠物前像')
        # Validate the three compact identity tokens separately from pocket capacity.
        _first_free(dict(revision=value['roster']['revision'],
                         slots={'1:'+key[-1]: token for key, token in active.items()}))
    _expected({key: value[key] for key in ('quests', 'inventory', 'gold')})
    _complete_inventory(value['inventory'])
    _integer(value['role_type'], 3, 'role type')
    hero = value['hero']
    if (type(hero) is not dict or set(hero) != set(HERO_FIELDS)
            or type(hero['name']) is not str or not 1 <= len(hero['name'].encode('gb18030')) <= 12
            or '\x00' in hero['name'] or '\ufffd' in hero['name']):
        raise ValueError('请核对任务角色')
    level = hero['level']
    _integer(level, 65535, 'level')
    xp, limit = _counter(hero['experience']), _counter(hero['next_experience'])
    if (not level or xp >= limit or
            level < len(NEXT) and (xp < NEXT[level - 1] or limit != NEXT[level])):
        raise ValueError('请核对等级与经验')
    if 'growth' in value:
        growth = value['growth']
        if (type(growth) is not dict or set(growth) != {'base_experience', 'free_points', 'skill_points'}
                or _counter(growth['base_experience']) > xp):
            raise ValueError('请核对升级前像')
        for field in ('free_points', 'skill_points'):
            _integer(growth[field], 65535, field)


def _items(pocket, item):
    return [row for row in pocket.values() if row['item'] == item]


def _plain(row):
    return not any(row[field] for field in _ATTRS)


def _ditt_step(expected):
    hero,slots = expected['hero'],expected['roster']['slots']
    raw = expected['ditt_source']
    if (hero['level']<30 or any(str(q) in expected['quests'] for q in (114,116,117,118,119))
            or _counter(hero['experience'])+20000>=_counter(hero['next_experience'])):
        raise ValueError('请先核对任务阶段和经验上限')
    if raw is not None:
        if type(raw) is not str or len(raw)!=240:
            raise ValueError('缺少交付前的原始记录')
        projection = PetView.from_packet(b'\x67'+bytes.fromhex(raw)).public()
        v = projection['view']
        key = f"1:{v['slot']}"
        if (v['resource']!=488 or v['storage']!=1 or v['level']<26 or v['variant'] or v['synergy']
                or any(v['equipment_items']) or any(v['equipment_durations']) or key not in slots
                or slots[key][1:]!=[0,projection['origin']['raw_hash']]):
            raise ValueError('请核对唯一、已复活、未装备的口袋红蝙蝠龙')
        action,choice,pet,xp = 'deliver',12,None,0
    else:
        if len(slots)>=20:
            raise ValueError('领奖需要一个宠物口袋空位')
        key = None
        action,choice,pet,xp = 'claim',22,489,20000
    return dict(resource=269,map='057',quest=115,action=action,choice_candidate=choice,
                min_level=30,consumes={},remove=key,reward_item=None,reward_pet=pet,
                experience=xp,target_level=hero['level'],blockers=[],ready=True,write_enabled=False)


def plan(expected, resource=RESOURCE):
    """Return the next local candidate, conditional on complete host snapshots.

    ready only describes the bounded local checks. Switches are not readable
    from the quest log. No candidate is available for completed or later logs.
    """
    _snapshot(expected)
    log = expected['quests']
    if type(resource) is not int or resource not in (265, 322, 269):
        raise ValueError('职业任务对象未知')
    if resource == 269:
        if 'ditt_source' in expected:
            return _ditt_step(expected)
        # The initial contact alone cannot authorize either later branch.
        # Only a separately bound mentor response can supply ditt_source.
        if any(str(q) in log for q in range(114, 120)):
            raise ValueError('请核对迪特的英雄任务日志，不可重复接取或交出红蝙蝠龙')
        blockers = []
        if expected['role_type'] != 0:
            blockers.append('仅限迪特')
        if 'deployed' not in expected or len(expected['roster']['slots']) >= 20:
            blockers.append('请同步全部宠物并留一个口袋空位')
        hero = expected['hero']
        if _counter(hero['experience']) + 600 >= _counter(hero['next_experience']):
            blockers.append('本次接取可能跨级，请先核对升级奖励')
        return dict(resource=269, map='057', quest=115, action='accept', choice_candidate=3,
                    switch_increment=280, min_level=1, consumes={}, horn_count=0, material_count=0,
                    reward_item=None, reward_pet=488, experience=600, target_level=hero['level'],
                    blockers=blockers, ready=not blockers, write_enabled=False)
    finn = resource == 322
    steps, first = (_FINN, 126) if finn else (_STEPS, 120)
    state = (log.get(str(first)), log.get(str(first+1)))
    if state not in steps or any(str(q) in log for q in range(first+2, first+6)):
        raise ValueError('当前记录不属于可核对的职业任务阶段')
    quest, action, choice, switch, level, xp = steps[state]
    hero, pocket = expected['hero'], expected['inventory']['pocket']
    submit = action == 'submit'
    pet = submit and quest == first+1
    token = 4438 if finn else 4427
    reward = token + int(pet) if submit else None
    blockers = []
    if expected['role_type'] != (2 if finn else 1):
        blockers.append('仅限芬莉' if finn else '仅限简')
    if hero['level'] < level:
        blockers.append(f'需要角色达到 {level} 级')
    tokens = _items(pocket, token)
    if _items(pocket, token+1) or len(tokens) != int(quest == first+1) or any(
            row['count'] != 1 or not _plain(row) for row in tokens):
        blockers.append('请核对印章编号与任务记录' if finn else '请核对继承者的戒指编号与任务记录')
    if submit and len(pocket) == 80:
        blockers.append('交付前需留一个背包空位')
    material, needed, label = ((4437, 10, '泡泡龙的角') if quest == 126 else
                                (4444, 5, '变异大眼的皮') if finn else (4432, 10, '人龙的角'))
    stacks = _items(pocket, material)
    count = sum(row['count'] for row in stacks)
    consumes = {}
    if submit and (finn or pet):
        consumes[material] = needed
        if count < needed:
            blockers.append(f'还缺 {needed - count} 个{label}')
        elif count != needed or len(stacks) != 1 or not _plain(stacks[0]):
            blockers.append(f'请核对单堆 {needed} 个普通{label}' if finn else '仅核对单堆十个普通人龙的角')
    if pet:
        consumes[token] = 1
        if 'roster' not in expected or len(expected['roster']['slots']) >= 20:
            blockers.append('请同步宠物口袋并留一个空位')
    target = hero['level']
    if _counter(hero['experience']) + xp >= _counter(hero['next_experience']):
        try:
            target = check_growth(expected, xp)
        except ValueError:
            blockers.append('升级前像或奖励阈值未核实')
            target = None
    return dict(resource=resource, map='057', quest=quest, action=action,
                choice_candidate=choice, switch_increment=switch, min_level=level,
                consumes=consumes, horn_count=count if material != 4444 else 0, material_count=count,
                reward_item=reward, reward_pet=(539 if finn else 537) if pet else None,
                experience=xp, target_level=target, blockers=blockers,
                ready=not blockers, write_enabled=False)


def _inventory_matches(before, after, step):
    if before['equipment'] != after['equipment']:
        return False
    # Require exact removals, permit any actually observed free reward slot.
    remaining = {k: row for k, row in before['pocket'].items() if row['item'] not in step['consumes']}
    actual = dict(after['pocket'])
    reward = step['reward_item']
    if reward:
        added = _items(actual, reward)
        if len(added) != 1 or added[0]['count'] != 1 or not _plain(added[0]):
            return False
        del actual[str(added[0]['slot'])]
    return remaining == actual


def _pet_matches(before, after, step, packet):
    if step['action']=='deliver':
        slots = dict(before['slots'])
        del slots[step['remove']]
        return packet is None and after==dict(revision=before['revision']+1,slots=slots)
    if step['reward_pet'] is None:
        return packet is None and before == after
    if packet is None or after is None or after['revision'] != before['revision'] + 1:
        return False
    projection = PetView.from_packet(packet).public()
    pet = projection['view']
    key = f"1:{pet['slot']}"
    if (pet['storage'] != 1 or pet['resource'] != step['reward_pet']
            or key in before['slots'] or key not in after['slots']):
        return False
    actual = dict(after['slots'])
    generation, revision, digest = actual.pop(key)
    return (actual == before['slots'] and revision == 0
            and generation > max((r[0] for r in actual.values()), default=0)
            and digest == projection['origin']['raw_hash'])


def _growth_matches(before, after, step):
    hero, observed = before['hero'], after['hero']
    if (observed['level'] != step['target_level']
            or _counter(observed['experience']) != _counter(hero['experience']) + step['experience']):
        return False
    levels = observed['level'] - hero['level']
    if not levels:
        return (before.get('growth') == after.get('growth')
                and observed['next_experience'] == hero['next_experience'])
    return after.get('growth') == dict(
        base_experience=str(NEXT[observed['level'] - 1]),
        free_points=before['growth']['free_points'] + 5 * levels,
        skill_points=before['growth']['skill_points'] + levels)


def compare_action(before, after, *, resource, choice, reward_packet=None):
    """Compare observed action and deltas, never infer a successful transaction.

    Caller must bind the same session, actor, NPC generation and complete
    snapshots. An unchanged or partial after-image does not prove refusal.
    """
    step = plan(before, MENTORS.get(before['role_type'], (RESOURCE,))[0])
    _snapshot(after)
    if not step['ready']:
        raise ValueError('职业任务候选前像未满足')
    log = dict(before['quests'])
    if step['action']!='deliver':
        log[str(step['quest'])] = 1 if step['action'] == 'accept' else 2
    if step['action']=='claim':
        log['116'] = 1
    checks = dict(
        action=(type(resource) is int and resource == step['resource']
                and type(choice) is int and choice == step['choice_candidate']),
        role=(before['role_type'] == after['role_type']
              and before['hero']['name'] == after['hero']['name']),
        quests=log == after['quests'],
        inventory=_inventory_matches(before['inventory'], after['inventory'], step),
        growth=_growth_matches(before, after, step),
        gold=before['gold'] == after['gold'],
        pets=(before.get('deployed') == after.get('deployed')
              and _pet_matches(before.get('roster'), after.get('roster'), step, reward_packet)))
    return dict(quest=step['quest'], action=step['action'], checks=checks,
                candidate_match=all(checks.values()), write_enabled=False)
