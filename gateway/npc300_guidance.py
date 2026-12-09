"""Pure NPC300 choices 2/32 receipts from T817's original quest54.

The host owns the real 1->2->12->32 menu chain, current NPC/resource/map,
session generations, complete 43/gold/inventory baselines, exclusive lock,
request deduplication and actual write gate. Before EVERY observation it must
check complete applied assets and quests: only the exact expected 42 may
change a target row. This module neither reads nor projects world state.

Call mark_write_started synchronously after those guards, immediately before
the sole send. Only True grants a write reservation; it means MAY have sent.
Malformed fresh related packets raise atomically: seal unconfirmed and recover.
Every accepted fresh packet advances the RX floor; old packets never count.
Terminal receipts are stable, NOT permission to stop monitoring: the host
must retain the protected table, detect late contradictions (including after
no_pass/already_active), and recover without resending or compensation.

An exact A7 only proves the original reply. Required absolute 42 updates plus
that A7 prove visible quest results, never hidden times/counts or persistence.
Full 43 recovery cannot repair old receipts. Choice22 is never encoded here.
"""
from copy import deepcopy
import re
import struct

from npc import npc_dialog, npc_request
from pet_revive_scroll import _inventory
from quest_state import MAX_QUEST_BODY, parse_quest_snapshot, parse_quest_update


NPC_RESOURCE = 300
SOURCE_SHA256 = '7fed2cb0489a892a40750abb753dbc08caec9cab853f7c8520cb470b70bb5da7'
_CHOICES = {'check_passage': 2, 'ask_guidance': 32}
_SEQUENCE_CAP = 2 ** 53 - 1
# Original NPC300 PC43..55 and PC83..86: ordered IDs and exact GB18030 bytes.
_REPLIES = {
    'no_pass': ((0, '你没有废墟通行证或者友谊的信物'), (12, '友谊的信物？')),
    'pass': ((0, '这个地方是很危险的，要小心。'), (22, '立即出发')),
    'guidance': ((0, '你可以问沃普，他会告诉你的'),),
}


def _integer(value, maximum, name):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'Invalid NPC300 guidance {name}')


def _action(value):
    if type(value) is not str or value not in _CHOICES:
        raise ValueError('Invalid NPC300 guidance action')


def _expected(value):
    # Same complete baseline semantics as quest_action, without its private API.
    if type(value) is not dict or set(value) != {'quests', 'gold', 'inventory'}:
        raise ValueError('Invalid NPC300 guidance expected fields')
    _integer(value['gold'], 0xffffffff, 'gold')
    _inventory(value['inventory'])
    quests = value['quests']
    if type(quests) is not dict or len(quests) > (MAX_QUEST_BODY - 3) // 3:
        raise ValueError('Invalid NPC300 guidance complete quests')
    for key, state in quests.items():
        if (type(key) is not str or re.fullmatch(r'0|[1-9][0-9]{0,4}', key) is None
                or int(key) > 65535):
            raise ValueError('Invalid NPC300 guidance quest key')
        _integer(state, 255, 'quest state')


def request(npc, action):
    """Encode only choice2/32; a payload never authorizes sending or selection."""
    _action(action)
    return npc_request(npc, _CHOICES[action])


def expected_quests(action, expected, branch):
    """Return a detached legal final table, not evidence or world projection.

    None means the unchanged baseline, useful before any candidate 42. A pass
    table is a possible outcome only; local inventory never selects a branch.
    The host must still correlate EVERY changed row with its own fresh 42.
    """
    _action(action)
    _expected(expected)
    allowed = ('no_pass', 'pass') if action == 'check_passage' else ('guidance',)
    if branch is not None and (type(branch) is not str or branch not in allowed):
        raise ValueError('Invalid NPC300 guidance branch')
    quests = deepcopy(expected['quests'])
    if branch == 'pass':
        for key in ('165', '167'):
            if quests.get(key) == 1:
                quests[key] = 2
    elif branch == 'guidance':
        if len(quests) >= 200:
            raise ValueError('NPC300 guidance web limit: complete quest log must be below 200')
        quests['165'] = 1
    return quests


def _reply_bytes(npc, branch):
    items = _REPLIES[branch]
    return struct.pack('<BHB', 0xa7, npc, len(items)) + b''.join(
        struct.pack('<H', key) + text.encode('gb18030') + b'\0'
        for key, text in items)


