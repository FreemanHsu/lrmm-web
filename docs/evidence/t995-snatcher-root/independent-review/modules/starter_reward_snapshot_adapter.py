"""Read-only, synchronous bridge from accepted entry packets to T233 inputs.

The dispatcher owns callback attribution: reset only after a successful 66 and
owner/quest resets; observe only after a successful reducer, before any await.
Invalidate before a non-online phase or replacing an entry/connection. These
hooks are wired into StandaloneBridge with feature-local failure latching.
No transport or journal exists here, and an untrusted packet is not authenticated by this
module. Never expose the hooks or accept their input from HTTP/JSON.
"""
import copy
import json

from entry import map_entry
from gameplay import inventory_entry
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from pet_snapshot import PetSnapshot
from quest_state import parse_quest_snapshot
from shop import gold_update
from skills import skill_list, skill_points
from starter_reward_snapshot import canonical_baseline, normalize_snapshot


_MAX_COUNTER = (1 << 53) - 1
_PLAYER = ('name', 'type', 'cell', 'gold', 'nickname')
_WORLD = ('map', 'inventory', 'pets', 'skills', 'skill_points', 'quests',
          'pets_snapshot_complete', 'skills_snapshot_complete',
          'quests_snapshot_complete')
_OBSERVED = {0x68, 0x4a, 0x46, 0x43, 0xbe}


def _same(left, right):
    # Python equality alone would accept True == 1 in redundant evidence.
    try:
        return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
            right, sort_keys=True, allow_nan=False)
    except (TypeError, RecursionError) as error:
        raise ValueError('Invalid starter authority projection') from error


def _positive(value):
    return type(value) is int and 1 <= value <= _MAX_COUNTER


