"""女神的祝福 104..106, from 任务quest_220.lua NPC263, 220 and 217.

Each choice 1 is a read. Choice 12 starts one log and writes a switch.
Choice 2 only tests item presence and changes switches + the log. Both
the GP and later free point rewards are comments. NPC296 is excluded as
its branch removes all three relics. The host owns applied asset continuity, the
actual write floor and A7 attribution. No hidden-switch or save ACK exists.
"""
from copy import deepcopy
import re

from npc import npc_dialog
from quest_action import _expected, _integer, _SEQUENCE_CAP
from quest_consumption import _complete_inventory
from quest_guild import HERO_FIELDS, _counter
from quest_state import parse_quest_update

SOURCE_SHA256 = '1716eae73117663d47928465c18e5e59ddc5ed8edf504e297615f13eb1a95c73'
PROFILES = {
    263: dict(quest=104, map='017', name='埃克特', item=178, choices={'accept': 12, 'submit': 2}, reads=(1,)),
    220: dict(quest=105, map='014', name='凌柏林', item=179, choices={'accept': 12, 'submit': 2}, reads=(1,)),
    217: dict(quest=106, map='002', name='洛维德', item=180, choices={'accept': 12, 'submit': 2}, reads=(1,)),
}
MENUS = {
    104: {
        'accept': ('你真是前途无量啊！我是警卫队长埃克特，女神的神殿已经被怪物袭击。问题是，由于长时间的和平，士兵们变得很散漫了。'
                   '如果你能找到祝福的项链，我就会给你1000GP作为奖励。抓住飞天猪和奶嘴鹰就能得到', 12, '好吧，我会帮助你。'),
        'submit': ('你找到了祝福的项链吗？', 2, '是的'),
    },
    105: {
        'accept': ('你是来帮我吗？哦，谢天谢地！女神的腰带？我怀疑是刺刺猪和绿蔬偷走的，但是对我来说他们太强大了。'
                   '我给你1000GP，如果你能帮我把它找回来的话。', 12, '我是一个经得住考验的勇士'),
        'submit': ('你找到了女神的腰带？', 2, '是的'),
    },
    106: {
        'accept': ('哦，你是一个新猎人吧？帮帮我吧！我被怪物攻击受伤了，我需要有精灵的戒指才能痊愈，'
                   '抓住飞天龙和红眼蓝鲸就能找到戒指。你能找回来吗？', 12, '好的，没有问题'),
        'submit': ('你找到了精灵的戒指？', 2, '找到了'),
    },
}
REPLIES = {
    104: dict(accept='好，我相信你。祝你好运。',
              submit='好东西！不错小伙子！你需要的其他东西可以到伊斯拉布湿地去找凌柏林(X:214, Y:165)，他会想办法帮助你的',
              missing='如果你忘记了自己需要做什么任务，你可以点击屏幕右下角的“任务”按钮'),
    105: dict(accept='呵呵，我讨厌懦夫。请快帮我！',
              submit='非常感谢你！我要是像你一样勇猛就好了。现在你到黑尔斯波入口找警卫兵洛维德吧(X:227, Y:62)，他需要你的帮助。',
              missing='我需要你的帮助找到女神的腰带，抓住刺刺猪和绿蔬就能得到！拜托了！'),
    106: dict(accept='快点...我的身体越来越弱了',
              submit='哦，谢谢你，我感觉好多了！你终于找到第三件宝贝。现在去找鲁狄斯的杰里西（X：47 Y：158）吧，他会带给你女神的祝福的。',
              missing='快点给我精灵的戒指，谢谢。。'),
}


def _stage(quest, quests):
    if (type(quests) is not dict or any(quests.get(str(q)) != 2 for q in range(104, quest))
            or any(str(q) in quests for q in range(quest + 1, 108))):
        raise ValueError('Unexpected goddess quest chain')
    if str(quest) not in quests:
        return 'accept'
    if type(quests[str(quest)]) is int and quests[str(quest)] == 1:
        return 'submit'
    raise ValueError('Unexpected goddess quest stage')


