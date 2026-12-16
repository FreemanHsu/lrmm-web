"""Synchronous owner-pet session adapter; no transport, intents, or ACKs.

The dispatcher must reset after a real 66 and invalidate on every non-online
phase. It must route only owner pet BC/BD here, and retain the returned original
67 for CorePickup evidence. Delayed motion and outgoing guards remain caller
responsibilities. See T134; this mixin is not standalone integration.
"""
import copy

from entry import pet_entry
from pet_lifecycle import PetLifecycle


def _rows(records):
    pets = {}
    for key, record in records.items():
        projection = record['projection']
        row = copy.deepcopy(projection['view'])
        origin = copy.deepcopy(projection['origin'])
        row.update(generation=record['generation'], origin=origin,
                   projection_revision=projection['revision'],
                   provenance=projection['provenance'],
                   stats_current=projection['stats_current'])
        if (origin['storage'], origin['slot']) == (row['storage'], row['slot']):
            # Compatibility evidence is still the received origin, including
            # after BC/BD. It is never a serialized version of this view.
            row.update(record_hex=origin['record_hex'], raw_hash=origin['raw_hash'])
        pets[key] = row
    return pets


def _active(records):
    return {record['projection']['view']['slot'] + 1: record
            for record in records.values()
            if record['projection']['view']['storage'] == 0}


def _cancel_members(pending, removed):
    if pending is None or not removed:
        return pending, []
    slots, targets, received = (pending[name] for name in
                                ('slots', 'targets', 'received'))
    if (type(slots) is not list or type(targets) is not list
            or type(received) is not list or len(slots) != len(targets)
            or any(type(slot) is not int or not 0 <= slot <= 3 for slot in slots)
            or len(set(slots)) != len(slots)
            or any(type(slot) is not int or slot not in slots for slot in received)):
        raise ValueError('Invalid owner pet pending movement members')
    cancelled = [slot for slot in slots if slot in removed]
    if not cancelled:
        return pending, []
    candidate = copy.deepcopy(pending)
    candidate['slots'] = [slot for slot in slots if slot not in removed]
    candidate['targets'] = [copy.deepcopy(target) for slot, target in zip(slots, targets)
                            if slot not in removed]
    candidate['received'] = [slot for slot in received if slot not in removed]
    # Removing a participant cancels its wait, never acknowledges any move.
    # Existing real replies can already cover every remaining participant.
    waiting = set(candidate['slots']) - set(candidate['received'])
    return (candidate if waiting else None), cancelled


