"""Bounded 1707 directed whisper codec and session-local message journal.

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
        raise ValueError('Invalid whisper text')
    try:
        wire = value.encode('gb18030', errors='strict')
        valid = len(wire) <= TEXT_BYTES and wire.decode('gb18030', errors='strict') == value
    except UnicodeError:
        valid = False
    if not valid:
        raise ValueError('Invalid whisper text encoding or byte length')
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


def _parse(body, opcode, limits):
    if type(body) is not bytes or not body or body[0] != opcode:
        raise ValueError('Invalid whisper opcode/type')
    pos, fields = 1, []
    for limit in limits:
        end = body.find(b'\0', pos, pos + limit + 1)
        if end < 0:
            raise ValueError('Unterminated or oversized whisper field')
        # Incoming native strings may be empty. No lossy replacement, markup
        # interpretation, or local filtering; callers render textContent.
        fields.append(body[pos:end].decode('gb18030', errors='strict'))
        pos = end + 1
    if pos != len(body):
        raise ValueError('Unexpected whisper tail')
    return fields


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
        self._current(epoch)
        if (type(request_id) is not str or not 1 <= len(request_id) <= 128
                or any(not 0x21 <= ord(c) <= 0x7e for c in request_id)):
            raise ValueError('Invalid chat request ID')
        body = whisper_request(recipient, text)
        old = self._requests.get(request_id)
        if old is not None:
            if (old['recipient'], old['text']) != (recipient, text):
                raise ValueError('Chat request ID reused with different content')
            return None
        if len(self._requests) >= MAX_REQUESTS:
            raise ValueError('Chat request limit reached; start a new session')
        row = self._append(channel='whisper', direction='outgoing',
                           request_id=request_id, recipient=recipient, text=text,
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

    def receive(self, epoch, body):
        self._current(epoch)
        if type(body) is not bytes or not body:
            raise ValueError('Invalid chat packet')
        if body[0] == 0x7e:
            parsed = parse_whisper(body)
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