class GuidanceIntent:
    """One frozen choice2/32 with exact original branch and quest evidence.

    Matching repeated 42 updates are idempotent, as in QuestActionIntent;
    they cannot supply another quest, dialog, or hidden completion count.
    A repeated identical pending A7 is likewise harmless. Any other fresh
    quest update conflicts, including an unnecessary 42 for active guidance.
    """

    def __init__(self, request_id, action, expected, *, npc, sequence):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid NPC300 guidance request ID')
        request(npc, action)
        _integer(sequence, _SEQUENCE_CAP, 'receive floor')
        _expected(expected)
        if action == 'ask_guidance' and len(expected['quests']) >= 200:
            # Native checks ==200 BEFORE existing rows; >= is our web limit.
            raise ValueError('NPC300 guidance web limit: complete quest log must be below 200')
        self._public = dict(kind='npc300_guidance', request_id=request_id,
                            action=action, npc=npc, resource=NPC_RESOURCE,
                            choice=_CHOICES[action], expected=deepcopy(expected))
        quests = expected['quests']
        self._targets = ({key: 2 for key in ('165', '167') if quests.get(key) == 1}
                         if action == 'check_passage' else
                         ({} if quests.get('165') == 1 else {'165': 1}))
        self._initial_sequence = self._sequence = sequence
        self._write_sequence = None
        self._may_have_sent = False
        self._status = 'pending'
        self._observed = self._branch = self._result = None

    def public(self):
        return deepcopy(dict(self._public, status=self._status,
                             may_have_sent=self._may_have_sent,
                             initial_sequence=self._initial_sequence,
                             write_sequence=self._write_sequence,
                             observed=self._observed, branch=self._branch,
                             result=self._result, persistence_verified=False))

    def mark_write_started(self, *, sequence):
        """Reserve the one actual write; never reuse it after send ambiguity."""
        _integer(sequence, _SEQUENCE_CAP, 'write receive floor')
        if self._status != 'pending' or self._may_have_sent:
            return False
        if sequence < self._sequence:
            raise ValueError('NPC300 guidance write receive floor moved backwards')
        self._sequence = self._write_sequence = sequence
        self._may_have_sent = True
        return True

    def observe(self, body, *, sequence):
        if self._status != 'pending':
            return self._status
        _integer(sequence, _SEQUENCE_CAP, 'receive sequence')
        if sequence <= self._sequence:
            return None
        if not self._may_have_sent:
            self._sequence = sequence
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid NPC300 guidance observation packet')
        opcode = body[0]
        if opcode not in (0x42, 0x43, 0xa7):
            self._sequence = sequence
            return None
        if opcode == 0x43:
            parse_quest_snapshot(body)  # Validate atomically, never harvest ACKs.
            self._sequence = sequence
            return self.finish()
        observed = deepcopy(self._observed) or dict(quests={}, dialog=None)
        branch, outcome, result = self._branch, None, None
        if opcode == 0x42:
            row = parse_quest_update(body)
            key = str(row['quest'])
            observed['quests'][key] = row['state']
            if self._targets.get(key) != row['state']:
                outcome = 'conflict'
        else:
            dialog = npc_dialog(body)
            if any(not item['text_encoding_valid'] for item in dialog['items']):
                raise ValueError('Invalid NPC300 guidance dialog encoding')
            if dialog['npc'] != self._public['npc']:
                self._sequence = sequence
                return None
            candidates = (('no_pass', 'pass') if self._public['action'] == 'check_passage'
                          else ('guidance',))
            matched = next((name for name in candidates
                            if bytes(body) == _reply_bytes(self._public['npc'], name)), None)
            observed['dialog'] = dialog
            if matched is None or (branch is not None and branch != matched):
                outcome = 'conflict'
            else:
                branch = matched
        if outcome is None and branch is not None:
            if branch == 'no_pass':
                outcome = 'conflict' if observed['quests'] else 'reply_observed'
                result = None if outcome == 'conflict' else 'no_pass'
            elif observed['quests'] == self._targets:
                outcome = 'confirmed' if self._targets else 'reply_observed'
                if branch == 'pass':
                    result = 'quests_completed' if self._targets else 'passage_approved'
                else:
                    result = ('already_active' if not self._targets else
                              'restarted' if '165' in self._public['expected']['quests']
                              else 'started')
        # No state or watermark changes until every relevant parse succeeds.
        self._observed, self._branch, self._sequence = observed, branch, sequence
        if outcome is not None:
            self._status, self._result = outcome, result
        return outcome

    def finish(self, status='unconfirmed'):
        """Seal uncertainty/drift; terminal evidence never repairs itself."""
        if self._status != 'pending':
            return self._status
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid NPC300 guidance finish status')
        self._status = status
        return status
