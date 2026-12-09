"""Pure 1707 self-heal request and single-target skill reply codecs.

T045: client 0041cc33 / server 080dfefa establish 98; server 080ce400
and 080ce380 plus client 00404099 / 0040f4b9 establish 99 and 9A.
No transport, session state, cooldown, permissions or result classification.
"""
import struct


def self_heal_request(entity: int, identity: bytes) -> bytes:
    """Encode fixed caster 3 / skill 6 / target 3, using private identity.

    The caller must supply its own current entity and the same GameClient's
    private five-byte identity (uid4 + character slot1). Never source identity
    from HTTP input or log the returned request, which contains those bytes.
    Encoding does not establish that this skill may currently be used.
    """
    if type(entity) is not int or not 0 <= entity <= 1023:
        raise ValueError('Invalid self-heal entity')
    if type(identity) is not bytes or len(identity) != 5:
        raise ValueError('Invalid self-heal identity type or length')
    return struct.pack('<BBBBH', 0x98, 3, 6, 3, entity) + identity


def self_evasion_request(entity: int, identity: bytes) -> bytes:
    """Fixed skill1/self only, same privately owned five-byte session identity."""
    if type(entity) is not int or not 0 <= entity <= 1023:
        raise ValueError('Invalid self-evasion entity')
    if type(identity) is not bytes or len(identity) != 5:
        raise ValueError('Invalid self-evasion identity type or length')
    return struct.pack('<BBBBH', 0x98, 3, 1, 3, entity) + identity


def self_effect_request(entity: int, identity: bytes, skill: int) -> bytes:
    """Bounded family1/2/3/7/28/29, self only; encoding never grants permission."""
    if type(skill) is not int or skill not in (1, 2, 3, 7, 28, 29):
        raise ValueError('Invalid self-effect skill')
    if type(entity) is not int or not 0 <= entity <= 1023:
        raise ValueError('Invalid self-effect entity')
    if type(identity) is not bytes or len(identity) != 5:
        raise ValueError('Invalid self-effect identity type or length')
    return struct.pack('<BBBBH', 0x98, 3, skill, 3, entity) + identity


def fireball_request(monster_id: int) -> bytes:
    """Fixed character skill8 -> monster; kind4 ignores the five-byte tail.

    This zero tail is normalized encoding, not a claim about the original
    client's object bytes. No private character identity belongs here.
    """
    if type(monster_id) is not int or not 0 <= monster_id <= 1023:
        raise ValueError('Invalid fireball monster ID')
    return struct.pack('<BBBBH', 0x98, 3, 8, 4, monster_id) + b'\0' * 5


def monster_stun_request(monster_id: int) -> bytes:
    """Fixed character skill4 -> monster, with the normalized ignored tail.

    Encoding is not permission to cast; the host verifies the current learned level1..6,
    configuration, target generation and the shared skill lock separately.
    """
    if type(monster_id) is not int or not 0 <= monster_id <= 1023:
        raise ValueError('Invalid monster-stun monster ID')
    return struct.pack('<BBBBH', 0x98, 3, 4, 4, monster_id) + b'\0' * 5


def owner_weaken_request(monster_id: int) -> bytes:
    """Fixed character9 -> monster; permission remains a session decision."""
    if type(monster_id) is not int or not 0 <= monster_id <= 1023:
        raise ValueError('Invalid owner-weaken monster ID')
    return struct.pack('<BBBBH', 0x98, 3, 9, 4, monster_id) + bytes(5)


def owner_bind_request(monster_id: int) -> bytes:
    """Fixed character10 -> monster; current session grants permission."""
    if type(monster_id) is not int or not 0 <= monster_id <= 1023:
        raise ValueError('Invalid owner-bind monster ID')
    return struct.pack('<BBBBH', 0x98, 3, 10, 4, monster_id) + bytes(5)


def _packet(packet: bytes, opcode: int, length: int) -> bytes:
    if not isinstance(packet, (bytes, bytearray)) or len(packet) != length:
        raise ValueError('Invalid skill reply type or length')
    packet = bytes(packet)
    if packet[0] != opcode:
        raise ValueError('Invalid skill reply opcode')
    return packet


def _skill(skill: int) -> None:
    if not 1 <= skill <= 31:
        raise ValueError('Invalid skill reply skill ID')


def skill_alarm(packet: bytes) -> dict[str, int]:
    """Parse exactly 8B of 99; packed = caster3 | target-kind3 | id10.

    caster_kind 0..2 identifies an equipped pet slot; 3 is the character.
    There is no caster entity ID or request ID. raw_result is an untouched
    u8, including unknown codes; non-1 does not establish safe rejection.
    The final u16 is intentionally not read or exposed: rejection paths may
    leave it uninitialized, and it is neither proven healing nor remaining CD.
    """
    packet = _packet(packet, 0x99, 8)
    packed, raw_result, skill = struct.unpack_from('<HBH', packet, 1)
    caster_kind, target_kind = packed >> 13, (packed >> 10) & 7
    if caster_kind > 3 or target_kind > 4:
        raise ValueError('Invalid skill alarm kind')
    _skill(skill)
    return {'caster_kind': caster_kind, 'target_kind': target_kind,
            'target_id': packed & 1023, 'raw_result': raw_result, 'skill': skill}


def fireball_damage_alarm(packet: bytes, level: int) -> dict[str, int]:
    """Read damage only for success99/character/skill8/monster in lv1..5 context.

    The caller must establish the trusted current level: 99 has no level.
    A decoded damage is not an ACK for any pending operation or permission
    to mutate a world object. Failure tails remain unread and unexposed.
    """
    parsed = skill_alarm(packet)
    if type(level) is not int or not 1 <= level <= 5:
        raise ValueError('Invalid fireball level')
    if (parsed['caster_kind'] == 3 and parsed['target_kind'] == 4
            and parsed['skill'] == 8 and parsed['raw_result'] == 1):
        parsed['damage'] = struct.unpack_from('<H', packet, 6)[0]
    return parsed


def skill_broadcast(packet: bytes) -> dict[str, int]:
    """Parse exactly 11B of 9A; each source/target = kind3 | entity13.

    Preserve all 13 entity bits, unlike 99's 10-bit target. A structural
    entity does not prove a known world object. level is the full raw u8,
    not a permission or a verified catalog level. raw_result is unclassified.
    The u16 value is omitted here too; HP/MP must come from authoritative
    attribute packets, never this effect broadcast.
    """
    packet = _packet(packet, 0x9a, 11)
    source, target, raw_result, skill = struct.unpack_from('<HHBH', packet, 1)
    source_kind, target_kind = source >> 13, target >> 13
    if source_kind > 4 or target_kind > 4:
        raise ValueError('Invalid skill broadcast kind')
    _skill(skill)
    return {'source_kind': source_kind, 'source_id': source & 8191,
            'target_kind': target_kind, 'target_id': target & 8191,
            'raw_result': raw_result, 'skill': skill, 'level': packet[10]}
