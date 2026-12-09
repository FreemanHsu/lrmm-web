"""Finite quest-1 message receipts, from T558's original NPC210 Lua.

The caller binds the current menu revision, NPC resource/map, five-coordinate
session identity, exclusive lock, request ID and actual-write RX floor. Before
EVERY observe call (including the call that can confirm), it must check the
applied full gold/inventory and non-target quests against expected. The target
quest may change only through this packet's exact 42 transition. Any drift
must finish('conflict') BEFORE observe. This module freezes those complete
baselines; it does not observe world state or establish message attribution.

Two matching messages prove only visible log/dialog results, never hidden
switch atomicity, saving, item consumption or a 3000GP reward. The script
consumes no items and changes no gold. Recovery snapshots cannot repair old
receipts. The caller must still apply/check all real world updates after any
terminal result, including a late contradictory 42 after a refusal, and
resynchronize without resending or compensating.
"""
import copy
import re

from npc import npc_dialog
from pet_revive_scroll import _inventory
from quest_state import MAX_QUEST_BODY, parse_quest_snapshot, parse_quest_update


SOURCE_SHA256 = 'cc5d7892074664bcfe834dc081a84894959e83a3522a9dd5da724a47167ff9b6'
EVIDENCE_SHA256 = '0e18e1a112cc703b5163a4ae801a04393806ef6a8ab5614d5945b94512a30d15'
# Original Lua lines 61 / 72; runtime never reads the research JSON or Lua.
_ACCEPT_TEXT = '太好了，我忘了说了，你抓住马吉利塔北部的天使蜜蜂、刺球、尖甲虫的话就能得到需要的3颗珠子'
_SUBMIT_TEXT = ('天哪，你太棒了！你已经收集了所有的珠子。许多人都不能做到这一点。'
                '现在，我终于可以相信你了。去米格瑞塔东海岸找生命之树 (X: 125, Y:87)吧。'
                '有了三颗珠子，你就可以和它对话了。作为对你不信任的歉意，我给你3000GP作为补偿')
# Lines 9..11 / 16..37 / 64: seven ordered nonempty subsets, no fuzzy matching.
_MISSING_NAMES = ('声音的起源', '声音的传播', '声音的消失')
_REFUSAL_TEXTS = frozenset(
    '你有没有物品 ' + ','.join(name for index, name in enumerate(_MISSING_NAMES)
                            if mask & (1 << index))
    for mask in range(1, 8))
_SEQUENCE_CAP = 2 ** 53 - 1


def _integer(value, maximum, name):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'Invalid quest action {name}')


def _expected(value):
    if type(value) is not dict or set(value) != {'quests', 'gold', 'inventory'}:
        raise ValueError('Invalid quest action expected fields')
    _integer(value['gold'], 0xffffffff, 'gold')
    _inventory(value['inventory'])
    quests = value['quests']
    if type(quests) is not dict or len(quests) > (MAX_QUEST_BODY - 3) // 3:
        raise ValueError('Invalid quest action complete quests')
    for key, state in quests.items():
        if (type(key) is not str or re.fullmatch(r'0|[1-9][0-9]{0,4}', key) is None
                or int(key) > 65535):
            raise ValueError('Invalid quest action quest key')
        _integer(state, 255, 'quest state')


class QuestActionIntent:
    """One accept/submit intent; only exact 42 plus exact original A7 confirms.

    Strict increasing relevant packet sequences follow the actual-write floor.
    Malformed fresh relevant packets raise without changing evidence or floor;
    the caller must close uncertainty and recover. Terminal outcomes are stable.
    Expected contains a COMPLETE 43-derived quest table and full inventory,
    whose completeness and continuity only the caller can establish. Missing
    beads do not prohibit submission: the original server decides refusal.
    """

    def __init__(self, request_id, action, expected, *, npc, sequence):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid quest action request ID')
        if type(action) is not str or action not in ('accept', 'submit'):
            raise ValueError('Invalid quest action action')
        _integer(npc, 63, 'NPC index')
        _integer(sequence, _SEQUENCE_CAP, 'receive floor')
        _expected(expected)
        if ((action == 'accept' and '1' in expected['quests'])
                or (action == 'submit' and expected['quests'].get('1') != 1)):
            raise ValueError('Invalid quest action quest precondition')
        self._public = dict(kind='quest_action', request_id=request_id, action=action,
                            quest=1, npc=npc, expected=copy.deepcopy(expected))
        self._target = {'quest': 1, 'state': 1 if action == 'accept' else 2}
        self._success_text = _ACCEPT_TEXT if action == 'accept' else _SUBMIT_TEXT
        self._sequence = sequence
        self._state = 'pending'
        self._observed = None

    def public(self):
        return copy.deepcopy(dict(self._public, status=self._state, observed=self._observed))

    def observe(self, body, *, sequence):
        if self._state != 'pending':
            return self._state
        _integer(sequence, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid quest action observation packet')
        opcode = body[0]
        if opcode not in (0x42, 0x43, 0xa7):
            return None
        observed = copy.deepcopy(self._observed)
        outcome = None
        if opcode == 0x43:
            parse_quest_snapshot(body)
            outcome = 'unconfirmed'
        else:
            if observed is None:
                observed = dict(quest=None, dialog=None)
            if opcode == 0x42:
                row = parse_quest_update(body)
                observed['quest'] = row
                if row != self._target:
                    outcome = 'conflict'
            else:
                dialog = npc_dialog(body)
                observed['dialog'] = dialog
                exact = (dialog['npc'] == self._public['npc']
                         and len(dialog['items']) == 1
                         and dialog['items'][0]['id'] == 0
                         and dialog['text_encoding_valid']
                         and bytes(body[3:]) == (b'\x01\x00\x00'
                             + dialog['text'].encode('gb18030') + b'\x00'))
                if not exact:
                    outcome = 'conflict'
                elif dialog['text'] == self._success_text:
                    pass
                elif (self._public['action'] == 'submit'
                      and dialog['text'] in _REFUSAL_TEXTS):
                    # Do not infer GetItemCount's search scope from local bag
                    # contents. Only the precise original branch is a refusal.
                    outcome = ('rejected' if self._observed is None else 'conflict')
                else:
                    outcome = 'conflict'
            if (outcome is None and observed['quest'] == self._target
                    and observed['dialog'] is not None):
                outcome = 'confirmed'
        # All relevant parsing completes before either evidence or floor changes.
        self._observed = observed
        self._sequence = sequence
        if outcome is not None:
            self._state = outcome
        return outcome

    def finish(self, status='unconfirmed'):
        """Seal interrupted/ambiguous evidence; never manufacture an ACK."""
        if self._state != 'pending':
            return self._state
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid quest action finish status')
        self._state = status
        return status