class OwnerPetSession:
    def init_owner_pet_session(self):
        self.owner_pets = None
        self.owner_pet_context = None
        self.owner_roster_legacy_safe = False

    def reset_owner_pet_entry(self):
        """Called after world/player/latest[0] are installed by a real 66."""
        if (type(self.epoch) is not int or type(self.entry_generation) is not int
                or self.client is None or getattr(self.client, 'zone', None) is None
                or not isinstance(self.world, dict) or 'player' not in self.world
                or 0 not in self.latest):
            raise ValueError('Missing owner pet entry context')
        lifecycle = PetLifecycle(self.epoch)
        context = (self.epoch, self.client, self.world, self.client.zone,
                   self.entry_generation)
        player_motion = dict(self.latest[0], generation=0)
        self.owner_pets = lifecycle
        self.owner_roster_legacy_safe = True
        self.owner_pet_context = context
        self.world['pets'] = {}
        self.world['pet_roster_revision'] = 0
        self.world['pet_roster_entry_generation'] = self.entry_generation
        self.latest[0] = player_motion

    def invalidate_owner_pet_context(self):
        """Latch out buffered old packets until the next real entry reset."""
        self.owner_pet_context = None

    def invalidate_pet_attack_position(self, active, generation, before_write):
        """An attack may move its caster without supplying a new position."""
        slot = active + 1
        if (generation is None or not self._owner_pet_current()
                or before_write is None or self.latest.get(slot) is not before_write
                or before_write.get('generation') != generation):
            # A 76 delivered during drain already replaced the old motion.
            return
        revision = before_write['motion_revision'] + 1
        # Replace instead of mutating: a delayed pre-attack 76 still owns its
        # previous revision and must not be delivered as the new position.
        self.latest[slot] = dict(before_write, motion_revision=revision,
                                 position_valid=False, position_requires_resync=True,
                                 position_source='pet_attack')
        self.emit('pet_position_uncertain', entry_generation=self.entry_generation,
                  slot=slot, generation=generation, motion_revision=revision)

    def _owner_pet_current(self):
        context = self.owner_pet_context
        return (context is not None and type(self.epoch) is int
                and type(self.entry_generation) is int
                and self.epoch == context[0] and self.client is context[1]
                and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3]
                and self.entry_generation == context[4])

    def _owner_pet_seed(self, slot, record, t, initial):
        owner = self.latest[0]
        cell = owner['cell']
        if (type(cell) is not list or len(cell) != 2
                or any(type(value) is not int or not 0 <= value <= 255 for value in cell)):
            raise ValueError('Invalid owner pet motion seed')
        stationary = (cell == owner['target'] and owner.get('position_valid') is True
                      and self.pending is None and not self.world['combat']['target']
                      and self.motion_proof is True and self.motion_attack_tainted is False)
        view = record['projection']['view']
        return {'slot': slot, 'active_slot': slot - 1,
                'generation': record['generation'], 'motion_revision': 0,
                'cell': list(cell), 'target': list(cell),
                'budget': min(view['budget'], 31),
                'deadline': self.world['clock']['server_tick'] if initial else None,
                'received_ms': t, 'delay_ms': 0,
                'position_source': 'owner_stationary_report' if stationary else 'owner_projection',
                'position_valid': stationary}

    def observe_owner_pet(self, body, t):
        """Atomically project a valid owner packet; return only raw parsed 67.

        Initial enumeration uses a candidate PetSnapshot so even a later
        reduction/seed/pending validation failure leaves its barrier unchanged.
        PetLifecycle uses immutable states, making a shallow candidate safe;
        its apply operation replaces the candidate state without changing ours.
        """
        if not self._owner_pet_current():
            return None
        if type(self.skill_rx_seq) is not int:
            raise ValueError('Invalid owner pet receive sequence')
        before = self.owner_pets.snapshot()
        if (before['last_sequence'] is not None
                and self.skill_rx_seq <= before['last_sequence']):
            return None
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid owner pet packet type or length')
        body = bytes(body)
        parsed = None
        snapshot = copy.deepcopy(self.pet_snapshot)
        if body[0] == 0x67:
            parsed = pet_entry(body)
            snapshot.observe(parsed)
        elif not snapshot.complete:
            raise ValueError('Owner pet control requires complete entry snapshot')
        candidate = copy.copy(self.owner_pets)
        if body[0] == 0x6e:
            if len(body) != 11:
                raise ValueError('Invalid owner pet state length')
            identity = int.from_bytes(body[1:3], 'little')
            active, owner = identity >> 13, identity & 8191
            if active > 2 or owner != self.world['player']['entity_id']:
                raise ValueError('Invalid owner pet state identity')
            candidate.observe_state(active, body[3], self.epoch, self.skill_rx_seq)
            notice = None
        else:
            notice = candidate.apply(body, self.epoch, self.skill_rx_seq)
        after = candidate.snapshot()
        old_active, new_active = _active(before['records']), _active(after['records'])
        removed = [{'slot': slot, 'generation': record['generation']}
                   for slot, record in sorted(old_active.items())
                   if slot not in new_active
                   or new_active[slot]['generation'] != record['generation']]
        added = []
        latest = dict(self.latest)
        for actor in removed:
            latest.pop(actor['slot'], None)
        for slot, record in sorted(new_active.items()):
            if slot not in old_active or old_active[slot]['generation'] != record['generation']:
                initial = (body[0] == 0x67 and not self.loaded
                           and not snapshot.complete and slot not in old_active)
                actor = self._owner_pet_seed(slot, record, t, initial)
                latest[slot] = actor
                added.append(copy.deepcopy(actor))
        pending, cancelled = _cancel_members(self.pending,
                                             {actor['slot'] for actor in removed})
        pets = _rows(after['records'])
        event = {'entry_generation': self.entry_generation,
                 'revision': after['revision'], 'pets': copy.deepcopy(pets),
                 'opcode': body[0], 'sequence': self.skill_rx_seq, 'received_ms': t,
                 'actors_added': added, 'actors_removed': removed,
                 'pending_cancelled_slots': cancelled}
        # No awaits or further parsing/semantic validation after this point.
        # Keep snapshot identity for the caller's pending 69 write guard.
        self.owner_pets = candidate
        if snapshot.complete and (removed or added):
            self.owner_roster_legacy_safe = False
        self.pet_snapshot.records = snapshot.records
        self.world['pets'] = pets
        self.world['pet_roster_revision'] = after['revision']
        self.latest = latest
        self.pending = pending
        if notice is not None:
            self.emit('pet_notice', notice=copy.deepcopy(notice), received_ms=t)
        else:
            self.emit('owner_pets', **event)
        return parsed
