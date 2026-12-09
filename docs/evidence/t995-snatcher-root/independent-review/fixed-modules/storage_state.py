"""Independent warehouse observations; summaries never imply complete records.

The session owns the unique F8 reader/pending request and passes validated codec
events. This model has no network, timers, inventory writes or economic ACKs.
"""
from copy import deepcopy
import re
from storage_pet import decode_storage_pet, matches_summary


class StorageState:
    def __init__(self, epoch, generation, npc_key, resource):
        if (any(type(v) is not int or not 0 <= v <= 2**53-1 for v in (epoch, generation))
                or type(npc_key) is not str or re.fullmatch(r'5:[0-9]+', npc_key) is None
                or not 0 <= int(npc_key[2:]) < 64
                or type(resource) is not int or not 0 <= resource <= 65535):
            raise ValueError('Invalid warehouse ownership')
        self.epoch, self.generation = epoch, generation
        self.npc_key, self.resource = npc_key, resource
        self.revision = 0
        self.complete = False
        self.catalog = None
        self.item_details = {}
        self.pet_details = {}
        self.invalid_reason = None

    def public(self):
        return deepcopy(dict(epoch=self.epoch, generation=self.generation,
            npc_key=self.npc_key, resource=self.resource, revision=self.revision,
            complete=self.complete, catalog=self.catalog,
            item_details=self.item_details, pet_details=self.pet_details,
            invalid_reason=self.invalid_reason))

    def invalidate(self, reason):
        if reason not in ('closed', 'disconnected', 'pet_update', 'pet_remove', 'unexpected_detail'):
            raise ValueError('Invalid warehouse invalidation')
        self.complete = False
        self.item_details = {}
        self.pet_details = {}
        self.invalid_reason = reason
        self.revision += 1

    def observe(self, event, *, epoch, generation, detail_revision=None):
        if (type(epoch) is not int or type(generation) is not int
                or epoch != self.epoch or generation != self.generation):
            return False
        if self.invalid_reason in ('closed', 'disconnected'):
            # Reopening requires a new session generation/object. A late list
            # from the old reader cannot silently revive the closed window.
            return False
        kind = event['kind']
        if kind == 'list':
            # A complete list is a new observation, even when its counts match.
            # Retaining old options/duration would invent a complete before-image.
            self.catalog = deepcopy({k: event[k] for k in
                ('unowned', 'pet_capacity', 'pets', 'item_capacity', 'items', 'stored_gold')})
            self.item_details = {}
            self.pet_details = {}
            self.complete = True
            self.invalid_reason = None
        elif kind in ('closed', 'pet_update', 'pet_remove'):
            # Pet warehouse lifecycle is a separate implementation unit. Never
            # silently keep a supposedly complete catalog after an unknown change.
            self.invalidate(kind)
            return True
        elif kind == 'gold_update':
            if not self.complete:
                return False
            # An absolute balance never opens a catalog or changes its assets.
            self.catalog['stored_gold'] = event['stored_gold']
        elif kind in ('item_detail', 'item_update', 'item_remove'):
            if not self.complete:
                return False
            slot = str(event['slot'])
            if kind == 'item_remove':
                self.catalog['items'].pop(slot, None)
                self.item_details.pop(slot, None)
            else:
                item = deepcopy(event['item'])
                summary = {k: item[k] for k in ('slot', 'item', 'count')}
                if kind == 'item_detail':
                    if type(detail_revision) is not int:
                        raise ValueError('Explicit detail read revision required')
                    if detail_revision != self.revision:
                        return False
                    if summary != self.catalog['items'].get(slot):
                        self.invalidate('unexpected_detail')
                        raise ValueError('Warehouse detail differs from current summary')
                else:
                    self.catalog['items'][slot] = summary
                self.item_details[slot] = item
        elif kind == 'pet_detail':
            if not self.complete:
                return False
            if type(detail_revision) is not int:
                raise ValueError('Explicit pet detail read revision required')
            if detail_revision != self.revision:
                return False
            record = decode_storage_pet(event['record_hex'], expected_storage=2,
                                        expected_slot=event['slot'])
            summary = self.catalog['pets'].get(str(event['slot']))
            if summary is None or not matches_summary(record, summary):
                self.invalidate('unexpected_detail')
                raise ValueError('Warehouse pet detail differs from current summary')
            self.pet_details[str(event['slot'])] = record
        elif kind in ('quote', 'purchase', 'item_refusal', 'pet_refusal'):
            # Session-level replies, never snapshot or transaction confirmation.
            return False
        else:
            raise ValueError('Unknown warehouse event')
        self.revision += 1
        return True

    def detailed_item(self, slot):
        if type(slot) is not int or not 0 <= slot < 60:
            raise ValueError('Invalid warehouse item slot')
        if not self.complete:
            return None
        return deepcopy(self.item_details.get(str(slot)))

    def detailed_pet(self, slot):
        if type(slot) is not int or not 0 <= slot < 60:
            raise ValueError('Invalid warehouse pet slot')
        if not self.complete:
            return None
        return deepcopy(self.pet_details.get(str(slot)))
