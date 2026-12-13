"""One current pocket unequip: actual 85 -> BC -> 4C -> BC receipts.

The two BC packets are independent evidence even when their bytes match.
67 has no source auxiliary fields: actual returned fields are authoritative,
but their historical preservation is never claimed. No sender or retry.
The adapter owns complete entry/owner/profile admission and shared locks.
"""
import copy

from equipment import equipment_event
from gameplay import inventory_delta, inventory_entry
from owner_pet_session import _rows
from pet_equipment import unequip_request, parse_pet_equipment, parse_pocket_pet_stats
from pet_equipment_intent import _replay_pet, _SEQUENCE_CAP
from pet_equipment_profiles import compatible_slots, ordinary_source, profile, valid_duration
from pet_revive_intent import _equal, _integer, _request_id, _snapshot
from pet_revive_scroll import _inventory, _put
from shop import gold_update


_FLAGS = ('inventory_observed', 'stats_before_observed',
          'removal_observed', 'stats_after_observed')


class PetUnequipIntent:
    """Validate exact applied transitions atomically; retain only ordered proof.

    Every successfully projected packet must be observed. Old epoch/sequence
    is ignored before parsing; terminal results latch. Reconnect cannot ACK.
    """

    def __init__(self, request_id, pocket_slot, equipment_slot, lifecycle, *,
                 expected_pet, expected_bag_slot, inventory, gold, sequence,
                 entry_generation, profile_id):
        _request_id(request_id)
        payload = unequip_request(pocket_slot, equipment_slot)
        _integer(expected_bag_slot, 79, 'unequip expected bag slot')
        _integer(gold, 0xffffffff, 'unequip gold baseline')
        _integer(sequence, _SEQUENCE_CAP, 'unequip receive floor')
        _integer(entry_generation, _SEQUENCE_CAP, 'unequip entry generation')
        _inventory(inventory)
        first = next((slot for slot in range(80)
                      if str(slot) not in inventory['pocket']), None)
        if first is None or expected_bag_slot != first:
            raise ValueError('Pet unequip requires the current first free bag slot')
        initial = _snapshot(lifecycle)
        _integer(initial['epoch'], _SEQUENCE_CAP, 'unequip epoch')
        key = f'1:{pocket_slot}'
        source = initial['records'].get(key)
        if (source is None or initial['retired']
                or not _equal(_rows(initial['records']).get(key), expected_pet)):
            raise ValueError('Pet unequip source changed or unavailable')
        projection, view = source['projection'], source['projection']['view']
        opened = view['equipment_slots']
        _integer(opened, 3, 'pet unequip capacity')
        if (view['storage'] != 1 or view['slot'] != pocket_slot
                or type(view['variant']) is not int or view['variant'] != 0
                or projection['stats_current'] is not True or view['hp'] <= 0
                or equipment_slot >= opened):
            raise ValueError('Pet unequip requires a living complete pocket pet')
        for slot, (item, duration) in enumerate(zip(
                view['equipment_items'], view['equipment_durations'])):
            _integer(item, 0xffff, 'pet unequip item')
            _integer(duration, 0xffffffff, 'pet unequip duration')
            if ((item == 0) != (duration == 0)
                    or slot >= opened and item != 0):
                raise ValueError('Pet unequip has invalid or unverified equipment dependency')
        item = view['equipment_items'][equipment_slot]
        duration = view['equipment_durations'][equipment_slot]
        trusted = profile(item)
        if (trusted is None or type(profile_id) is not str
                or profile_id != trusted['configuration_profile']
                or not valid_duration(item, duration)
                or not compatible_slots(item, view['equipment_items'], view['equipment_durations'],
                                        removing=equipment_slot)):
            raise ValueError('Unverified pet unequip profile or dependency')
        if initial['last_sequence'] is None or sequence < initial['last_sequence']:
            raise ValueError('Pet unequip receive floor conflict')
        self._payload = payload
        self._public = copy.deepcopy(dict(
            kind='pet_equipment_unequip', request_id=request_id, epoch=initial['epoch'],
            entry_generation=entry_generation, pocket_slot=pocket_slot,
            equipment_slot=equipment_slot, source_generation=source['generation'],
            profile_id=profile_id, expected_pet=expected_pet,
            expected_bag_slot=expected_bag_slot, item=item, duration=duration,
            status='pending', inventory_observed=False, stats_before_observed=False,
            removal_observed=False, stats_after_observed=False, partial_observed=False,
            hidden_source_fields_verified=False,
            observations=dict(inventory=None, stats_before=None, removal=None,
                              stats_after=None, rejection=None)))
        self._key, self._source = key, source
        self._last, self._sequence, self._gold = initial, sequence, gold
        self._inventory = copy.deepcopy(inventory)

    @property
    def payload(self):
        return self._payload

    def public(self):
        return copy.deepcopy(self._public)

    def observe(self, body, before, after, epoch, sequence, *, inventory_before,
                inventory_after, gold_before, gold_after):
        _integer(epoch, _SEQUENCE_CAP, 'unequip epoch')
        _integer(sequence, _SEQUENCE_CAP, 'unequip receive sequence')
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
        elif opcode in (0x4e, 0x4c, 0x4b):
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
            if (slot != public['expected_bag_slot'] or body[2] != 1
                    or public['inventory_observed'] or item is None
                    or str(slot) in inventory_before['pocket']
                    or item['item'] != public['item'] or item['count'] != 1
                    or item['duration'] != public['duration']
                    or public['item'] == 3306 and not ordinary_source(item)):
                result = 'conflict'
            else:
                public['inventory_observed'] = True
                # The original badge accepts observed nonzero auxiliary values.
                proof['inventory'] = dict(sequence=sequence, item=copy.deepcopy(item))
        elif opcode == 0x4e:
            result = 'conflict'  # Equip/swap cannot supply an unequip receipt.
        elif opcode == 0x4c and event['storage'] == 1 and event['slot'] == public['pocket_slot']:
            if (not public['stats_before_observed'] or public['removal_observed']
                    or event['equipment_slot'] != public['equipment_slot']
                    or event['reason'] != 0):
                result = 'conflict'
            else:
                public['removal_observed'] = True
                proof['removal'] = dict(sequence=sequence, storage=event['storage'],
                    slot=event['slot'], equipment_slot=event['equipment_slot'], reason=event['reason'])
        elif opcode == 0xbc and event is not None and event['pocket_slot'] == public['pocket_slot']:
            if not public['inventory_observed'] or public['stats_after_observed']:
                result = 'conflict'
            elif not public['stats_before_observed']:
                public['stats_before_observed'] = True
                proof['stats_before'] = dict(sequence=sequence, stats=list(event['stats']), synergy=event['synergy'])
            elif public['removal_observed']:
                public['stats_after_observed'] = True
                proof['stats_after'] = dict(sequence=sequence, stats=list(event['stats']), synergy=event['synergy'])
                result = 'confirmed'
            else:
                result = 'conflict'
        elif opcode == 0x4b:
            if any(public[key] for key in _FLAGS):
                result = 'conflict'
            elif event['kind'] == 2 and event['code'] in (2, 255):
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
            any(public[key] for key in _FLAGS)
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
                _FLAGS)
        return self._public['status']
