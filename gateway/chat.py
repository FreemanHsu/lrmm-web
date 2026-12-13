"""Bounded 1707 local, directed and party chat with a session-local journal.

No transport or delivery ACK exists here. T682 established byte limits and
forwarding, not the original Windows ACP. Outgoing Chinese text uses only a
round-tripping one/two-byte GB18030 subset shared with GBK.
"""
from collections import deque
from copy import deepcopy
import re

NAME_BYTES = 12
TEXT_BYTES = 127
MAX_MESSAGES = 128
MAX_REQUESTS = 256


# Keep this repertoire in sync with web/chat-ui.js. Explicitly exclude
# controls, replacement characters, surrogates and four-byte extensions.
_TEXT = re.compile(r'[\x20-\x7e\u4e00-\u9fa5\uff01-\uff5e\u3000〇、。…—·“”‘’《》〈〉「」『』【】￥]+')


def _outgoing_text(value):
    if (type(value) is not str or len(value) > TEXT_BYTES
            or not _TEXT.fullmatch(value) or not value.strip()):
        raise ValueError('Invalid chat text')
    try:
        wire = value.encode('gb18030', errors='strict')
        valid = len(wire) <= TEXT_BYTES and wire.decode('gb18030', errors='strict') == value
    except UnicodeError:
        valid = False
    if not valid:
        raise ValueError('Invalid chat text encoding or byte length')
    return wire


def whisper_request(recipient, text):
    """7E, recipient NUL, text NUL; no command/broadcast interpretation."""
    if (type(recipient) is not str or not 1 <= len(recipient) <= NAME_BYTES
            or any(not 0x21 <= ord(c) <= 0x7e for c in recipient)):
        raise ValueError('Invalid whisper recipient')
    return whisper_request_bytes(recipient.encode('ascii'), _outgoing_text(text))


def whisper_request_bytes(recipient, text):
    """Native byte layout for offline evidence; not an unrestricted API policy.

    The native server checks upper byte lengths only. Encoding, nonempty text
    and recipient authorization belong to the public request policy above and
    the root's session adapter, never to this evidence helper.
    """
    for value, limit in ((recipient, NAME_BYTES), (text, TEXT_BYTES)):
        if type(value) is not bytes or len(value) > limit or b'\0' in value:
            raise ValueError('Invalid native whisper bytes')
    return b'\x7e' + recipient + b'\0' + text + b'\0'


def channel_request(channel, text, *, envelope=None, party_id=None):
    """The selected channel is final. Never interpret commands or reroute."""
    wire = _outgoing_text(text)
    # C 48fcd2 and 46b510 only select and match emoticon.sct rows 1..15.
    # No command prefixes, whitespace, suffixes or channel redirection.
    if not text.lstrip()[0].isalnum() and not (channel == 'local' and re.fullmatch(r'@[a-o]', text)):
        raise ValueError('Channel chat must start with a letter or digit')
    if channel == 'local' and envelope is None and party_id is None:
        return b'\x7d' + wire + b'\0'
    if (channel == 'party' and type(envelope) is bytes and len(envelope) == 5
            and any(envelope[:4]) and envelope[4] < 3
            and type(party_id) is int and 0 <= party_id < 1500):
        # The UID stays in the current connection. No caller-supplied UID,
        # roster slot or party ID is accepted by the HTTP adapter.
        return b'\xc9\x0a' + envelope[:4] + party_id.to_bytes(2, 'little') + wire + b'\0'
    raise ValueError('Invalid chat channel or identity')


def _parse(body, opcode, limits, pos=1):
    if type(body) is not bytes or not body or body[0] != opcode:
        raise ValueError('Invalid chat opcode/type')
    fields = []
    for limit in limits:
        end = body.find(b'\0', pos, pos + limit + 1)
        if end < 0:
            raise ValueError('Unterminated or oversized chat field')
        # Incoming native strings may be empty. No lossy replacement, markup
        # interpretation, or local filtering; callers render textContent.
        fields.append(body[pos:end].decode('gb18030', errors='strict'))
        pos = end + 1
    if pos != len(body):
        raise ValueError('Unexpected chat tail')
    return fields


def parse_channel(body):
    if type(body) is bytes and body[:1] == b'\x7d':
        sender, text = _parse(body, 0x7d, (NAME_BYTES, TEXT_BYTES), 3)
        return {'channel': 'local', 'sender': sender, 'text': text,
                'entity_id': int.from_bytes(body[1:3], 'little')}
    if type(body) is bytes and body[:2] == b'\xc9\x0a':
        sender, text = _parse(body, 0xc9, (NAME_BYTES, TEXT_BYTES), 2)
        return {'channel': 'party', 'sender': sender, 'text': text}
    raise ValueError('Invalid channel chat packet')


