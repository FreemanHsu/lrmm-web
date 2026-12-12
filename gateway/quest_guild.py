"""NPC250 / quest 138, first stage only. Pure menu and evidence rules.

quest27_勇士工会任务.lua (Lua 5.1), NPC_QUEST_250, PCs 1..262 and 493.
42 returns no values after AddSwitchCount(291,1), StartQuest(138).
52 does not check that the quest is active. It ignores all award results,
so only an attributed A7 plus the actual item, XP and log deltas suffice.
Neither operation proves hidden switches, atomicity or persistence.
"""
from copy import deepcopy
import re

from gameplay import inventory_delta
from npc import npc_dialog
from player_growth import player_growth_notice
from quest_action import _expected, _integer, _SEQUENCE_CAP
from quest_consumption import _complete_inventory
from quest_state import parse_quest_update

SOURCE_SHA256 = '90d7d47abbe866b170ce8c95085e009496fc29d1c5a435c7a8586f19a0662bd1'
HERO_FIELDS = ('name', 'level', 'experience', 'next_experience')
MENUS = {
    1: ('欢迎光临马吉利塔唯一的工会——勇士工会。你想加入我们工会，是不是？', 2, '唯一的吗？合成工会发生了什么事？'),
    2: ('不要拿我们与合成工会相提并论。我们勇士工会是老字号工会，传说中勇士都是贵族的保镖。所以我们和合成工会有很大的不同。', 12, '哦..原来是这样'),
    12: ('你怎么这种反应？感到惊讶，是不是......嗯，你看起来像是一个新人。随着时间的推移，你会认可它的。啊..你来加入我们吗？', 22, '是的'),
    22: ('你很幸运，我们一般只接受高级猎人的要求，但我们也有特殊时候。一般对于新人想加入我们工会，我们都要进行简单的考验，通过了才能成为我们的会员', 32, '什么考验？'),
    32: ('我们只考验你们的基本能力。但是你要加入我们，你必须得有10级。很简单不是吗？', 42, '好的，待会见'),
}
SUBMIT_MENU = ('入会考验并不困难。你已经达到10级了吗？', 52, '是的')
AWARD_TEXT = ('恭喜你,{name} ，你已经是我们工会的一员了。作为一个新人，你还有更多的事情要做，'
              '如果你努力了，你将成为一个更强大勇士。好了，15级的时候再来找我吧')


def check_menu(menu, choice, quests):
    """Bind each server menu to the precise reviewed read that produced it."""
    if '138' not in quests:
        text, option, label = MENUS[choice]
    elif quests['138'] == 1 and choice == 1:
        text, option, label = SUBMIT_MENU
    else:
        raise ValueError('Unexpected guild quest stage')
    items = [dict(id=0, text=text, text_encoding_valid=True),
             dict(id=option, text=label, text_encoding_valid=True)]
    if (menu['text'] != text or menu['text_encoding_valid'] is not True
            or menu['items'] != items or menu['options'] != items[1:]
            or any(item['text_encoding_valid'] is not True or type(item['id']) is not int
                   for item in menu['items'])):
        raise ValueError('Unexpected guild quest menu')


def _counter(value):
    if (type(value) is not str or not re.fullmatch(r'0|[1-9][0-9]{0,19}', value)
            or int(value) >= 2**64):
        raise ValueError('Invalid guild quest experience')
    return int(value)


