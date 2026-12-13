"""Bounded quest26–29 branches. See docs/evidence/t1802-world/guild.md.

Script outputs are branches, not receipts. Each 85 must match the full applied
bag and A7. Every delivery also requires its exact 42 and cumulative B6.
The stone never replies, so the host can only seal a local send marker.
"""
from copy import deepcopy
import re

from gameplay import inventory_delta
from npc import npc_dialog
from player_growth import player_growth_notice
from quest_action import _expected, _integer, _SEQUENCE_CAP
from quest_consumption import _complete_inventory
from quest_guild import HERO_FIELDS, _counter
from quest_guild_hunt import MENU_TEXT, reward_pet
from quest_guild_tracks import TRACKS, TRACK_MENUS, TRACK_REPLIES, REFUSALS, SILENT_ACCEPT, track_stage, pet_slot
from quest_level_reward import check_growth, advance_level
from quest_state import parse_quest_update

BELLE = {
    140: dict(quest=140, map='057', name='贝乐 合成员', choices={'accept': 92, 'submit': 102}, reads=(1, 82)),
    141: dict(quest=141, map='057', name='贝乐 合成员', choices={'accept': 122, 'submit': 132}, reads=(1, 112)),
    142: dict(quest=142, map='057', name='贝乐 合成员', choices={'accept': 152}, reads=(1, 142)),
}
DELIVERY_SHA256 = 'b5ed802697d7100720eadf528763efbc45e956310b1d46f0cb941eeae78e4d75'
OBJECTS = {
    206: dict(quest=145, map='059', name='农场主', choices={'accept': 12}, reads=(1, 2)),
    205: dict(quest=145, map='063', name='水果商贩', choices={'submit': 2}, reads=(1,)),
    320: dict(quest=140, map='015', name='香气之树', choices={'gather': 2}, reads=(1,)),
    268: dict(quest=141, map='084', name='久远的石碑', choices={'inspect': 12}, reads=(1, 2)),
    311: dict(quest=142, map='059', name='媞特', choices={'submit': 12}, reads=(1, 2)),
}
# (resource, quest, active, request) -> exact menu
MENUS = {
    **TRACK_MENUS,
    (206, 145, False, 1): ('嘿，你看起来像一个游客。你能帮我吗？', 2, '我能做些什么呢？'),
    (206, 145, False, 2): ('我本来是要送东西到黑尔斯波的，但是我这边还有其他事情要做。所以......你能帮我吗？', 12, '好的'),
    (205, 145, True, 1): ('我订购的水果送来了吗？嗯..你是谁？', 2, '我来了一箱水果'),
    (250, 140, False, 1): (MENU_TEXT, 82, '想啊'),
    (250, 140, False, 82): ('好吧。我会告诉你一个新的任务。马吉利塔杂货商人需要一种材料制作药水。水果名称叫香柚。只能从欧文草原的香柚树上得到。您应该四处好好的找找，因为它是很难找到的。而且...', 92, '而且什么？'),
    (250, 140, True, 1): ('采摘到需要的水果了吗？', 102, '好的，给你'),
    (250, 141, False, 1): (MENU_TEXT, 112, '想啊'),
    (250, 141, False, 112): ('OK。我要告诉你新的任务。黑尔斯波警卫队委托我们到劳吉塔地下4层去确认一下古老石碑上面的内容。我们会准备好住宿和食物的，这是我刚收到的委托，你想试试吗？', 122, '好的'),
    (250, 141, True, 1): ('你已经探索过了？', 132, '是的，很简单'),
    (250, 142, False, 1): ('这是最后一个任务了.', 142, '我该怎么做呢？'),
    (250, 142, False, 142): ('嗯..这个箱子散发着恶臭...虽然如此，但是你还是要帮我把它转交给米格瑞塔的媞特吧', 152, '好的'),
    (320, 140, True, 1): ('我是散发着香气的香柚树，我还没有被人采摘过，所以有很多果实，你想干什么呢？', 2, '采摘水果'),
    (268, 141, True, 1): ('我是一个古老的石碑', 2, '检查一下内容。'),
    (268, 141, True, 2): ('地下4层挖出了……，这真是一件愚蠢的事情', 12, '恩，看过内容了'),
    (311, 142, True, 1): ('啊~我一直在等你..你带来箱子了吗？', 2, '是的'),
    (311, 142, True, 2): ('这就是我一直在寻找的，谢谢你了。也许我太……', 12, '什么？'),
}
FRUIT = {
    4419: '你采摘到了一个未熟的香柚，它不能吃也不能入药',
    4420: '你采摘到了一个熟透的香柚，它虽然美味可口，但是不能入药',
    4421: '你采摘到了一个醇香的香柚，它不但美味可口，而且还能入药',
}
REPLIES = {
    **TRACK_REPLIES,
    (145, 'accept'): '这是一箱水果，你帮我送到黑尔斯波的水果商贩那里吧。要注意安全哦，这天真够热的',
    (145, 'submit'): '嗯，这箱水果不错，谢谢你了',
    (140, 'accept'): '我们需要10年以上醇香的香柚10个，但是它们很难区分，你必要要像蜜蜂一样的辛勤的工作才能找到哦。谢谢了。',
    (140, 'submit'): '哦~10年以上的醇香的香柚。谢谢你的努力这是杂货商人留下的礼物，请收好',
    (141, 'accept'): '好吧。劳吉塔地下城位于黑尔斯波，这是很容易找到。当你完成后来找我，我会送你一件礼物。谢谢。',
    (141, 'submit'): '哦，你看过石碑的内容了，能讲给我听听吗？这是给你的礼物，请收好',
    (142, 'accept'): '拿好这个箱子。您不需要再来找我了..',
    (142, 'submit'): '当你老了，你就会明白的。这是给你的经验',
}
REFUSAL = '你已经查看过石碑的内容了吗？'
REWARDS = {(143, 'submit'): 4435, (140, 'submit'): 876, (141, 'submit'): 875, (142, 'accept'): 4422, (145, 'accept'): 4423}
COSTS = {(132, 'submit'): (4410, 6), (133, 'submit'): (4411, 2), (144, 'submit'): (4436, 1),
         (140, 'submit'): (4421, 10), (142, 'submit'): (4422, 1), (145, 'submit'): (4423, 1)}
