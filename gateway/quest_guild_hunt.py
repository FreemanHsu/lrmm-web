"""NPC250 quest 139 acceptance only, from quest27_勇士工会任务.lua.

The bytecode SHA is shared with quest_guild. PCs 59..80 show choice 62
after switch 292, before 293, at Lv15+. PCs 263..278 write 293 and
StartQuest(139), then return the literal A7. Neither result proves hidden
state or persistence. Only the host can bind owner, menu, transport,
complete projected assets and the post-write receive floor. Choice 72
consumes ten 4418 and can grant pet 101 + 8000 XP; never a read action.
"""
from copy import deepcopy
import re

from npc import npc_dialog
from quest_action import _expected, _integer, _SEQUENCE_CAP
from quest_consumption import _complete_inventory
from quest_guild import HERO_FIELDS, _counter
from quest_state import parse_quest_update

PROFILE = dict(quest=139, map='057', name='贝乐 合成员', choices={'accept': 62}, reads=(1,))
MENU_TEXT = '哇，你很幸运的，我们为新人准备了一些东西，但是，是什么呢？你想拥有它们吗？'
ACCEPT_TEXT = ('OK。马吉利塔的一个暴发户想用怪物的皮制作地毯。但是他需要的是一种特殊怪物的皮——拳击兔的皮。'
               '所以你的任务是到彼斯克罗猎杀拳击兔收集10张拳击兔的皮。祝你好运。')


def available(quests):
    return (type(quests) is dict and type(quests.get('138')) is int and quests['138'] == 2
            and not any(str(n) in quests for n in range(139, 143)))


def check_hunt_menu(menu, choice, quests):
    """Opening an already completed first stage is the sole accepted read."""
    items = [dict(id=0, text=MENU_TEXT, text_encoding_valid=True),
             dict(id=62, text='想啊', text_encoding_valid=True)]
    if (type(choice) is not int or choice != 1 or not available(quests)
            or type(menu) is not dict or menu.get('resource') != 250
            or menu.get('text') != MENU_TEXT or menu.get('text_encoding_valid') is not True
            or menu.get('items') != items or menu.get('options') != items[1:]
            or any(type(r['id']) is not int or r['text_encoding_valid'] is not True
                   for r in menu['items'] + menu['options'])):
        raise ValueError('请重新向贝乐询问勇士工会第二阶段')


class GuildHuntIntent:
    """A new matching 42 and exact attributed A7, with no asset change."""

    def __init__(self, request_id, action, expected, *, npc, sequence):
        if (type(request_id) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id)
                or type(action) is not str or action != 'accept'
                or type(expected) is not dict or type(expected.get('hero')) is not dict
                or set(expected['hero']) != set(HERO_FIELDS)):
            raise ValueError('Invalid guild hunt intent')
        _integer(npc, 63, 'NPC index')
        _integer(sequence, _SEQUENCE_CAP, 'receive floor')
        _expected({k: v for k, v in expected.items() if k != 'hero'})
        _complete_inventory(expected['inventory'])
        hero = expected['hero']
        _integer(hero['level'], 65535, 'hero level')
        if (not available(expected['quests']) or hero['level'] < 15
                or type(hero['name']) is not str or not 1 <= len(hero['name'].encode('gb18030')) <= 12
                or '\0' in hero['name'] or '\ufffd' in hero['name']
                or _counter(hero['experience']) >= _counter(hero['next_experience'])):
            raise ValueError('Invalid guild hunt precondition')
        self._public = dict(kind='quest_action', request_id=request_id, action=action,
                            quest=139, npc=npc, expected=deepcopy(expected))
        self._sequence, self._status, self._observed = sequence, 'pending', None
        self.experience = hero['experience']

    def inventory(self):
        return deepcopy(self._public['expected']['inventory'])

    def public(self):
        return deepcopy(dict(self._public, status=self._status, observed=self._observed))

    def finish(self, status='unconfirmed'):
        if self._status == 'pending':
            if status not in ('unconfirmed', 'conflict'):
                raise ValueError('Invalid guild hunt outcome')
            self._status = status
        return self._status

    def observe(self, body, *, sequence, inventory, experience):
        if self._status != 'pending':
            return self._status
        _integer(sequence, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid guild hunt observation')
        if body[0] in (0x43, 0x68):
            return self.finish()
        _complete_inventory(inventory)
        if (inventory != self._public['expected']['inventory'] or experience != self.experience
                or body[0] in (0x67, 0x85, 0xb6, 0xb8)):
            return self.finish('conflict')
        if body[0] in (0x42, 0xa7):
            receipts = deepcopy(self._observed) or dict(quest=None, dialog=None)
            if body[0] == 0x42:
                row = parse_quest_update(body)
                if row != dict(quest=139, state=1):
                    return self.finish('conflict')
                receipts['quest'] = row
            else:
                dialog = npc_dialog(body)
                if (dialog['npc'] != self._public['npc']
                        or bytes(body[3:]) != b'\x01\0\0' + ACCEPT_TEXT.encode('gb18030') + b'\0'):
                    return self.finish('conflict')
                receipts['dialog'] = dialog
            self._observed = receipts
            if receipts['quest'] and receipts['dialog']:
                self._status = 'confirmed'
        self._sequence = sequence
        return None if self._status == 'pending' else self._status
