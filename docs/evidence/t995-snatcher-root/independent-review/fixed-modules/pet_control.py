"""Pure, bounded 1707 owner pet-control codecs; see T103/T107.

No transport, state movement, operation confirmation or permission checks.
8F carries 0..3 equipment durations; 8E always carries three (T273/T275).
The lifecycle must match the 8F count to its attributed source record.
"""
from entry import Reader


def _pocket_slot(value: int) -> None:
    if type(value) is not int or not 0 <= value < 20:
        raise ValueError('Invalid pet pocket slot')


def _active_slot(value: int) -> None:
    if type(value) is not int or not 0 <= value < 3:
        raise ValueError('Invalid pet active slot')


def summon_request(pocket_slot: int, active_slot: int) -> bytes:
    """8D pocket:u8 active:u8; usable source/empty target are caller checks."""
    _pocket_slot(pocket_slot)
    _active_slot(active_slot)
    return bytes((0x8d, pocket_slot, active_slot))


def recall_request(active_slot: int) -> bytes:
    """8C active:u8; the server chooses the first empty pocket destination."""
    _active_slot(active_slot)
    return bytes((0x8c, active_slot))


def pocket_move_request(source_slot: int, target_slot: int) -> bytes:
    """83 01 source:u8 target:u8; whole pet movement/swap, with no count."""
    _pocket_slot(source_slot)
    _pocket_slot(target_slot)
    if source_slot == target_slot:
        raise ValueError('Pet pocket source and target must differ')
    return bytes((0x83, 1, source_slot, target_slot))


def parse_pet_control(body: bytes) -> dict:
    """Parse one exact owner event into a fresh dict with immutable values.

    Accept bytes/bytearray, as equipment_event does; retain no input buffer.
    Slot names describe their domains even where 8E/8F reverse wire order.
    Durations retain the actual little-endian u32 values in wire equipment order.
    BC exposes fourteen unnamed u16 stats and the full u8 synergy value.
    BD exposes one index 0..13 and absolute u16 value for active slots 0..2.
    Player BC03/BD03 and other actor layouts are outside this parser's scope.

    These events carry no request ID or serial. In particular, 53 alone
    does not confirm recall: a future lifecycle must preserve the source
    preimage across 53 -> 8E -> 67. No 67 record/hash is synthesized here.
    """
    if not isinstance(body, (bytes, bytearray)) or not body:
        raise ValueError('Invalid pet control event type or length')
    opcode = body[0]
    expected_lengths = {0x53: (2,), 0x8e: (15,), 0x8f: (3, 7, 11, 15),
                        0x90: (2,), 0x91: (2,), 0xa4: (2,),
                        0xbc: (31,), 0xbd: (5,)}.get(opcode, ())
    if len(body) not in expected_lengths:
        raise ValueError('Invalid pet control event opcode or length')
    r = Reader(body)
    r.u8()
    event = {'opcode': opcode}
    if opcode in (0x8e, 0x8f):
        first, second = r.u8(), r.u8()
        active, pocket = (first, second) if opcode == 0x8e else (second, first)
        _active_slot(active)
        _pocket_slot(pocket)
        event.update(kind='recall_conversion' if opcode == 0x8e else 'summon_conversion',
                     active_slot=active, pocket_slot=pocket,
                     equipment_durations=tuple(r.u32() for _ in range((len(body) - 3) // 4)))
    elif opcode in (0x53, 0xbc, 0xbd):
        active = r.u8()
        _active_slot(active)
        kinds = {0x53: 'active_removed', 0xbc: 'active_stats', 0xbd: 'active_stat_delta'}
        event.update(kind=kinds[opcode],
                     active_slot=active)
        if opcode == 0xbc:
            event.update(stats=tuple(r.u16() for _ in range(14)), synergy=r.u8())
        elif opcode == 0xbd:
            index, value = r.u8(), r.u16()
            if index >= 14:
                raise ValueError('Invalid pet stat index')
            event.update(index=index, value=value)
    else:
        pocket = r.u8()
        _pocket_slot(pocket)
        kinds = {0x90: 'summon_level_rejected', 0x91: 'pocket_removed',
                 0xa4: 'pocket_revived'}
        event.update(kind=kinds[opcode],
                     pocket_slot=pocket)
    r.finish()
    return event
