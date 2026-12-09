"""Pure single-pet revive codecs; see T219 and T206.

No transport, quote, service policy, state mutation or result confirmation.
9B/9C are shared with ordinary shops: callers must route by the current
pending service and validate the NPC's type4 identity, not just its index.
"""


def _integer(value: int, maximum: int, field: str) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'Invalid pet revive {field}')
    return value


def revive_open_request(npc: int) -> bytes:
    """Encode 9B npc:u8 00; npc is a current map index, not a resource ID."""
    return bytes((0x9b, _integer(npc, 63, 'NPC index'), 0))


def parse_revive_service(payload: bytes) -> dict:
    """Parse exactly 9C npc:u8 00 tax_ratio_raw:u8 into a fresh dict.

    Accept bytes/bytearray without retaining the caller's buffer. The tax
    byte is a percentage multiplier (100 means 1.0) and the server compares
    this same byte on single 9F submission, but not on C7; it is not an
    independent version counter.
    This reply contains no type4 proof, pet list, quote or success result.
    Ordinary shop catalogs, including empty ones, have a different length.
    """
    if not isinstance(payload, (bytes, bytearray)) or len(payload) != 4:
        raise ValueError('Invalid pet revive service type or length')
    payload = bytes(payload)
    if payload[0] != 0x9c:
        raise ValueError('Invalid pet revive service opcode')
    npc, mode, tax_ratio_raw = payload[1:]
    _integer(npc, 63, 'NPC index')
    if mode != 0:
        raise ValueError('Invalid pet revive service mode')
    return {'npc': npc, 'mode': mode, 'tax_ratio_raw': tax_ratio_raw}


def revive_one_request(npc: int, tax_ratio_raw: int, pocket_slot: int) -> bytes:
    """Encode 9F npc:u8 tax_ratio_raw:u8 pocket:u8 for one pocket pet.

    The caller must bind the NPC and raw tax to a fresh service reply and
    validate the source, exact fee, balance, context and operation policy.
    Encoding proves neither affordability nor revival; BE/A4 attribution,
    synchronization after uncertainty and preventing retries belong to the
    caller. This codec neither sends nor retries the request.
    """
    npc = _integer(npc, 63, 'NPC index')
    tax_ratio_raw = _integer(tax_ratio_raw, 255, 'tax ratio raw')
    pocket_slot = _integer(pocket_slot, 19, 'pocket slot')
    return bytes((0x9f, npc, tax_ratio_raw, pocket_slot))


def revive_all_request(npc: int, tax_ratio_raw: int) -> bytes:
    """Encode original C7 npc:u8 tax:u8, with no slots or budget field.

    Unlike 9F, the original C7 handler does not validate the trailing tax byte.
    The caller owns the complete candidate set, bounded budget and each BE/A4
    result. Encoding neither guarantees the current quote nor atomic success.
    """
    return bytes((0xc7, _integer(npc, 63, 'NPC index'),
                  _integer(tax_ratio_raw, 255, 'tax ratio raw')))
