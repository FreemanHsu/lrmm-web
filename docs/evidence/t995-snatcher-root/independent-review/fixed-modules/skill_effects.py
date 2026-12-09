"""Pure 1707 effect notifications and current-character effect state.

45 is a delta, never a complete snapshot or a duration. The complete 66
trailer is a separate source. T441 archives the original code behind both.
No clock, transport, cast acknowledgement, or character identity is used.
"""
from dataclasses import dataclass
import struct


def _uint(value, maximum, label):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('Invalid ' + label)


def _epoch(value):
    if type(value) is not int or value < 0:
        raise ValueError('Invalid skill effect epoch')


def _bytes(value):
    if not isinstance(value, (bytes, bytearray)):
        raise ValueError('Invalid skill effects type')
    return bytes(value)


def _rows(data):
    return [{'skill': data[i], 'effect': data[i + 1]}
            for i in range(0, len(data), 2)]


def skill_effects(packet: bytes) -> dict:
    """Decode exactly 45 kind:u8 entity:u16LE action:u8 count:u8 + pairs.

    Preserve all raw u8 fields, wire order and duplicates. The known start
    and expiry producers do not establish a global skill/effect/count bound;
    in particular the expiry loop's 16 slots is not an effect-ID limit.
    Unknown actions are decoded but cannot be applied by the reducer.
    """
    packet = _bytes(packet)
    if len(packet) < 6 or packet[0] != 0x45:
        raise ValueError('Invalid skill effects header')
    kind, entity, action, count = struct.unpack_from('<BHBB', packet, 1)
    if len(packet) != 6 + 2 * count:
        raise ValueError('Invalid skill effects length')
    return {'kind': kind, 'entity': entity, 'action': action,
            'effects': _rows(packet[6:])}


def skill_effect_snapshot(tail: bytes) -> list[dict[str, int]]:
    """Decode the complete 66 trailer starting at its effect-count byte.

    This starts AFTER guild.rank, not at a fixed packet offset: guild.name
    is NUL terminated. Caller must validate all preceding 66 fields and use
    the same packet's entity. MakeMyInfoPacket scans exactly 16 active slots.
    Skill/effect bytes and duplicate effect order remain raw, as on client.
    """
    tail = _bytes(tail)
    if not tail or tail[0] > 16 or len(tail) != 1 + 2 * tail[0]:
        raise ValueError('Invalid skill effect snapshot length or count')
    return _rows(tail[1:])


def _event(event):
    if type(event) is not dict or set(event) != {'kind', 'entity', 'action', 'effects'}:
        raise ValueError('Invalid skill effect event')
    for key, maximum in (('kind', 255), ('entity', 65535), ('action', 255)):
        _uint(event[key], maximum, 'skill effect ' + key)
    rows = event['effects']
    if type(rows) is not list or len(rows) > 255:
        raise ValueError('Invalid skill effect rows')
    result = []
    for row in rows:
        if type(row) is not dict or set(row) != {'skill', 'effect'}:
            raise ValueError('Invalid skill effect row')
        _uint(row['skill'], 255, 'skill effect skill')
        _uint(row['effect'], 255, 'skill effect slot')
        result.append((row['effect'], row['skill']))
    return result


@dataclass(frozen=True)
class SelfSkillEffects:
    """Immutable observations for one character/epoch, not cast results.

    active contains (effect, skill) pairs sorted by effect. known_absent
    records slots explicitly ended in this epoch; other missing slots are
    unknown until a complete 66 snapshot. complete is never set by 45.
    """
    epoch: int
    entity: int
    active: tuple[tuple[int, int], ...] = ()
    known_absent: tuple[int, ...] = ()
    complete: bool = False

    def __post_init__(self):
        _epoch(self.epoch)
        _uint(self.entity, 65535, 'skill effect owner')
        if type(self.complete) is not bool or type(self.active) is not tuple or type(self.known_absent) is not tuple:
            raise ValueError('Invalid skill effect state')
        seen = set()
        for pair in self.active:
            if type(pair) is not tuple or len(pair) != 2:
                raise ValueError('Invalid skill effect state row')
            effect, skill = pair
            _uint(effect, 255, 'skill effect slot')
            _uint(skill, 255, 'skill effect skill')
            if effect in seen:
                raise ValueError('Duplicate skill effect state slot')
            seen.add(effect)
        for effect in self.known_absent:
            _uint(effect, 255, 'absent skill effect slot')
            if effect in seen:
                raise ValueError('Duplicate or active absent skill effect slot')
            seen.add(effect)

    def public(self) -> dict:
        return {'epoch': self.epoch, 'kind': 3, 'entity': self.entity,
                'complete': self.complete,
                'effects': [{'skill': skill, 'effect': effect}
                            for effect, skill in self.active],
                'known_absent': list(self.known_absent)}


def reset_skill_effect_state(epoch: int, entity: int) -> SelfSkillEffects:
    """Explicit new-owner/connection/map boundary; missing effects are unknown.

    Caller must advance epoch at every boundary, even if entity is reused.
    There is no way to detect an old packet mislabeled with the new epoch.
    """
    return SelfSkillEffects(epoch=epoch, entity=entity)


def reduce_skill_effects(state: SelfSkillEffects, event: dict, *, epoch: int) -> SelfSkillEffects:
    """Apply a current-owner 45 delta atomically, without modifying inputs.

    Native client ignores effect 0 in 45. Starts replace by effect slot;
    ends remove by effect slot even if the carried skill differs. Repeated
    ends are idempotent here: the native UI counter underflow is not state.
    Unknown current-owner actions raise, never silently mean end. Other
    kinds/entities/epochs do not alter this character's observations.
    """
    if type(state) is not SelfSkillEffects:
        raise ValueError('Invalid skill effect state')
    _epoch(epoch)
    rows = _event(event)
    if epoch != state.epoch or event['kind'] != 3 or event['entity'] != state.entity:
        return state
    if event['action'] not in (0, 1):
        raise ValueError('Unknown skill effect action')
    active, absent = dict(state.active), set(state.known_absent)
    for effect, skill in rows:
        if effect == 0:
            continue
        if event['action'] == 0:
            active[effect] = skill
            absent.discard(effect)
        else:
            active.pop(effect, None)
            absent.add(effect)
    return SelfSkillEffects(state.epoch, state.entity, tuple(sorted(active.items())),
                            tuple(sorted(absent)), state.complete)


def apply_skill_effect_snapshot(state: SelfSkillEffects, tail: bytes, *,
                                epoch: int, entity: int) -> SelfSkillEffects:
    """Replace from one complete current-owner 66 trailer, not a 45 delta.

    Snapshot rows are applied in wire order; last skill wins for a repeated
    effect slot. Unlike 45, native 66 does not skip effect 0. A validated
    zero-count trailer proves empty at that snapshot, not after disconnect.
    This function never supplies a missing skill-cast acknowledgement.
    """
    if type(state) is not SelfSkillEffects:
        raise ValueError('Invalid skill effect state')
    _epoch(epoch)
    _uint(entity, 65535, 'skill effect owner')
    if epoch != state.epoch or entity != state.entity:
        return state
    rows = skill_effect_snapshot(tail)
    active = {row['effect']: row['skill'] for row in rows}
    return SelfSkillEffects(state.epoch, state.entity, tuple(sorted(active.items())), (), True)
