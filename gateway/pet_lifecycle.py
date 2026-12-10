"""Pure owner-pet containers for one entry epoch; no transport or intent ACK.

Callers supply received bodies in monotonic local receive order. Sequence and
generation are local versions, not server serials or event/request identities.
After an error the caller must decide how to resynchronize; this module neither
retries nor invents missing source evidence. Retired views are not active pets.
"""
from dataclasses import dataclass

from pet_control import parse_pet_control
from pet_view import PetView
from pet_growth import parse_pet_growth
from pet_equipment import parse_pet_equipment, parse_pocket_pet_stats


def _integer(value, name):
    if type(value) is not int:
        raise ValueError(f'Invalid pet lifecycle {name}')


@dataclass(frozen=True)
class _Record:
    generation: int
    projection: PetView

    def public(self):
        return {'generation': self.generation,
                'projection': self.projection.public()}


@dataclass(frozen=True)
class _State:
    records: dict
    retired: dict
    next_generation: int = 1
    revision: int = 0
    last_sequence: object = None


class PetLifecycle:
    """Apply complete 67 or T107/T125 controls; snapshot returns JSON values.

    apply returns a fresh, unattributed codec notice for 90, otherwise None.
    Valid fresh events advance revision/last_sequence even when 53/91 merely
    repeat an existing removal. Stale epoch/sequence events are ignored before
    parsing the body. All integer types are strict, with no implicit coercion.
    """

    def __init__(self, epoch):
        _integer(epoch, 'epoch')
        self._epoch = epoch
        self._state = _State({}, {})

    def snapshot(self):
        state = self._state
        return {'epoch': self._epoch, 'revision': state.revision,
                'last_sequence': state.last_sequence,
                'next_generation': state.next_generation,
                'records': {key: record.public()
                            for key, record in state.records.items()},
                'retired': {key: record.public()
                            for key, record in state.retired.items()}}

    def observe_state(self, active_slot, status, epoch, sequence):
        """Apply caller-attributed state only to a currently active generation.

        The caller owns 6E parsing and owner identity checks. Unlike private
        BC/BD, a public state event cannot be attributed to a retired pet.
        """
        _integer(epoch, 'epoch')
        _integer(sequence, 'sequence')
        state = self._state
        if epoch != self._epoch or (state.last_sequence is not None
                                   and sequence <= state.last_sequence):
            return None
        _integer(active_slot, 'active slot')
        if not 0 <= active_slot <= 2:
            raise ValueError('Invalid pet lifecycle active slot')
        key = f'0:{active_slot}'
        if key not in state.records:
            raise ValueError('Unknown active pet state source')
        source = state.records[key]
        projection = source.projection.updated_state(status)
        records = dict(state.records)
        records[key] = _Record(source.generation, projection)
        self._state = _State(records, state.retired, state.next_generation,
                             state.revision + 1, sequence)
        return None

    def apply(self, body, epoch, sequence):
        _integer(epoch, 'epoch')
        _integer(sequence, 'sequence')
        state = self._state
        if epoch != self._epoch or (state.last_sequence is not None
                                   and sequence <= state.last_sequence):
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid pet lifecycle packet type or length')
        body = bytes(body)
        # Candidate containers share only immutable records/projections. No
        # state is changed, including sequence/generation, before final commit.
        records, retired = dict(state.records), dict(state.retired)
        next_generation = state.next_generation
        notice = None
        if body[0] == 0x67:
            projection = PetView.from_packet(body)
            address = projection.public()['view']
            key = f"{address['storage']}:{address['slot']}"
            records[key] = _Record(next_generation, projection)
            next_generation += 1
            if address['storage'] == 0:
                retired.pop(str(address['slot']), None)
        elif body[0] in (0x4e, 0x4c, 0x3d, 0x4b) or (
                body[0] == 0xbc and len(body) > 1 and 10 <= body[1] <= 29):
            event = (parse_pocket_pet_stats(body) if body[0] == 0xbc
                     else parse_pet_equipment(body))
            if body[0] == 0x4b:
                notice = event  # Unattributed numeric refusal, not an intent ACK.
            else:
                storage = 1 if body[0] in (0x4e, 0xbc) else event['storage']
                slot = event['pocket_slot'] if storage == 1 and body[0] in (0x4e, 0xbc) else event['slot']
                key = f'{storage}:{slot}'
                # These new events have no proven retired-source attribution.
                if key not in records:
                    raise ValueError('Unknown current pet equipment or stats source')
                source = records[key]
                if body[0] == 0x4e:
                    projection = source.projection.equipped(event['equipment_slot'], event['item'], event['duration'])
                elif body[0] == 0x4c:
                    projection = source.projection.removed_equipment(event['equipment_slot'])
                elif body[0] == 0x3d:
                    projection = source.projection.updated_equipment_duration(event['equipment_slot'], event['duration'])
                else:
                    projection = source.projection.updated_pocket_stats(event['stats'], event['synergy'])
                records[key] = _Record(source.generation, projection)
        else:
            event = parse_pet_growth(body) if body[0] in (0xb6, 0xb8) else parse_pet_control(body)
            opcode = event['opcode']
            if opcode in (0x53, 0xbc, 0xbd, 0x8e, 0x8f, 0xb6, 0xb8):
                active_slot = str(event['active_slot'])
                active_key = f'0:{active_slot}'
            if opcode in (0x8e, 0x8f, 0x90, 0x91, 0xa4):
                pocket_key = f"1:{event['pocket_slot']}"
            if opcode == 0x53:
                if active_key in records:
                    retired[active_slot] = records.pop(active_key)
                elif active_slot not in retired:
                    raise ValueError('Unknown removed active pet')
            elif opcode == 0x8f:
                if (pocket_key not in records or active_key in records
                        or active_slot in retired):
                    raise ValueError('Pet summon source or destination conflict')
                # converted validates the attributed source count against the
                # actual 8F tuple before any containers/generation are committed.
                projection = records[pocket_key].projection.converted(
                    0, event['active_slot'], event['equipment_durations'])
                records[active_key] = _Record(next_generation, projection)
                del records[pocket_key]
                next_generation += 1
            elif opcode == 0x8e:
                if (active_slot not in retired or active_key in records
                        or pocket_key in records):
                    raise ValueError('Pet recall source or destination conflict')
                projection = retired[active_slot].projection.converted(
                    1, event['pocket_slot'], event['equipment_durations'])
                records[pocket_key] = _Record(next_generation, projection)
                del retired[active_slot]
                next_generation += 1
            elif opcode in (0xbc, 0xbd, 0xb6, 0xb8):
                container, key = ((records, active_key) if active_key in records
                                  else (retired, active_slot))
                if key not in container:
                    raise ValueError('Unknown pet stats source')
                source = container[key]
                if opcode == 0xbc:
                    projection = source.projection.updated_stats(event['stats'],
                                                                 event['synergy'])
                elif opcode == 0xbd:
                    projection = source.projection.updated_stat(event['index'],
                                                                event['value'])
                elif opcode == 0xb6:
                    projection = source.projection.updated_experience(event['experience'])
                else:
                    projection = source.projection.updated_level(event['level'],
                        event['base_experience'], event['next_experience'], event['stats'])
                container[key] = _Record(source.generation, projection)
            elif opcode == 0xa4:
                if pocket_key not in records:
                    raise ValueError('Unknown revived pocket pet')
                source = records[pocket_key]
                records[pocket_key] = _Record(source.generation,
                                              source.projection.revived())
            elif opcode == 0x91:
                records.pop(pocket_key, None)
            elif opcode == 0x90:
                notice = event
        candidate = _State(records, retired, next_generation,
                           state.revision + 1, sequence)
        self._state = candidate
        return notice