class StarterRewardSnapshotAdapter:
    def init_starter_snapshot_adapter(self):
        self._starter_snapshot_context = None
        self._starter_snapshot_pet_barrier = None
        self._starter_snapshot_sections = set()
        self._starter_snapshot_sequence = None
        self._starter_snapshot_gold = None
        self._starter_snapshot_skills = None
        self._starter_snapshot_points = None

    def invalidate_starter_snapshot_context(self):
        self.init_starter_snapshot_adapter()

    def _starter_coordinates(self):
        epoch = getattr(self, 'epoch', None)
        generation = getattr(self, 'entry_generation', None)
        client = getattr(self, 'client', None)
        world = getattr(self, 'world', None)
        zone = getattr(client, 'zone', None)
        if (not _positive(epoch) or not _positive(generation)
                or client is None or zone is None or type(world) is not dict):
            raise ValueError('Missing starter entry coordinates')
        return epoch, client, world, zone, generation

    @staticmethod
    def _starter_matches(context, current):
        return (type(context) is tuple and len(context) == 5
                and type(context[0]) is int and context[0] == current[0]
                and context[1] is current[1] and context[2] is current[2]
                and context[3] is current[3]
                and type(context[4]) is int and context[4] == current[4])

    def _starter_sources(self, current):
        for name in ('owner_pet_context', 'quest_context'):
            if not self._starter_matches(getattr(self, name, None), current):
                raise ValueError('Missing or stale starter ' + name)
        gold = getattr(self, 'gold_context', None)
        if (type(gold) is not tuple or len(gold) != 3
                or type(gold[0]) is not int or gold[0] != current[0]
                or gold[1] is not current[1] or gold[2] is not current[2]):
            raise ValueError('Missing or stale starter gold context')

    def _starter_current(self):
        current = self._starter_coordinates()
        if not self._starter_matches(
                getattr(self, '_starter_snapshot_context', None), current):
            raise ValueError('Missing or stale independent starter entry context')
        self._starter_sources(current)
        if (type(getattr(self, 'pet_snapshot', None)) is not PetSnapshot
                or self.pet_snapshot is not self._starter_snapshot_pet_barrier):
            raise ValueError('Starter pet enumeration context changed')
        return current

    def reset_starter_snapshot_entry(self, body):
        """Bind a real parsed 66 after world, gold, owner and quest installation.

        Reparse the bounded non-authentication body to verify the initial
        projection. No complete section is inferred from seen/ready/dicts.
        """
        if not isinstance(body, (bytes, bytearray)) or not body or body[0] != 0x66:
            raise ValueError('Starter entry requires a complete 66')
        parsed = map_entry(bytes(body), 0)
        current = self._starter_coordinates()
        self._starter_sources(current)
        world = current[2]
        player = world.get('player')
        if (type(player) is not dict or world.get('map') != parsed['map']
                or any(key not in player or not _same(player[key], parsed['player'][key])
                       for key in (*_PLAYER, 'entity_id'))):
            raise ValueError('Starter 66 does not match installed player')
        sequence = getattr(self, 'skill_rx_seq', None)
        snapshot = getattr(self, 'pet_snapshot', None)
        if (not _positive(sequence) or type(snapshot) is not PetSnapshot
                or snapshot.complete is not False or snapshot.records
                or world.get('pets_snapshot_complete') is not False
                or world.get('skills_snapshot_complete') is not False
                or world.get('quests_snapshot_complete') is not False
                or type(getattr(self, 'quest_last_sequence', None)) is not int
                or getattr(self, 'quest_last_sequence', None) != sequence):
            raise ValueError('Starter reset requires fresh incomplete entry reducers')
        self._starter_owner(current)
        self._starter_snapshot_context = current
        self._starter_snapshot_pet_barrier = snapshot
        self._starter_snapshot_sections = {0x66}
        self._starter_snapshot_sequence = sequence
        self._starter_snapshot_gold = parsed['player']['gold']
        self._starter_snapshot_skills = None
        self._starter_snapshot_points = None

    def observe_starter_snapshot_packet(self, body):
        """Verify accepted 68/4A/46/43/BE after the corresponding reducer.

        False means an unrelated opcode; stale/malformed/mismatched evidence
        raises without advancing any proof. 85/42/57/pet changes need no new
        completeness proof: their existing authority reducers own the values.
        """
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid starter observation packet')
        body = bytes(body)
        opcode = body[0]
        if opcode not in _OBSERVED:
            return False
        self._starter_current()
        sequence = getattr(self, 'skill_rx_seq', None)
        if not _positive(sequence) or sequence <= self._starter_snapshot_sequence:
            raise ValueError('Stale starter observation sequence')
        world = self.world
        if opcode == 0x68:
            matches = (_same(inventory_entry(body), world.get('inventory'))
                       and self.pet_snapshot.complete is True
                       and world.get('pets_snapshot_complete') is True)
        elif opcode == 0x4a:
            matches = _same(skill_list(body), world.get('skills'))
        elif opcode == 0x46:
            matches = _same(skill_points(body), world.get('skill_points'))
        elif opcode == 0x43:
            matches = (_same(parse_quest_snapshot(body), world.get('quests'))
                       and world.get('quests_snapshot_complete') is True
                       and type(self.quest_last_sequence) is int
                       and self.quest_last_sequence == sequence)
        else:
            matches = _same(gold_update(body), world['player'].get('gold'))
        if not matches:
            raise ValueError('Starter packet does not match accepted projection')
        if opcode in (0x4a, 0x46) and getattr(self, 'skill_change_resync', None) is not False:
            raise ValueError('Starter skills require a valid entry')
        if opcode == 0x4a:
            self._starter_snapshot_skills = copy.deepcopy(world['skills'])
        elif opcode == 0x46:
            self._starter_snapshot_points = world['skill_points']
        elif opcode == 0xbe:
            self._starter_snapshot_gold = world['player']['gold']
        self._starter_snapshot_sections.add(opcode)
        self._starter_snapshot_sequence = sequence
        return True

    def _starter_owner(self, current):
        lifecycle = getattr(self, 'owner_pets', None)
        if type(lifecycle) is not PetLifecycle:
            raise ValueError('Starter owner requires actual PetLifecycle')
        owner = lifecycle.snapshot()
        world = current[2]
        if (type(owner['epoch']) is not int or owner['epoch'] != current[0]
                or type(world.get('pet_roster_revision')) is not int
                or world['pet_roster_revision'] != owner['revision']
                or not _same(_rows(owner['records']), world.get('pets'))):
            raise ValueError('Starter owner lifecycle/world mismatch')
        return {'active': [key for key in owner['records'] if key.startswith('0:')],
                'pocket': [key for key in owner['records'] if key.startswith('1:')],
                'retired_count': len(owner['retired'])}

    def current_starter_snapshot(self):
        """Return detached exact T233 input, including honest partial entries."""
        epoch, client, world, _, generation = current = self._starter_current()
        character = getattr(client, 'character', None)
        if type(character) is not dict or not {'slot', 'name', 'type'} <= character.keys():
            raise ValueError('Missing selected starter character')
        try:
            projected = {name: world[name] for name in _WORLD}
            projected['player'] = {name: world['player'][name] for name in _PLAYER}
        except (KeyError, TypeError) as error:
            raise ValueError('Missing starter world projection') from error
        sections = self._starter_snapshot_sections
        if not _same(projected['player']['gold'], self._starter_snapshot_gold):
            raise ValueError('Starter gold lacks accepted current evidence')
        # Learning packets invalidate the entry; only fresh full 4A/46 can
        # establish skills. A missed hook must not certify a replacement list.
        if getattr(self, 'skill_change_resync', None) is False:
            if ((0x4a in sections and not _same(projected['skills'], self._starter_snapshot_skills))
                    or (0x46 in sections and not _same(projected['skill_points'], self._starter_snapshot_points))):
                raise ValueError('Starter skills lack accepted current evidence')
        inventory = 0x68 in sections and self.pet_snapshot.complete is True
        complete = {'entry66': 0x66 in sections, 'inventory68': inventory,
                    'pets': inventory and world['pets_snapshot_complete'] is True,
                    'skills': ({0x4a, 0x46} <= sections
                               and world['skills_snapshot_complete'] is True
                               and getattr(self, 'skill_change_resync', None) is False),
                    'quests43': 0x43 in sections and world['quests_snapshot_complete'] is True,
                    'gold': 0x66 in sections, 'owner': inventory}
        snapshot = {'epoch': epoch, 'entry_generation': generation,
                    'identity': {name: character[name] for name in ('slot', 'name', 'type')},
                    'world': projected, 'owner': self._starter_owner(current),
                    'barriers': {name: {'epoch': epoch, 'entry_generation': generation,
                                        'current': True, 'complete': value}
                                 for name, value in complete.items()}}
        # Validate bounds/schema before copying. Do not return normalize's extra
        # output fields, nor silently filter malformed nested authority records.
        normalize_snapshot(snapshot)
        return copy.deepcopy(snapshot)

    def current_starter_baseline(self):
        return canonical_baseline(self.current_starter_snapshot())
