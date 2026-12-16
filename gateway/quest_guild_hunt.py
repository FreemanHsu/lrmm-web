"""NPC250 quest 139 acceptance and bounded delivery, quest27_勇士工会任务.lua.

The bytecode SHA is shared with quest_guild. PCs 59..80 show choice 62
after switch 292, before 293, at Lv15+. PCs 263..278 write 293 and
StartQuest(139), then return the literal A7. Neither result proves hidden
state or persistence. Only the host can bind owner, menu, transport,
complete projected assets and the post-write receive floor. Choice 72
consumes ten 4418 and can grant pet 101 + 8000 XP. PCs 280..321 ignore
individual return values. Reject partial results even with the success text.
T201/T225: 67 contains an actual random new pocket record, not a template.
"""
from copy import deepcopy
import re

from npc import npc_dialog
from pet_view import PetView
from player_growth import player_growth_notice
from quest_action import _expected, _integer, _SEQUENCE_CAP
from quest_consumption import _complete_inventory
from quest_guild import HERO_FIELDS, _counter
from quest_state import parse_quest_update

PROFILE = dict(quest=139, map='057', name='贝乐 合成员', choices={'accept': 62, 'submit': 72}, reads=(1,))
DELIVERY_MENU = '收集10张拳击兔的皮，这很容易...你做到了吗？'
DELIVERY_TEXT = ('我已经收到了10张拳击兔的皮。这是给你的薪酬，这是不是不够，但是对于新人来说已经足够了。'
                 '不要失望，当你达到更高等级的时候，你会得到更多的回报的，好好努力')
MENU_TEXT = '哇，你很幸运的，我们为新人准备了一些东西，但是，是什么呢？你想拥有它们吗？'
ACCEPT_TEXT = ('OK。马吉利塔的一个暴发户想用怪物的皮制作地毯。但是他需要的是一种特殊怪物的皮——拳击兔的皮。'
               '所以你的任务是到彼斯克罗猎杀拳击兔收集10张拳击兔的皮。祝你好运。')


def available(quests, submit=False):
    return (type(quests) is dict and type(quests.get('138')) is int and quests['138'] == 2
            and (type(quests.get('139')) is int and quests['139'] == 1 if submit else '139' not in quests)
            and not any(str(n) in quests for n in range(140, 143)))


def check_hunt_menu(menu, choice, quests):
    """Opening an already completed first stage is the sole accepted read."""
    submit = available(quests, True)
    text, branch, label = (DELIVERY_MENU, 72, '是的') if submit else (MENU_TEXT, 62, '想啊')
    items = [dict(id=0, text=text, text_encoding_valid=True),
             dict(id=branch, text=label, text_encoding_valid=True)]
    if (type(choice) is not int or choice != 1 or not available(quests, submit)
            or type(menu) is not dict or menu.get('resource') != 250
            or menu.get('text') != text or menu.get('text_encoding_valid') is not True
            or menu.get('items') != items or menu.get('options') != items[1:]
            or any(type(r['id']) is not int or r['text_encoding_valid'] is not True
                   for r in menu['items'] + menu['options'])):
        raise ValueError('请重新向贝乐询问勇士工会第二阶段')


def roster_preimage(snapshot):
    """Compact client binding. The session also freezes the entire lifecycle."""
    slots = {}
    for key, record in snapshot['records'].items():
        p = record['projection']
        if p['view']['storage'] != 1 or key != f"1:{p['view']['slot']}":
            raise ValueError('交付前请收回出战宠物')
        slots[key] = [record['generation'], p['revision'], p['origin']['raw_hash']]
    return dict(revision=snapshot['revision'], slots=slots)


def _first_free(roster, *, removing=False):
    if (type(roster) is not dict or set(roster) != {'revision', 'slots'}
            or type(roster['slots']) is not dict or len(roster['slots']) > (20 if removing else 19)):
        raise ValueError('请为任务奖励保留一个宠物口袋空位')
    _integer(roster['revision'], _SEQUENCE_CAP, 'roster revision')
    for key, token in roster['slots'].items():
        if (type(key) is not str or not re.fullmatch(r'1:(?:[0-9]|1[0-9])', key)
                or type(token) is not list or len(token) != 3
                or type(token[2]) is not str or not re.fullmatch(r'[0-9a-f]{64}', token[2])):
            raise ValueError('Invalid quest pet preimage')
        _integer(token[0], _SEQUENCE_CAP, 'generation')
        _integer(token[1], _SEQUENCE_CAP, 'projection revision')
        if not token[0] or token[0] > roster['revision'] or token[1] > roster['revision']:
            raise ValueError('Invalid quest pet revision')
    return next((n for n in range(20) if f'1:{n}' not in roster['slots']), None)


def _hide_slots(inventory):
    rows = [r for r in inventory['pocket'].values() if r['item'] == 4418]
    if (sum(r['count'] for r in rows) != 10 or
            any(r[k] for r in rows for k in ('option', 'option_level', 'duration', 'synergy', 'synergy_level'))):
        raise ValueError('仅支持背包中恰好十张普通莱皮恩的皮')
    return sorted(r['slot'] for r in rows)


REWARD_PETS = {139: (101, 18), 144: (29, 20)}


def reward_pet(body, quest=139):
    resource, level = REWARD_PETS[quest]
    projection = PetView.from_packet(body).public()
    row = projection['view']
    if (row['storage'] != 1 or row['resource'] != resource
            or row['variant'] != 1 or row['level'] != level or row['sex'] not in (0, 1)
            or int.from_bytes(body[34:36], 'little') != level + 25 or any(row['equipment_items'])
            or any(row['equipment_durations'])):
        raise ValueError('Unexpected guild reward pet')
    return projection


