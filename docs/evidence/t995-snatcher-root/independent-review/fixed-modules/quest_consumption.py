"""Finite NPC251 quest-2 consumption receipts; no sending or world mutation.

The adapter owns menu/choice attribution, NPC251/map017, epoch/owner/entry,
exclusive lock, write RX floor, complete 43/68 baselines, gold and all other
asset continuity. It MUST check those before every call, including confirmation.
Feed every current packet after projection, with its complete applied inventory.
This model replays 85 against its last verified inventory before accumulating
proof. Snapshot recovery cannot supply a missing operation receipt. Terminal
receipts latch; the adapter must still project late packets and recover on a
contradiction, never resend/compensate or auto-open NPC251 after completion.

Source: T600 pinned Lua251 and T201 Q_AddPocketItem negative path. Each -1
consumes from the first occupied matching slot, ignoring option/synergy. A
remaining stack preserves every field except count; changed duration is not
silently normalized. There is no money reward (Lua AddMoney is commented),
transaction/hidden-switch proof, or persistence guarantee in these messages.
"""
import copy
import re

from gameplay import inventory_delta, inventory_entry
from npc import npc_dialog
from pet_revive_scroll import _inventory, _put
from quest_action import _expected, _integer, _SEQUENCE_CAP
from quest_state import parse_quest_snapshot, parse_quest_update

SOURCE_SHA256 = '7c7cd1dd6f89771a38ee334d6cd355dc7cbfff7ecf9d277f1e5e2ced5dcdbffc'
_ACCEPT_TEXT = '恢复之叶产于米格瑞塔南部草原，只有打败了大头鹰才能得到，你找到了就回来找我，那个有助于我恢复体力'
_SUBMIT_TEXT = '非常感谢，给你一定的GP作为奖励。但是我还没有能完全恢复，到马吉利塔 (X:100,Y:100)找占卜师阿娜斯吧，她能帮助我'
_REFUSAL_TEXT = '我需要恢复之叶，在大头鹰那里可以得到'


def _complete_inventory(value):
    _inventory(value)
    for rows in value.values():
        if any(row['item'] == 0 or row['count'] == 0 for row in rows.values()):
            raise ValueError('Quest consumption requires occupied inventory records')


class ConsumptionQuestIntent:
    """Exact 42 + original A7 + each exact 85, in any arrival order.

    Accept requires all three beads in the full preimage. This is a bounded
    client gate: original selector101 does NOT reject missing beads. Submit
    permits absent357 to observe the original explicit refusal. Multiple stacks
    are supported, always using the lowest numeric slot for each target item.
    Malformed packets/projections raise atomically; callers seal and recover.
    Fresh exact duplicate receipts do not add proof; old sequences are ignored.
    """

    def __init__(self, request_id, action, expected, *, npc, sequence):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid quest consumption request ID')
        if type(action) is not str or action not in ('accept', 'submit'):
            raise ValueError('Invalid quest consumption action')
        _integer(npc, 63, 'NPC index')
        _integer(sequence, _SEQUENCE_CAP, 'receive floor')
        _expected(expected)
        _complete_inventory(expected['inventory'])
        if ((action == 'accept' and '2' in expected['quests'])
                or (action == 'submit' and expected['quests'].get('2') != 1)):
            raise ValueError('Invalid quest consumption precondition')
        self._public = dict(kind='quest_action', request_id=request_id, action=action,
                            quest=2, npc=npc, expected=copy.deepcopy(expected))
        self._target = dict(quest=2, state=1 if action == 'accept' else 2)
        self._success_text = _ACCEPT_TEXT if action == 'accept' else _SUBMIT_TEXT
        self._required = (354, 355, 356) if action == 'accept' else (357,)
        self._planned = {}
        pocket = expected['inventory']['pocket']
        for resource in self._required:
            candidates = [row for row in pocket.values() if row['item'] == resource]
            if not candidates:
                if action == 'accept':
                    raise ValueError('Quest acceptance requires all three beads')
                continue
            before = min(candidates, key=lambda row: row['slot'])
            after = dict(before, count=before['count'] - 1) if before['count'] > 1 else None
            self._planned[before['slot']] = dict(item=resource, quantity=1,
                slot=before['slot'], before=copy.deepcopy(before), after=after)
        self._inventory = copy.deepcopy(expected['inventory'])
        self._sequence = sequence
        self._state = 'pending'
        self._observed = None

    def public(self):
        return copy.deepcopy(dict(self._public, status=self._state, observed=self._observed))

    def inventory(self):
        """Complete last verified inventory, isolated from caller mutation."""
        return copy.deepcopy(self._inventory)

    def observe(self, body, *, sequence, inventory):
        if self._state != 'pending':
            return self._state
        _integer(sequence, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid quest consumption packet')
        _complete_inventory(inventory)
        opcode = body[0]
        replay = copy.deepcopy(self._inventory)
        row = dialog = slot = item = None
        if opcode == 0x85:
            slot, item = inventory_delta(body)
            _put(replay, 'pocket', slot, item)
        elif opcode == 0x68:
            replay = inventory_entry(body)
        elif opcode == 0x42:
            row = parse_quest_update(body)
        elif opcode == 0x43:
            parse_quest_snapshot(body)
        elif opcode == 0xa7:
            dialog = npc_dialog(body)
        # Parsing and exact 85 replay precede any state/sequence/proof mutation.
        if opcode in (0x85, 0x68) and replay != inventory:
            raise ValueError('Quest consumption packet/projection mismatch')
        observed = copy.deepcopy(self._observed)
        outcome = None
        if opcode != 0x68 and replay != inventory:
            outcome = 'conflict'
        elif opcode in (0x43, 0x68):
            outcome = 'unconfirmed'
        elif opcode in (0x42, 0xa7, 0x85):
            if observed is None:
                observed = dict(quest=None, dialog=None, consumed=[])
            if opcode == 0x42:
                observed['quest'] = row
                if row != self._target:
                    outcome = 'conflict'
            elif opcode == 0xa7:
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
                elif self._public['action'] == 'submit' and dialog['text'] == _REFUSAL_TEXT:
                    outcome = 'rejected' if self._observed is None else 'conflict'
                else:
                    outcome = 'conflict'
            else:
                plan = self._planned.get(slot)
                if (plan is None or item != plan['after']
                        or body[2] != (0 if plan['after'] is None else 1)):
                    outcome = 'conflict'
                elif plan not in observed['consumed']:
                    if self._inventory['pocket'].get(str(slot)) != plan['before']:
                        outcome = 'conflict'
                    else:
                        observed['consumed'].append(copy.deepcopy(plan))
            if (outcome is None and observed['quest'] == self._target
                    and observed['dialog'] is not None
                    and len(observed['consumed']) == len(self._required)):
                outcome = 'confirmed'
        self._sequence = sequence
        self._observed = observed
        if outcome not in ('conflict', 'unconfirmed'):
            self._inventory = copy.deepcopy(inventory)
        if outcome is not None:
            self._state = outcome
        return outcome

    def finish(self, status='unconfirmed'):
        if self._state != 'pending':
            return self._state
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid quest consumption finish status')
        self._state = status
        return status
