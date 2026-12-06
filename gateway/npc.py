"""Pure bounded A6/A7 and F3 codecs; no transport or session policy.

See docs/research/npc-dialog.md. IDs are script branches, not menu positions.
Closing a dialog is local: there is no close request and choice zero is invalid.
"""
import struct


def npc_request(npc: int, choice: int = 1) -> bytes:
    """Encode a current-map NPC index and an explicitly permitted branch ID."""
    if type(npc) is not int or not 0 <= npc <= 63:
        raise ValueError('Invalid NPC index')
    if type(choice) is not int or not 1 <= choice <= 65535:
        raise ValueError('Invalid NPC choice')
    return struct.pack('<BHH', 0xa6, npc, choice)


def npc_dialog(body: bytes) -> dict:
    """Parse all A7 items without granting success or permission to select.

    Empty menus, zero IDs and duplicate IDs are preserved for caller policy.
    The first item supplies text; only subsequent items are options.
    Encoding validity is a strict per-item byte check, not a scan for U+FFFD.
    Text remains unformatted, including when replacement decoding is needed.
    """
    if not isinstance(body, (bytes, bytearray)) or not 4 <= len(body) <= 1000:
        raise ValueError('Invalid NPC dialog length or type')
    if body[0] != 0xa7:
        raise ValueError('Invalid NPC dialog opcode')
    npc = int.from_bytes(body[1:3], 'little')
    if npc > 63:
        raise ValueError('Invalid NPC index')
    items = []
    pos = 4
    for _ in range(body[3]):
        if pos + 2 > len(body):
            raise ValueError('Truncated NPC item ID')
        item_id = int.from_bytes(body[pos:pos + 2], 'little')
        pos += 2
        end = body.find(b'\0', pos)
        if end < 0:
            raise ValueError('Unterminated NPC text')
        raw_text = body[pos:end]
        try:
            text = raw_text.decode('gb18030', errors='strict')
            text_encoding_valid = True
        except UnicodeDecodeError:
            text = raw_text.decode('gb18030', errors='replace')
            text_encoding_valid = False
        items.append({'id': item_id, 'text': text,
                      'text_encoding_valid': text_encoding_valid})
        pos = end + 1
    if pos != len(body):
        raise ValueError('Unexpected NPC dialog tail')
    return {'npc': npc, 'items': items,
            'text': items[0]['text'] if items else '',
            'text_encoding_valid': items[0]['text_encoding_valid'] if items else True,
            'options': items[1:]}


def system_message(body: bytes) -> dict:
    """Parse F3 numbers only; it has no NPC/request identity or implied outcome."""
    if not isinstance(body, (bytes, bytearray)) or not 4 <= len(body) <= 24:
        raise ValueError('Invalid system message length or type')
    if body[0] != 0xf3:
        raise ValueError('Invalid system message opcode')
    argc = body[3]
    if argc > 10 or len(body) != 4 + argc * 2:
        raise ValueError('Invalid system message argument count or length')
    return {'message_id': int.from_bytes(body[1:3], 'little'),
            'args': list(struct.unpack_from(f'<{argc}H', body, 4))}