class GuildQuestIntent:
    """Check projected owner/bag against each fresh wire delta before confirming.

    As in T201, the first empty pocket slot is used for a new item. The web
    scope excludes pre-existing certificates and crossing a level boundary.
    ZoneServer AddHeroExp 08077bd9 -> Q_AddExp 080b496d -> AddExp 080b47ee
    -> SendRefreshExpPercentData 0809cb26 (B6, actor=3, absolute u64).
    """
    def __init__(self, request_id, action, expected, *, npc, sequence):
        if (type(request_id) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id)
                or type(action) is not str or action not in ('accept', 'submit')
                or type(expected) is not dict or type(expected.get('hero')) is not dict
                or set(expected['hero']) != set(HERO_FIELDS)):
            raise ValueError('Invalid guild quest intent')
        _integer(npc, 63, 'NPC index')
        _integer(sequence, _SEQUENCE_CAP, 'receive floor')
        _expected({k: v for k, v in expected.items() if k != 'hero'})
        _complete_inventory(expected['inventory'])
        hero, quests = expected['hero'], expected['quests']
        _integer(hero['level'], 65535, 'hero level')
        if (type(hero['name']) is not str or not 1 <= len(hero['name'].encode('gb18030')) <= 12
                or '\0' in hero['name'] or '\ufffd' in hero['name'] or hero['level'] < 1
                or (action == 'accept' and '138' in quests)
                or (action == 'submit' and quests.get('138') != 1)
                or any(str(q) in quests for q in range(139, 143))):
            raise ValueError('Invalid guild quest precondition')
        xp, limit = _counter(hero['experience']), _counter(hero['next_experience'])
        pocket = expected['inventory']['pocket']
        if (xp >= limit or any(row['item'] == 4417 for row in pocket.values())
                or action == 'submit' and (hero['level'] < 10 or xp + 600 >= limit or len(pocket) == 80)):
            raise ValueError('Unsupported guild quest reward baseline')
        self._public = dict(kind='quest_action', request_id=request_id, action=action,
                            quest=138, npc=npc, expected=deepcopy(expected))
        self._target = dict(quest=138, state=1 if action == 'accept' else 2)
        self._sequence, self._state, self._observed = sequence, 'pending', None
        self._inventory = deepcopy(expected['inventory'])
        self.experience = hero['experience']
        if action == 'submit':
            slot = next(i for i in range(80) if str(i) not in pocket)
            self._item = dict(slot=slot, item=4417, count=1, option=0, option_level=0,
                              duration=0, synergy=0, synergy_level=0)
            self._xp = str(xp + 600)
            self._text = AWARD_TEXT.format(name=hero['name'])

    def public(self):
        return deepcopy(dict(self._public, status=self._state, observed=self._observed))

    def inventory(self):
        return deepcopy(self._inventory)

    def finish(self, status='unconfirmed'):
        if self._state == 'pending':
            if status not in ('unconfirmed', 'conflict'):
                raise ValueError('Invalid guild quest outcome')
            self._state = status
        return self._state

    def observe(self, body, *, sequence, inventory, experience):
        if self._state != 'pending':
            return self._state
        _integer(sequence, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid guild quest observation')
        _complete_inventory(inventory)
        opcode = body[0]
        if opcode in (0x43, 0x68):
            return self.finish()
        receipts = deepcopy(self._observed) or dict(quest=None, dialog=None, item=None, experience=None)
        bag, xp = self.inventory(), self.experience
        submit = self._public['action'] == 'submit'
        if opcode == 0x42:
            row = parse_quest_update(body)
            if row != self._target:
                return self.finish('conflict')
            receipts['quest'] = row
        elif opcode == 0x85:
            slot, item = inventory_delta(body)
            if not submit or item != self._item:
                return self.finish('conflict')
            bag['pocket'][str(slot)] = receipts['item'] = item
        elif opcode in (0xb6, 0xb8):
            notice = player_growth_notice(body)
            if not submit or notice != {'experience': self._xp}:
                return self.finish('conflict')
            xp = receipts['experience'] = notice['experience']
        elif opcode == 0xa7:
            dialog = npc_dialog(body)
            if (not submit or dialog['npc'] != self._public['npc']
                    or bytes(body[3:]) != b'\x01\0\0' + self._text.encode('gb18030') + b'\0'):
                return self.finish('conflict')
            receipts['dialog'] = dialog
        if bag != inventory or xp != experience:
            return self.finish('conflict')
        self._inventory, self.experience, self._sequence = bag, xp, sequence
        if any(value is not None for value in receipts.values()):
            self._observed = receipts
        if receipts['quest'] and (not submit or all(receipts.values())):
            self._state = 'confirmed'
            return self._state
        return None
