"""Reviewed quest adapters, selected by original NPC resource, never client quest ID."""
from quest_action import QuestActionIntent
from quest_goddess import PROFILES as GODDESS_PROFILES, GoddessQuestIntent
from quest_guild import GuildQuestIntent, check_menu as guild_menu
from quest_guild_hunt import PROFILE as HUNT, GuildHuntIntent, check_hunt_menu

PROFILES = {
    **GODDESS_PROFILES,
    210: dict(quest=1, map='057', name='德比', choices={'accept':6, 'submit':12}, reads=(1,2,3,4,5)),
    250: dict(quest=138, map='057', name='贝乐 合成员', choices={'accept':42, 'submit':52}, reads=(1,2,12,22,32)),
    251: dict(quest=2, map='017', name='神树', choices={'accept':101, 'submit':32}, reads=(1,2,33)),
}

def profile(resource, quests=None):
    if type(resource) is not int or resource not in PROFILES:
        raise ValueError('当前任务NPC身份不符')
    if resource == 250 and type(quests) is dict and quests.get('138') == 2:
        return HUNT
    return PROFILES[resource]


def check_belle_menu(menu, choice, quests):
    check = check_hunt_menu if profile(250, quests) is HUNT else guild_menu
    check(menu, choice, quests)


def intent(resource, request_id, action, expected, *, npc, sequence):
    spec=profile(resource, expected.get('quests') if type(expected) is dict else None)
    if spec['quest']==1:
        return QuestActionIntent(request_id,action,expected,npc=npc,sequence=sequence)
    if resource in GODDESS_PROFILES:
        return GoddessQuestIntent(resource, request_id, action, expected, npc=npc, sequence=sequence)
    if spec is HUNT:
        return GuildHuntIntent(request_id, action, expected, npc=npc, sequence=sequence)
    if spec['quest']==138:
        return GuildQuestIntent(request_id,action,expected,npc=npc,sequence=sequence)
    from quest_consumption import ConsumptionQuestIntent
    return ConsumptionQuestIntent(request_id,action,expected,npc=npc,sequence=sequence)


def menu_allowed(resource, world):
    """No automatic continuation of NPC251's hidden-switch-writing completion branch.

    This is an enabled scope guard, not a claim that public logs prove hidden
    switch values. Each allowed read still requires a fresh explicit NPC request.
    """
    if resource == 300:
        return world.get('map') == '113'
    if resource in GODDESS_PROFILES:
        return world.get('map') == profile(resource)['map'] and world.get('quests_snapshot_complete') is True
    if resource == 250:
        # Only an exact current read can authorize the next stage's 62.
        # Delivery (72) is unavailable even with ten hides.
        return world.get('map') == '057' and world.get('quests_snapshot_complete') is True
    if resource != 251:
        return True
    quests=world.get('quests')
    return (world.get('map')=='017' and world.get('quests_snapshot_complete') is True
        and type(quests) is dict and quests.get('1')==2
        and ('2' not in quests or type(quests['2']) is int and quests['2']==1))
