"""Pure NPC251 choice1 receipt, limited to T1035's reviewed tree handoff.

This request can increment hidden switch10 repeatedly. Public quest2 state2
is a host eligibility gate, not proof of the script's hidden preconditions.
The host owns current character/epoch/entry/NPC generation, complete assets,
distance, exclusive A7 attribution, durable request deduplication and the
actual write gate. It must seal uncertainty before passing any reply if those
guards fail. No transport, retry, world projection or persistence is here.

Even the exact original reply proves only that text was observed: Lua ignores
AddSwitchCount's return value and A7 carries no hidden count or save ACK.
"""
from copy import deepcopy
import re
import struct

from npc import npc_dialog, npc_request


NPC_RESOURCE = 251
CHOICE = 1
MAP = '017'
SOURCE_SHA256 = '7c7cd1dd6f89771a38ee334d6cd355dc7cbfff7ecf9d277f1e5e2ced5dcdbffc'
HANDOFF_TEXT = ('很遗憾，我没有能够完全恢复，到马吉利塔 (X:100,Y:100)'
                '找占卜师阿娜斯吧，她可以帮助我')
_REPLY_ITEMS = b'\x01\x00\x00' + HANDOFF_TEXT.encode('gb18030') + b'\x00'
_SEQUENCE_CAP = 2 ** 53 - 1


def _sequence(value):
    if type(value) is not int or not 0 <= value <= _SEQUENCE_CAP:
        raise ValueError('Invalid tree handoff receive sequence')


def handoff_request(npc):
    """Construct only A6 choice1; encoding is not permission to send it."""
    return npc_request(npc, CHOICE)


class TreeHandoffIntent:
    """One frozen request with a one-shot actual-write marker and stable receipt.

    Call mark_write_started synchronously at the real write gate, after all
    host checks and durable may-have-sent recording. Only True grants its
    first local write reservation. Calling it again never grants another.
    A marker means bytes MAY have been sent, even if send/drain later raises.

    Fresh malformed A7 or invalid GB18030 raises atomically; the host must
    finish unconfirmed and recover without retry. Other NPCs and non-A7
    packets carry no handoff evidence. Every accepted observation advances
    the local RX watermark (also before write), preventing replay at old
    sequence numbers. No packet after a terminal outcome can repair it.
    """

    def __init__(self, request_id, *, npc, sequence):
        if (type(request_id) is not str
                or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id) is None):
            raise ValueError('Invalid tree handoff request ID')
        handoff_request(npc)  # Reuse the existing strict 0..63 NPC codec gate.
        _sequence(sequence)
        self._request_id = request_id
        self._npc = npc
        self._initial_sequence = sequence
        self._sequence = sequence
        self._write_sequence = None
        self._may_have_sent = False
        self._status = 'pending'
        self._observed = None

    def public(self):
        return deepcopy(dict(
            kind='quest_handoff', request_id=self._request_id, quest=2,
            npc=self._npc, resource=NPC_RESOURCE, choice=CHOICE,
            status=self._status, may_have_sent=self._may_have_sent,
            initial_sequence=self._initial_sequence,
            write_sequence=self._write_sequence, observed=self._observed,
            hidden_count=None, hidden_write_verified=False,
            persistence_verified=False))

    def mark_write_started(self, *, sequence):
        """Reserve at most one write; never infer completion from this marker."""
        _sequence(sequence)
        if self._status != 'pending' or self._may_have_sent:
            return False
        if sequence < self._sequence:
            raise ValueError('Tree handoff write receive floor moved backwards')
        self._sequence = self._write_sequence = sequence
        self._may_have_sent = True
        return True

    def observe(self, body, *, sequence):
        if self._status != 'pending':
            return self._status
        _sequence(sequence)
        if sequence <= self._sequence:
            return None
        # Pre-write observations can only raise the RX floor, never evidence.
        if not self._may_have_sent:
            self._sequence = sequence
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid tree handoff observation packet')
        if body[0] != 0xa7:
            self._sequence = sequence
            return None
        dialog = npc_dialog(body)
        if any(not item['text_encoding_valid'] for item in dialog['items']):
            raise ValueError('Invalid tree handoff dialog encoding')
        if dialog['npc'] != self._npc:
            self._sequence = sequence
            return None
        exact = bytes(body) == struct.pack('<BH', 0xa7, self._npc) + _REPLY_ITEMS
        # Deliberately omit IDs/options: another branch grants no selection.
        self._observed = dict(sequence=sequence,
                              texts=[item['text'] for item in dialog['items']])
        self._sequence = sequence
        self._status = 'reply_observed' if exact else 'unexpected_reply'
        return self._status

    def finish(self, status='unconfirmed'):
        """Seal disconnect/send ambiguity; no success or rollback inference."""
        if self._status != 'pending':
            return self._status
        if type(status) is not str or status != 'unconfirmed':
            raise ValueError('Invalid tree handoff finish status')
        self._status = status
        return self._status

    def cancel(self):
        """Cancel only before write, locally; choice0 is never constructed."""
        if self._status != 'pending':
            return self._status
        if self._may_have_sent:
            raise ValueError('Cannot cancel tree handoff after write started')
        self._status = 'cancelled'
        return self._status
