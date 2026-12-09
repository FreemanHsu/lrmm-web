"""Pure read-only 1707 character skill codecs; no transport or game state.

T045 evidence: MakeAllSkillInfoPacket@0809ca60 / client 004027e0 for 4A,
SendSkillPoint@0809c3f0 / client 004029a0 for 46. Each 4A record has four
defined bytes followed by four bytes without an initialization guarantee.
Those trailing bytes are neither interpreted nor exposed.
"""
import struct


def skill_list(packet: bytes) -> list[dict[str, int]]:
    """Parse a complete 4A snapshot, preserving wire order and allocated SP.

    A valid ID/level is a structural fact, not proof that a skill is usable.
    In particular, level zero and IDs absent from a verified skill directory
    remain raw records. No partial list escapes when any record is invalid.
    """
    if not isinstance(packet, (bytes, bytearray)) or len(packet) < 2:
        raise ValueError('Invalid skill list type or length')
    packet = bytes(packet)
    if packet[0] != 0x4a:
        raise ValueError('Invalid skill list opcode')
    count = packet[1]
    if count > 32 or len(packet) != 2 + 8 * count:
        raise ValueError('Invalid skill list count or length')
    records = []
    seen = set()
    for offset in range(2, len(packet), 8):
        skill, level, allocated_sp = struct.unpack_from('<BBH', packet, offset)
        if not 1 <= skill <= 31 or skill in seen:
            raise ValueError('Invalid or duplicate skill ID')
        if level > 9:
            raise ValueError('Invalid skill level')
        seen.add(skill)
        records.append((skill, level, allocated_sp))
    return [{'skill': skill, 'level': level, 'allocated_sp': allocated_sp}
            for skill, level, allocated_sp in records]


def skill_points(packet: bytes) -> int:
    """Parse 46's available skill points (u16LE), not attribute points."""
    if not isinstance(packet, (bytes, bytearray)) or len(packet) != 3:
        raise ValueError('Invalid skill points type or length')
    packet = bytes(packet)
    if packet[0] != 0x46:
        raise ValueError('Invalid skill points opcode')
    return struct.unpack_from('<H', packet, 1)[0]
