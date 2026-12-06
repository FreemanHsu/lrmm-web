"""One creation intention with the original 27-byte body and latched result.

No transport or asset preflight. The owner binds this to a current authenticated
Manager, serializes requests and never resends an ambiguous result. A 05 result
of zero remains created_unverified until separately checked for persistence.
"""
import copy
import re
import struct

from character_creation import parse_creation_result
from character_creation_draft import CharacterCreationDraft, STATS
from character_name_policy import validate_creation_name


class CharacterCreationIntent:
    def __init__(self, request_id, draft, name, policy):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('无效角色创建请求身份')
        if type(draft) is not CharacterCreationDraft:
            raise ValueError('角色创建需要已验证草稿')
        data = draft.public()
        draft.assert_context(data['epoch'], data['selection_id'])
        if data['remaining'] != 0:
            raise ValueError('请分配全部初始属性点')
        encoded = validate_creation_name(name, policy)
        # T143/T164: 13-byte record ends in head, remaining points are zero.
        # Names use exactly12 bytes (short-name trailing fill is deterministic).
        record = struct.pack('<B6H', data['type'],
                             *(data['allocated'][stat] for stat in STATS),
                             0, data['head'])
        self._payload = b'\x05' + record + bytes([data['slot']]) + encoded.ljust(12, b'\0')
        assert len(self._payload) == 27
        self._state = dict(epoch=data['epoch'], selection_id=data['selection_id'],
                           request_id=request_id, slot=data['slot'], type=data['type'],
                           head=data['head'], name=name, status='prepared', listed=False)

    @property
    def payload(self):
        return self._payload

    def public(self):
        return copy.deepcopy(self._state)

    def begin(self, epoch, selection_id):
        if (type(epoch) is not int or type(selection_id) is not int
                or epoch != self._state['epoch'] or selection_id != self._state['selection_id']
                or self._state['status'] != 'prepared'):
            raise ValueError('创建意图已提交或会话已变化')
        self._state['status'] = 'pending'

    def observe(self, body, epoch, selection_id):
        # Late/duplicate results cannot undo a terminal or ambiguous outcome.
        if self._state['status'] != 'pending':
            return self._state['status']
        if (type(epoch) is not int or type(selection_id) is not int
                or epoch != self._state['epoch'] or selection_id != self._state['selection_id']):
            return None
        result = parse_creation_result(body)
        self._state['status'] = result['outcome']
        return self._state['status']

    def finish_unconfirmed(self):
        if self._state['status'] == 'pending':
            self._state['status'] = 'unconfirmed'
        return self._state['status']

    def observe_list(self, rows, epoch, selection_id):
        """Matching02 corroborates Manager memory only, never durable success."""
        if self._state['status'] != 'created_unverified':
            return False
        if (type(epoch) is not int or type(selection_id) is not int
                or epoch != self._state['epoch'] or selection_id != self._state['selection_id']):
            return False
        from character_selection_session import _characters
        characters = _characters(rows)
        present = any(row['slot'] == self._state['slot'] and row['name'] == self._state['name']
                      and row['type'] == self._state['type'] for row in characters)
        self._state['listed'] = present
        return present
