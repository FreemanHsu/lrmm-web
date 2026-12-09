"""Bounded authoritative quest/title packets; no transport or game actions.

Duplicate snapshot IDs are rejected to avoid ambiguity in the web mapping.
This is a web validation policy, not a claim about the original client.
"""

MAX_QUEST_BODY = 5598


def _body(body, opcode, length=None):
    if not isinstance(body, (bytes, bytearray)):
        raise ValueError('Invalid quest/title packet type')
    body = bytes(body)
    if not body or body[0] != opcode or (length is not None and len(body) != length):
        raise ValueError('Invalid quest/title packet opcode or length')
    return body


def parse_quest_snapshot(body):
    """Decode strict 43 count:u16 (quest:u16 state:u8)*count to JSON keys."""
    body = _body(body, 0x43)
    if not 3 <= len(body) <= MAX_QUEST_BODY:
        raise ValueError('Invalid quest snapshot length')
    count = int.from_bytes(body[1:3], 'little')
    if len(body) != 3 + 3 * count:
        raise ValueError('Invalid quest snapshot count')
    quests = {}
    for offset in range(3, len(body), 3):
        key = str(int.from_bytes(body[offset:offset + 2], 'little'))
        if key in quests:
            raise ValueError('Duplicate quest snapshot ID')
        quests[key] = body[offset + 2]
    return quests


def parse_quest_update(body):
    """Decode an absolute 42 update, preserving the full u16/u8 domains."""
    body = _body(body, 0x42, 4)
    return {'quest': int.from_bytes(body[1:3], 'little'), 'state': body[3]}


def parse_nickname_update(body):
    """Decode the owner's current u16 title ID, not an ownership list."""
    body = _body(body, 0x57, 3)
    return int.from_bytes(body[1:3], 'little')
