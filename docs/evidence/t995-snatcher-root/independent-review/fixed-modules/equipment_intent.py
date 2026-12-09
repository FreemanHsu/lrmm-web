"""Pure ordinary equipment asset receipts, without transport or permissions.

T035/T385: a nonstacking count-one item moves through pocket 85 followed by
own 8A/8B. The adapter must verify the trusted item profile, level/type/slot
rules, complete snapshots, connection/entry ownership and shared asset lock.
No optimistic mutation, retry, rollback or character/pet/save completion is
provided here. Assets are confirmed only within the continuous receive window.
"""
import copy

from equipment import equip_request, equipment_event, unequip_request
from gameplay import inventory_delta, inventory_entry
from pet_revive_intent import _equal, _integer, _request_id
from pet_revive_scroll import _inventory, _put


_SEQUENCE_CAP = 2 ** 53 - 1


class EquipmentIntent:
    """Bind actual complete inventory transitions to two ordered receipts.

    Feed every applied inventory event, and unchanged owner inventory for
    other packets. Remote equipment is parsed but cannot update owner assets
    or supply proof. Stale epochs/sequences are ignored before packet parsing.
    Malformed packets or fabricated before/after transitions raise atomically;
    the adapter must recover without resending. Well-formed unexpected asset
    transitions conflict. Terminal results latch and never consume more proof.
    """

    def __init__(self, kind, request_id, epoch, *, actor, pocket_slot=None,
                 equipment_slot, inventory, sequence):
        if type(kind) is not str or kind not in ('equip', 'unequip'):
            raise ValueError('Invalid equipment intent kind')
        _request_id(request_id)
        _integer(epoch, _SEQUENCE_CAP, 'equipment epoch')
        _integer(sequence, _SEQUENCE_CAP, 'equipment receive floor')
        _integer(actor, 65535, 'equipment actor')
        _integer(equipment_slot, 10, 'ordinary equipment slot')
        if equipment_slot == 0:
            raise ValueError('Ordinary equipment requires slot 1..10')
        _inventory(inventory)
        equipment_key = str(equipment_slot)
        if kind == 'equip':
            payload = equip_request(pocket_slot, equipment_slot)
            item = inventory['pocket'].get(str(pocket_slot))
            if equipment_key in inventory['equipment']:
                raise ValueError('Equipment target must be empty')
        else:
            if pocket_slot is not None:
                raise ValueError('Unequip pocket destination belongs to server')
            payload = unequip_request(equipment_slot)
            item = inventory['equipment'].get(equipment_key)
            pocket_slot = next((slot for slot in range(80)
                                if str(slot) not in inventory['pocket']), None)
            if pocket_slot is None:
                raise ValueError('Unequip requires an empty pocket slot')
        if (item is None or item['item'] == 0 or item['count'] != 1
                or item['duration'] != 0):
            raise ValueError('Equipment requires one complete non-timed item')

        self._payload = payload
        self._public = dict(kind=kind, request_id=request_id, epoch=epoch,
                            actor=actor, pocket_slot=pocket_slot,
                            equipment_slot=equipment_slot, item=copy.deepcopy(item))
        self._inventory = copy.deepcopy(inventory)
        self._partial = copy.deepcopy(inventory)
        if kind == 'equip':
            del self._partial['pocket'][str(pocket_slot)]
        else:
            self._partial['pocket'][str(pocket_slot)] = dict(item, slot=pocket_slot)
        self._expected = copy.deepcopy(self._partial)
        if kind == 'equip':
            self._expected['equipment'][equipment_key] = dict(item, slot=equipment_slot)
        else:
            del self._expected['equipment'][equipment_key]
        self._sequence = sequence
        self._inventory_observed = self._equipment_observed = False
        self._stats_observed = False
        self._state = 'pending'

    @property
    def payload(self):
        return self._payload

    def public(self):
        """stats_observed is receipt-only, not an attribution/completion claim."""
        return copy.deepcopy(dict(self._public, status=self._state,
                                  inventory_observed=self._inventory_observed,
                                  equipment_observed=self._equipment_observed,
                                  assets_confirmed=self._state == 'assets_confirmed',
                                  stats_observed=self._stats_observed))

    def observe(self, body, epoch, sequence, *, inventory_before, inventory_after):
        if self._state != 'pending':
            return self._state
        _integer(epoch, _SEQUENCE_CAP, 'equipment epoch')
        _integer(sequence, _SEQUENCE_CAP, 'equipment receive sequence')
        if epoch != self._public['epoch'] or sequence <= self._sequence:
            return None
        _inventory(inventory_before)
        _inventory(inventory_after)
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise ValueError('Invalid equipment observation packet')
        body = bytes(body)
        opcode, slot, event = body[0], None, None
        replay = copy.deepcopy(inventory_before)
        if opcode == 0x85:
            slot, item = inventory_delta(body)
            _put(replay, 'pocket', slot, item)
        elif opcode == 0x68:
            replay = inventory_entry(body)
        elif opcode in (0x8a, 0x8b):
            event = equipment_event(body)
            if event['actor'] == self._public['actor']:
                _put(replay, 'equipment', event['slot'], event['item'])
        elif opcode == 0xbc:
            if len(body) < 2 or (body[1] == 3 and len(body) != 33):
                raise ValueError('Invalid equipment player stats observation')
        if not _equal(replay, inventory_after):
            raise ValueError('Equipment packet does not match inventory transition')

        result = None
        inventory_observed = self._inventory_observed
        equipment_observed = self._equipment_observed
        if not _equal(inventory_before, self._inventory):
            result = 'conflict'
        elif opcode == 0x68:
            result = 'unconfirmed'  # Complete state is never a transaction ACK.
        elif opcode == 0x85:
            expected_mode = 0 if self._public['kind'] == 'equip' else 1
            if slot != self._public['pocket_slot'] or body[2] == 2:
                result = 'conflict'
            elif (body[2] == expected_mode and not inventory_observed
                  and _equal(inventory_after, self._partial)
                  and not _equal(inventory_before, inventory_after)):
                inventory_observed = True
            elif not _equal(inventory_after, inventory_before):
                result = 'conflict'
            # Same-value or duplicate packets never create another receipt.
        elif event is not None and event['actor'] == self._public['actor']:
            expected_opcode = 0x8a if self._public['kind'] == 'equip' else 0x8b
            if (event['opcode'] == expected_opcode
                    and event['slot'] == self._public['equipment_slot']
                    and event['reason'] in (None, 0)
                    and inventory_observed
                    and _equal(inventory_before, self._partial)
                    and _equal(inventory_after, self._expected)):
                equipment_observed = True
                result = 'assets_confirmed'
            else:
                result = 'conflict'
        elif not _equal(inventory_after, inventory_before):
            result = 'conflict'

        # Commit only after parsing and full actual-transition validation.
        self._inventory = copy.deepcopy(inventory_after)
        self._sequence = sequence
        self._inventory_observed = inventory_observed
        self._equipment_observed = equipment_observed
        self._stats_observed |= opcode == 0xbc and body[1] == 3
        if result is not None:
            self._state = result
        return result

    def finish(self, status='unconfirmed'):
        """Close uncertainty/conflict; callers cannot manufacture success."""
        if self._state != 'pending':
            return self._state
        if status not in ('unconfirmed', 'conflict'):
            raise ValueError('Invalid equipment finish status')
        self._state = status
        return status

    def finish_unconfirmed(self):
        return self.finish('unconfirmed')