def check_menu(menu, choice, quests):
    quest = PROFILES[menu['resource']]['quest']
    text, option, label = MENUS[quest][_stage(quest, quests)]
    items = [dict(id=0, text=text, text_encoding_valid=True),
             dict(id=option, text=label, text_encoding_valid=True)]
    if (type(choice) is not int or choice != 1 or menu.get('text') != text
            or menu.get('text_encoding_valid') is not True or menu.get('items') != items
            or menu.get('options') != items[1:]
            or any(type(r['id']) is not int or r['text_encoding_valid'] is not True
                   for r in menu['items'] + menu['options'])):
        raise ValueError('女神的祝福任务菜单不符')


class GoddessQuestIntent:
    """Exact log plus exact A7. A no-item reply alone can reject submission."""

    def __init__(self, resource, request_id, action, expected, *, npc, sequence):
        if (type(resource) is not int or resource not in PROFILES
                or type(request_id) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id)
                or type(action) is not str or type(expected) is not dict
                or type(expected.get('hero')) is not dict or set(expected['hero']) != set(HERO_FIELDS)):
            raise ValueError('Invalid goddess quest intent')
        _integer(npc, 63, 'NPC index')
        _integer(sequence, _SEQUENCE_CAP, 'receive floor')
        _expected({k: v for k, v in expected.items() if k != 'hero'})
        _complete_inventory(expected['inventory'])
        spec, hero = PROFILES[resource], expected['hero']
        quest = spec['quest']
        _integer(hero['level'], 65535, 'hero level')
        if (action != _stage(quest, expected['quests']) or hero['level'] < 6
                or type(hero['name']) is not str or not 1 <= len(hero['name'].encode('gb18030')) <= 12
                or '\0' in hero['name'] or '\ufffd' in hero['name']
                or _counter(hero['experience']) >= _counter(hero['next_experience'])):
            raise ValueError('Invalid goddess quest precondition')
        self._public = dict(kind='quest_action', request_id=request_id, action=action,
                            quest=quest, npc=npc, expected=deepcopy(expected))
        self._target = dict(quest=quest, state=1 if action == 'accept' else 2)
        self._has_item = any(item['item'] == spec['item'] for item in expected['inventory']['pocket'].values())
        self._sequence, self._status, self._observed = sequence, 'pending', None

    def public(self):
        return deepcopy(dict(self._public, status=self._status, observed=self._observed))

    def finish(self, status='unconfirmed'):
        if self._status == 'pending':
            if status not in ('unconfirmed', 'conflict'):
                raise ValueError('Invalid goddess quest outcome')
            self._status = status
        return self._status

    def observe(self, body, *, sequence):
        if self._status != 'pending':
            return self._status
        _integer(sequence, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid goddess quest observation')
        if body[0] in (0x43, 0x68):
            return self.finish()
        if body[0] not in (0x42, 0xa7):
            self._sequence = sequence
            return None
        observed = deepcopy(self._observed) or dict(quest=None, dialog=None)
        action, replies = self._public['action'], REPLIES[self._public['quest']]
        if body[0] == 0x42:
            row = parse_quest_update(body)
            if row != self._target:
                return self.finish('conflict')
            observed['quest'] = row
        else:
            dialog = npc_dialog(body)
            if (dialog['npc'] != self._public['npc'] or dialog['text_encoding_valid'] is not True
                    or bytes(body[3:]) != b'\x01\0\0' + dialog['text'].encode('gb18030') + b'\0'):
                return self.finish('conflict')
            if action == 'submit' and dialog['text'] == replies['missing']:
                if self._observed is not None:
                    return self.finish('conflict')
                self._status = 'rejected'
            elif dialog['text'] != replies[action]:
                return self.finish('conflict')
            observed['dialog'] = dialog
        self._observed, self._sequence = observed, sequence
        if observed['quest'] and observed['dialog']:
            if action == 'submit' and not self._has_item:
                return self.finish('conflict')
            self._status = 'confirmed'
        return None if self._status == 'pending' else self._status