def project_reward(snapshot, body, sequence, quest=139):
    """Replay exactly one fresh 67, preserving all pre-existing pet records."""
    projection = reward_pet(body, quest)
    key = f"1:{projection['view']['slot']}"
    if key in snapshot['records']:
        raise ValueError('Guild reward cannot replace an existing pet')
    records = dict(snapshot['records'])
    records[key] = dict(generation=snapshot['next_generation'], projection=projection)
    return dict(snapshot, records=records, last_sequence=sequence,
                next_generation=snapshot['next_generation'] + 1, revision=snapshot['revision'] + 1)


class GuildHuntIntent:
    """A fresh attributed 42/A7 pair. Delivery also needs every 85, 67 and B6."""

    def __init__(self, request_id, action, expected, *, npc, sequence):
        if (type(request_id) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id)
                or type(action) is not str or action not in ('accept', 'submit')
                or type(expected) is not dict or type(expected.get('hero')) is not dict
                or set(expected['hero']) != set(HERO_FIELDS)):
            raise ValueError('Invalid guild hunt intent')
        _integer(npc, 63, 'NPC index')
        _integer(sequence, _SEQUENCE_CAP, 'receive floor')
        submit = action == 'submit'
        extras = ('hero', 'roster') if submit else ('hero',)
        _expected({k: v for k, v in expected.items() if k not in extras})
        _complete_inventory(expected['inventory'])
        hero = expected['hero']
        _integer(hero['level'], 65535, 'hero level')
        if (not available(expected['quests'], submit) or hero['level'] < 15
                or type(hero['name']) is not str or not 1 <= len(hero['name'].encode('gb18030')) <= 12
                or '\0' in hero['name'] or '\ufffd' in hero['name']
                or _counter(hero['experience']) + (8000 if submit else 0) >= _counter(hero['next_experience'])):
            raise ValueError('Invalid guild hunt precondition')
        if submit:
            self._slots = _hide_slots(expected['inventory'])
            self._pet_slot = _first_free(expected.get('roster'))
            self._xp = str(int(hero['experience']) + 8000)
        self._bag = deepcopy(expected['inventory'])
        self._public = dict(kind='quest_action', request_id=request_id, action=action,
                            quest=139, npc=npc, expected=deepcopy(expected))
        self._sequence, self._status, self._observed = sequence, 'pending', None
        self.experience = hero['experience']

    def inventory(self):
        return deepcopy(self._bag)

    def public(self):
        return deepcopy(dict(self._public, status=self._status, observed=self._observed))

    def finish(self, status='unconfirmed'):
        if self._status == 'pending':
            if status not in ('unconfirmed', 'conflict'):
                raise ValueError('Invalid guild hunt outcome')
            self._status = status
        return self._status

    def observe(self, body, *, sequence, inventory, experience, pet_projection=None):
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
        submit = self._public['action'] == 'submit'
        if body[0] == 0xb8 or not submit and body[0] in (0x67, 0x85, 0xb6):
            return self.finish('conflict')
        receipts = deepcopy(self._observed) or dict(quest=None, dialog=None)
        if submit and self._observed is None:
            receipts.update(consumed=[], pet=None, experience=None)
        bag, xp = self.inventory(), self.experience
        if body[0] == 0x42:
            row = parse_quest_update(body)
            if row != dict(quest=139, state=2 if submit else 1):
                return self.finish('conflict')
            receipts['quest'] = row
        elif body[0] == 0xa7:
            dialog = npc_dialog(body)
            text = DELIVERY_TEXT if submit else ACCEPT_TEXT
            if (dialog['npc'] != self._public['npc']
                    or bytes(body[3:]) != b'\x01\0\0' + text.encode('gb18030') + b'\0'):
                return self.finish('conflict')
            receipts['dialog'] = dialog
        elif body[0] == 0x85:
            n = len(receipts['consumed'])
            if n >= len(self._slots) or bytes(body) != bytes([0x85, self._slots[n], 0]):
                return self.finish('conflict')
            receipts['consumed'].append(bag['pocket'].pop(str(self._slots[n])))
        elif body[0] == 0xb6:
            if receipts['experience'] is not None or player_growth_notice(body) != {'experience': self._xp}:
                return self.finish('conflict')
            receipts['experience'] = xp = self._xp
        elif body[0] == 0x67:
            if receipts['pet'] is not None or pet_projection is None:
                return self.finish('conflict')
            try:
                parsed = reward_pet(body)
            except ValueError:
                return self.finish('conflict')
            pet = parsed['view']
            if parsed != pet_projection or pet['slot'] != self._pet_slot:
                return self.finish('conflict')
            receipts['pet'] = {k: pet[k] for k in ('storage', 'slot', 'resource', 'variant', 'level')}
            receipts['pet']['raw_hash'] = parsed['origin']['raw_hash']
        if bag != inventory or xp != experience:
            return self.finish('conflict')
        self._bag, self.experience, self._sequence = bag, xp, sequence
        if any(receipts.values()):
            self._observed = receipts
        if (receipts['quest'] and receipts['dialog'] and
                (not submit or receipts['pet'] and receipts['experience']
                 and len(receipts['consumed']) == len(self._slots))):
            self._status = 'confirmed'
        return None if self._status == 'pending' else self._status