LEVELS = {132: 1, 133: 30, 143: 1, 144: 20, 140: 20, 141: 25, 142: 25, 145: 1}
EXPERIENCE = {132: 600, 133: 20000, 143: 600, 144: 8100, 140: 23000, 141: 23000, 142: 23000, 145: 8000}
ATTRS = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def stage(quests):
    if type(quests) is not dict:
        raise ValueError('等待勇士工会任务列表')
    for q in range(138, 143):
        if type(quests.get(str(q))) is not int or quests.get(str(q)) != 2:
            if (q < 140 or any(str(n) in quests for n in range(q + 1, 143))
                    or str(q) in quests and (type(quests[str(q)]) is not int or quests[str(q)] != 1)):
                break
            return q
    raise ValueError('当前勇士工会任务阶段不可操作')


def delivery_stage(resource, quests):
    if resource in TRACKS:
        return track_stage(resource, quests)
    if resource in (205, 206):
        # NPC219's unrelated quest146 writes EndQuest(145) in this build.
        # It is not an alternative proof of the fruit box handoff.
        if '146' in quests or ('145' in quests and (type(quests['145']) is not int or quests['145'] != 1)):
            raise ValueError('请先核对水果外卖记录')
        return 145
    return stage(quests)


def check_menu(menu, choice, quests, name=None):
    q = delivery_stage(menu['resource'], quests)
    raw = MENUS.get((menu['resource'], q, str(q) in quests, choice))
    if raw is None or type(choice) is not int:
        raise ValueError('任务菜单路径不符')
    text, option, label = raw
    if '{name}' in text:
        if not name:
            raise ValueError('请核对任务角色名')
        text = text.format(name=name)
    items = [dict(id=0, text=text, text_encoding_valid=True),
             dict(id=option, text=label, text_encoding_valid=True)]
    if (menu.get('text') != text or menu.get('text_encoding_valid') is not True
            or menu.get('items') != items or menu.get('options') != items[1:]
            or any(type(row['id']) is not int or row['text_encoding_valid'] is not True
                   for row in menu['items'] + menu['options'])):
        raise ValueError('请重新打开任务菜单')


def stacks(pocket, item):
    rows = sorted((r for r in pocket.values() if r['item'] == item), key=lambda r: r['slot'])
    cap = 100 if item in FRUIT or item == 4423 else 10 if item == 4422 else 999
    if any(r['count'] > cap or any(r[k] for k in ATTRS) for r in rows):
        raise ValueError('请核对普通任务材料和奖励')
    return rows