def parse_whisper(body):
    sender, text = _parse(body, 0x7e, (NAME_BYTES, TEXT_BYTES))
    return {'channel': 'whisper', 'sender': sender, 'text': text}


def parse_whisper_failure(body):
    recipient, = _parse(body, 0x7f, (NAME_BYTES,))
    return {'channel': 'whisper', 'recipient': recipient,
            'reason': 'server_whisper_failed'}


class ChatState:
    """One epoch; root replaces this object on fresh world/connection.

    prepare() reserves a request before I/O and returns bytes once, None for an
    identical duplicate. Every request ID remains reserved until reset, even
    after old visible messages fall out of the ring. 7F has no request ID/text:
    record its target-level failure independently, never infer which send failed.
    """
    def __init__(self, epoch):
        if type(epoch) is not int or epoch < 0:
            raise ValueError('Invalid chat epoch')
        self.epoch = epoch
        self.active = True
        self._sequence = 0
        self._messages = deque(maxlen=MAX_MESSAGES)
        self._requests = {}

    def _current(self, epoch):
        if type(epoch) is not int or epoch != self.epoch or not self.active:
            raise ValueError('Stale or closed chat session')

    def _append(self, **row):
        self._sequence += 1
        row.update(id=self._sequence, epoch=self.epoch)
        self._messages.append(row)
        return row

    def prepare(self, epoch, request_id, recipient, text):
        return self._reserve(epoch, request_id, whisper_request(recipient, text),
                             channel='whisper', recipient=recipient, text=text)

    def prepare_channel(self, epoch, request_id, channel, text, party=None, envelope=None):
        body = channel_request(channel, text, envelope=envelope,
                               party_id=party[0] if party else None)
        extra = {'party_revision': party[1]} if party else {}
        return self._reserve(epoch, request_id, body, channel=channel, text=text, **extra)

    def _reserve(self, epoch, request_id, body, **fields):
        self._current(epoch)
        if (type(request_id) is not str or not 1 <= len(request_id) <= 128
                or any(not 0x21 <= ord(c) <= 0x7e for c in request_id)):
            raise ValueError('Invalid chat request ID')
        old = self._requests.get(request_id)
        if old is not None:
            if any(old.get(key) != value for key, value in fields.items()):
                raise ValueError('Chat request ID reused with different content')
            return None
        if len(self._requests) >= MAX_REQUESTS:
            raise ValueError('Chat request limit reached; start a new session')
        row = self._append(**fields, direction='outgoing', request_id=request_id,
                           status='sending')
        self._requests[request_id] = row
        return body

    def sent(self, epoch, request_id):
        self._current(epoch)
        row = self._request(request_id)
        if row['status'] == 'sending':
            row['status'] = 'sent_unconfirmed'
        return deepcopy(row)

    def uncertain(self, epoch, request_id):
        self._current(epoch)
        row = self._request(request_id)
        row['status'] = 'unconfirmed'
        return deepcopy(row)

    def _request(self, request_id):
        if type(request_id) is not str or request_id not in self._requests:
            raise ValueError('Unknown chat request')
        return self._requests[request_id]

    def request(self, request_id):
        """Detached replay response even if the message ring evicted the row."""
        return deepcopy(self._request(request_id))

    def receive(self, epoch, body, *, party_member=None, blocked=()):
        self._current(epoch)
        if type(body) is not bytes or not body:
            raise ValueError('Invalid chat packet')
        if body[0] != 0x7f:
            parsed = parse_whisper(body) if body[0] == 0x7e else parse_channel(body)
            if parsed['channel'] == 'whisper' and parsed['sender'] in blocked:
                return None
            if parsed['channel'] == 'party' and (
                    party_member is None or party_member(parsed['sender']) is not True):
                return None
            row = self._append(**parsed, direction='incoming', status='received')
        else:
            parsed = parse_whisper_failure(body)
            row = self._append(**parsed, direction='notice', status='rejected',
                               request_id=None)
        return deepcopy(row)

    def close(self):
        self.active = False
        for row in self._requests.values():
            row['status'] = 'unconfirmed'
            row['prior_session'] = True

    def snapshot(self):
        return {'epoch': self.epoch, 'active': self.active,
                'messages': deepcopy(list(self._messages)),
                'request_count': len(self._requests),
                'request_limit': MAX_REQUESTS, 'message_limit': MAX_MESSAGES}
