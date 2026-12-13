"""One ordinary pocket-pet equip: actual 85 -> 4E -> BC receipts.

No sender, asset prediction, retry, rollback, effect or persistence claim.
The session owns full trusted-profile admission, complete entry/owner/context,
shared locks, receive attribution and recovery. Original 67 remains evidence.
"""
import copy

from entry import map_entry
from equipment import equipment_event
from gameplay import inventory_delta, inventory_entry
from owner_pet_session import _rows
from pet_equipment import equip_request, parse_pet_equipment, parse_pocket_pet_stats
from pet_equipment_profiles import compatible_slots, ordinary_source, profile
from pet_revive_intent import _equal, _integer, _request_id, _snapshot
from pet_revive_scroll import _inventory, _put
from player_growth import player_growth_notice
from shop import gold_update


_SEQUENCE_CAP = 2 ** 53 - 1
_PET_EVENTS = (0x67, 0x4e, 0x4c, 0x3d, 0x4b, 0x53, 0x8e, 0x8f,
               0x90, 0x91, 0xa4)


def _replay_pet(body, before, post, epoch, sequence):
    """Validate the whole applied lifecycle, including unrelated no-ops.

    6E owner attribution belongs to the adapter. An actual change must replay
    exactly but remains conservatively conflicting, never transaction proof.
    """
    opcode = body[0]
    replay = copy.copy(before)
    if opcode in _PET_EVENTS:
        replay.apply(body, epoch, sequence)
    elif opcode in (0xbc, 0xbd, 0xb6, 0xb8):
        if len(body) < 2:
            raise ValueError('Invalid pet equipment stats observation')
        if body[1] == 3:
            if opcode in (0xb6, 0xb8):
                player_growth_notice(body)
            elif (len(body) != (33 if opcode == 0xbc else 5)
                  or opcode == 0xbd and body[2] >= 14):
                raise ValueError('Invalid pet equipment player stats observation')
        else:
            replay.apply(body, epoch, sequence)
    elif opcode == 0x6e:
        if len(body) != 11:
            raise ValueError('Invalid pet equipment entity state observation')
        if not _equal(before.snapshot(), post):
            active = int.from_bytes(body[1:3], 'little') >> 13
            replay.observe_state(active, body[3], epoch, sequence)
    elif opcode == 0x66:
        map_entry(body, 0)  # A complete entry ends an intent, never supplies ACK.
    if not _equal(replay.snapshot(), post):
        raise ValueError('Pet equipment packet does not match lifecycle transition')