def addition(pocket, item):
    rows = stacks(pocket, item)
    cap = 100 if item in FRUIT else 999
    if rows and item in (4422, 4423, 4435):
        raise ValueError('背包已有任务物品，请核对任务记录')
    if len(rows) > 1:
        raise ValueError('请先整理同类物品')
    if rows and rows[0]['count'] < cap:
        return dict(rows[0], count=rows[0]['count'] + 1)
    if rows or len(pocket) >= 80:
        raise ValueError('请先整理背包，保留奖励空间')
    slot = next(i for i in range(80) if str(i) not in pocket)
    return dict(slot=slot, item=item, count=1, **dict.fromkeys(ATTRS, 0))


class GuildLateIntent:
    def __init__(self, resource, request_id, action, expected, *, npc, sequence):
        if (type(request_id) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id)
                or type(expected) is not dict or type(expected.get('hero')) is not dict
                or set(expected['hero']) != set(HERO_FIELDS)):
            raise ValueError('Invalid guild request')
        _integer(npc, 63, 'NPC index')
        _integer(sequence, _SEQUENCE_CAP, 'receive floor')
        extras = {'hero', 'growth'}
        if resource == 207:
            extras.add('role_type')
            if type(expected.get('role_type')) is not int or expected['role_type'] != 3:
                raise ValueError('只有波伊可以进行该英雄任务')
        if resource == 248 and action == 'submit':
            extras.update(('roster', 'source'))
            if 'roster' not in expected:
                raise ValueError('请核对宠物口袋')
        _expected({k: v for k, v in expected.items() if k not in extras})
        _complete_inventory(expected['inventory'])
        hero, quests = expected['hero'], expected['quests']
        _integer(hero['level'], 65535, 'hero level')
        q = delivery_stage(resource, quests)
        spec = TRACKS[resource][q] if resource in TRACKS else BELLE[q] if resource == 250 else OBJECTS.get(resource)
        if (spec is None or spec['quest'] != q or type(action) is not str or action not in spec['choices']
                or (action == 'accept') == (str(q) in quests)
                or type(hero['name']) is not str or not 1 <= len(hero['name'].encode('gb18030')) <= 12
                or '\0' in hero['name'] or '\ufffd' in hero['name'] or hero['level'] < LEVELS[q]):
            raise ValueError('任务条件未满足')
        xp = _counter(hero['experience'])
        self._target = check_growth(expected, EXPERIENCE[q] if action == 'submit' else 0)
        self._public = dict(kind='quest_action', request_id=request_id, action=action,
                            quest=q, npc=npc, expected=deepcopy(expected))
        self._status, self._observed, self._sequence = 'pending', None, sequence
        self._bag, self.experience = deepcopy(expected['inventory']), hero['experience']
        self._xp = str(xp + EXPERIENCE[q]) if action == 'submit' else None
        self._key = (q, action)
        self._silent = action == 'accept' and q in SILENT_ACCEPT
        self._reply = REPLIES.get(self._key, '').format(name=hero['name'])
        self._pet = resource == 248 and action == 'submit'
        if self._pet:
            if ('source' in expected) != (q == 143):
                raise ValueError('宠物交付前像不匹配')
            self._pet_slot = pet_slot(q, expected)
        self._log = dict(quest=q, state=1 if action == 'accept' else 2) if action in ('accept', 'submit') else None
        pocket = deepcopy(self._bag['pocket'])
        self._cost, self._items = [], {}
        if self._key in COSTS:
            item, needed = COSTS[self._key]
            self._cost = stacks(pocket, item)
            if sum(r['count'] for r in self._cost) != needed:
                raise ValueError('请核对交付物品的准确数量')
            for row in self._cost:
                del pocket[str(row['slot'])]
        if action == 'gather':
            if sum(r['count'] for r in stacks(pocket, 4421)) >= 10:
                raise ValueError('已采够十个熟的香柚')
            self._items = {item: addition(pocket, item) for item in FRUIT}
        elif self._key in REWARDS:
            item = REWARDS[self._key]
            self._items = {item: addition(pocket, item)}

    def public(self):
        return deepcopy(dict(self._public, status=self._status, observed=self._observed))

    def inventory(self):
        return deepcopy(self._bag)

    def finish(self, status='unconfirmed'):
        if self._status == 'pending':
            if status not in ('unconfirmed', 'conflict') and not (
                    status == 'sent' and self._key == (141, 'inspect') and self._observed is None):
                raise ValueError('Invalid guild outcome')
            self._status = status
        return self._status

    def observe(self, body, *, sequence, inventory, experience, pet_projection=None):
        if self._status != 'pending':
            return self._status
        _integer(sequence, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid guild receipt')
        _complete_inventory(inventory)
        op = body[0]
        if op in (0x43, 0x68):
            return self.finish()
        result = deepcopy(self._observed) or dict(quest=None, dialog=None, consumed=[], item=None, experience=None)
        if self._target and self._observed is None:
            result['growth'] = None
        if self._pet and self._observed is None:
            result['pet'] = None
        bag, xp = self.inventory(), self.experience
        if op == 0x42:
            if result['quest'] or parse_quest_update(body) != self._log:
                return self.finish('conflict')
            result['quest'] = self._log
        elif op == 0xa7:
            d = npc_dialog(body)
            if (result['dialog'] or d['npc'] != self._public['npc'] or
                    bytes(body[3:]) != b'\x01\0\0' + d['text'].encode('gb18030') + b'\0'):
                return self.finish('conflict')
            if (self._key[1] == 'submit' and self._observed is None
                    and d['text'] == (REFUSAL if self._key[0] == 141 else REFUSALS.get(self._key[0]))):
                if bag != inventory or xp != experience:
                    return self.finish('conflict')
                result['dialog'] = d
                self._status, self._observed = 'rejected', result
                return self._status
            if (d['text'] not in FRUIT.values() if self._key[1] == 'gather'
                    else not self._reply or d['text'] != self._reply):
                return self.finish('conflict')
            result['dialog'] = d
        elif op == 0x85:
            slot, item = inventory_delta(body)
            n = len(result['consumed'])
            if n < len(self._cost):
                if bytes(body) != bytes([0x85, self._cost[n]['slot'], 0]):
                    return self.finish('conflict')
                result['consumed'].append(bag['pocket'].pop(str(slot)))
            elif item is None or result['item'] or self._items.get(item['item']) != item:
                return self.finish('conflict')
            else:
                bag['pocket'][str(slot)] = result['item'] = item
        elif op == 0xb6:
            if not self._xp or result['experience'] or player_growth_notice(body) != {'experience': self._xp}:
                return self.finish('conflict')
            if self._target and (not result['growth'] or result['growth']['level'] != self._target
                                 or result['growth']['skill_points'] is None):
                return self.finish('conflict')
            result['experience'] = xp = self._xp
        elif op in (0x67, 0x91):
            if not self._pet or result['pet'] is not None:
                return self.finish('conflict')
            if self._key[0] == 143:
                if bytes(body) != bytes((0x91, self._pet_slot)) or pet_projection is not None:
                    return self.finish('conflict')
                result['pet'] = deepcopy(self._public['expected']['source'])
            else:
                if op != 0x67 or reward_pet(body, 144) != pet_projection or pet_projection['view']['slot'] != self._pet_slot:
                    return self.finish('conflict')
                result['pet'] = {k: pet_projection['view'][k] for k in ('storage', 'slot', 'resource', 'variant', 'level')}
                result['pet']['raw_hash'] = pet_projection['origin']['raw_hash']
        elif op in (0xb8, 0x46):
            if not self._target or result['experience']:
                return self.finish('conflict')
            try:
                result['growth'] = advance_level(body, self._public['expected'], self._target, result['growth'])
            except ValueError:
                return self.finish('conflict')
        if (bag != inventory or xp != experience or
                self._key[1] == 'gather' and result['dialog'] and result['item']
                and FRUIT[result['item']['item']] != result['dialog']['text']):
            return self.finish('conflict')
        self._bag, self.experience, self._sequence = bag, xp, sequence
        if any(result.values()):
            self._observed = result
        if ((self._silent or result['dialog']) and (not self._pet or result['pet'])
                and result['quest'] == self._log and result['experience'] == self._xp
                and len(result['consumed']) == len(self._cost) and bool(result['item']) == bool(self._items)):
            self._status = 'confirmed'
            return self._status
        return None