class PetEquipmentIntent:
    """Ordered receipts on continuous real lifecycle/inventory/gold versions.

    Observe every successfully projected packet. Stale context/sequence is
    ignored before parsing. Malformed or fabricated transitions raise without
    committing even a sequence floor. Terminal observations are immutable.
    """

    def __init__(self, request_id, pocket_slot, equipment_slot, bag_slot,
                 lifecycle, *, expected_pet, expected_item, inventory, gold,
                 sequence, entry_generation, profile_id):
        _request_id(request_id)
        payload = equip_request(pocket_slot, equipment_slot, bag_slot)
        _integer(gold, 0xffffffff, 'equipment gold baseline')
        _integer(sequence, _SEQUENCE_CAP, 'equipment receive floor')
        _integer(entry_generation, _SEQUENCE_CAP, 'equipment entry generation')
        _inventory(inventory)
        item = inventory['pocket'].get(str(bag_slot))
        if item is None or not _equal(item, expected_item) or not ordinary_source(item):
            raise ValueError('Pet equipment requires a complete ordinary single item')
        trusted = profile(item['item'])
        if (trusted is None or type(profile_id) is not str
                or profile_id != trusted['configuration_profile']):
            raise ValueError('Unverified pet equipment profile')
        initial = _snapshot(lifecycle)
        _integer(initial['epoch'], _SEQUENCE_CAP, 'equipment epoch')
        key = f'1:{pocket_slot}'
        source = initial['records'].get(key)
        if (source is None or initial['retired']
                or not _equal(_rows(initial['records']).get(key), expected_pet)):
            raise ValueError('Pet equipment source changed or unavailable')
        projection, view = source['projection'], source['projection']['view']
        opened = view['equipment_slots']
        _integer(opened, 3, 'pet equipment capacity')
        if (view['storage'] != 1 or view['slot'] != pocket_slot
                or type(view['variant']) is not int or view['variant'] != 0
                or projection['stats_current'] is not True or view['hp'] <= 0
                or view['level'] < trusted['require_level'] or opened == 0):
            raise ValueError('Pet equipment requires a living complete pocket pet')
        if not compatible_slots(item['item'], view['equipment_items'], view['equipment_durations']):
            raise ValueError('Pet equipment has an unverified slot dependency')
        empty = [slot for slot in range(opened)
                 if view['equipment_items'][slot] == 0
                 and view['equipment_durations'][slot] == 0]
        if not empty or equipment_slot != empty[0]:
            raise ValueError('Pet equipment requires the first opened empty slot')
        if initial['last_sequence'] is None or sequence < initial['last_sequence']:
            raise ValueError('Pet equipment receive floor conflict')
        self._payload = payload
        self._public = copy.deepcopy(dict(
            kind='pet_equipment', request_id=request_id, epoch=initial['epoch'],
            entry_generation=entry_generation, pocket_slot=pocket_slot,
            equipment_slot=equipment_slot, bag_slot=bag_slot,
            source_generation=source['generation'], profile_id=profile_id,
            expected_pet=expected_pet, expected_item=expected_item,
            status='pending', inventory_observed=False, equipment_observed=False,
            stats_observed=False, partial_observed=False,
            observations=dict(inventory=None, equipment=None, stats=None, rejection=None)))
        self._key, self._source = key, source
        self._last, self._sequence, self._gold = initial, sequence, gold
        self._inventory = copy.deepcopy(inventory)
        self._consumed = copy.deepcopy(inventory)
        del self._consumed['pocket'][str(bag_slot)]

    @property
    def payload(self):
        return self._payload

    def public(self):
        return copy.deepcopy(self._public)

    def observe(self, body, before, after, epoch, sequence, *, inventory_before,
                inventory_after, gold_before, gold_after):
        _integer(epoch, _SEQUENCE_CAP, 'equipment epoch')
        _integer(sequence, _SEQUENCE_CAP, 'equipment receive sequence')
        if epoch != self._public['epoch'] or sequence <= self._sequence:
            return None
        if self._public['status'] != 'pending':
            return self._public['status']
        _integer(gold_before, 0xffffffff, 'equipment gold before')
        _integer(gold_after, 0xffffffff, 'equipment gold after')
        _inventory(inventory_before)
        _inventory(inventory_after)
        pre, post = _snapshot(before), _snapshot(after)
        if (pre['epoch'] != epoch or post['epoch'] != epoch
                or pre['last_sequence'] is None or pre['last_sequence'] >= sequence
                or pre['revision'] < self._last['revision']
                or pre['last_sequence'] < self._last['last_sequence']
                or ((pre['last_sequence'] == self._last['last_sequence'])
                    != (pre['revision'] == self._last['revision']))):
            raise ValueError('Invalid pet equipment lifecycle context')
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid pet equipment observation packet')
        body = bytes(body)
        opcode, event, slot = body[0], None, None
        replay_inventory = copy.deepcopy(inventory_before)
        if opcode == 0x85:
            slot, item = inventory_delta(body)
            _put(replay_inventory, 'pocket', slot, item)
        elif opcode == 0x68:
            replay_inventory = inventory_entry(body)
        elif opcode in (0x8a, 0x8b):
            event = equipment_event(body)
            # No actor parameter: unchanged remote observations are harmless;
            # any exactly explained owner change is a conflict, never proof.
            if not _equal(inventory_before, inventory_after):
                _put(replay_inventory, 'equipment', event['slot'], event['item'])
        elif opcode == 0xbe:
            if gold_update(body) != gold_after:
                raise ValueError('Pet equipment BE does not match applied balance')
        elif opcode in (0x4e, 0x4b):
            event = parse_pet_equipment(body)
        elif opcode == 0xbc and len(body) > 1 and 10 <= body[1] <= 29:
            event = parse_pocket_pet_stats(body)
        if not _equal(replay_inventory, inventory_after):
            raise ValueError('Pet equipment packet does not match inventory transition')
        _replay_pet(body, before, post, epoch, sequence)

        # All validation above is atomic; only a fully explained transition can
        # add evidence or advance the receive floor below.
        public = copy.deepcopy(self._public)
        proof = public['observations']
        result = None
        source = post['records'].get(self._key)
        continuous = (_equal(pre, self._last)
                      and _equal(inventory_before, self._inventory)
                      and gold_before == self._gold)
        if opcode == 0x4b:
            proof['rejection'] = dict(sequence=sequence, kind=event['kind'], code=event['code'])
        if not continuous or gold_after != gold_before:
            result = 'conflict'
        elif opcode in (0x66, 0x67, 0x68):
            result = 'unconfirmed'  # Full state never completes old receipts.
        elif opcode == 0x85:
            if (slot != public['bag_slot'] or body[2] != 0
                    or public['inventory_observed']
                    or not _equal(inventory_after, self._consumed)):
                result = 'conflict'
            else:
                public['inventory_observed'] = True
                proof['inventory'] = dict(sequence=sequence, source_after=None)
        elif opcode == 0x4e:
            if (not public['inventory_observed'] or public['equipment_observed']
                    or event['pocket_slot'] != public['pocket_slot']
                    or event['equipment_slot'] != public['equipment_slot']
                    or event['item'] != public['expected_item']['item']
                    or event['duration'] != public['expected_item']['duration']):
                result = 'conflict'
            else:
                public['equipment_observed'] = True
                proof['equipment'] = dict(sequence=sequence, item=event['item'], duration=event['duration'])
        elif opcode == 0xbc and event is not None and event['pocket_slot'] == public['pocket_slot']:
            if not public['equipment_observed'] or public['stats_observed']:
                result = 'conflict'
            else:
                public['stats_observed'] = True
                proof['stats'] = dict(sequence=sequence, stats=list(event['stats']), synergy=event['synergy'])
                result = 'confirmed'
        elif opcode == 0x4b:
            if public['inventory_observed'] or public['equipment_observed'] or public['stats_observed']:
                result = 'conflict'
            elif event['kind'] == 1 and event['code'] in (1, 2, 255):
                result = 'rejected'
            else:
                result = 'unconfirmed'
        elif (not _equal(inventory_before, inventory_after)
              or not _equal(pre, post) and opcode == 0x6e
              or opcode in (0x53, 0x8e, 0x8f, 0x91, 0xa4)
              or not _equal(source, self._source)):
            result = 'conflict'
        if result not in ('unconfirmed', 'conflict') and (
                source is None or source['generation'] != public['source_generation']
                or not _equal(source['projection']['origin'],
                              self._source['projection']['origin'])):
            result = 'conflict'
        public['status'] = result or 'pending'
        public['partial_observed'] = (
            any(public[key] for key in ('inventory_observed', 'equipment_observed', 'stats_observed'))
            and public['status'] != 'confirmed')
        self._public = public
        self._last, self._source, self._sequence = post, source, sequence
        self._inventory, self._gold = copy.deepcopy(inventory_after), gold_after
        return result

    def finish(self, status='unconfirmed'):
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid pet equipment finish status')
        if self._public['status'] == 'pending':
            self._public['status'] = status
            self._public['partial_observed'] = any(self._public[key] for key in
                ('inventory_observed', 'equipment_observed', 'stats_observed'))
        return self._public['status']
