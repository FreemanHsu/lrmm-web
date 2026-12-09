"""One ordinary 8593 use: consumption and normal entry are separate evidence.

No IO or optimistic world mutations. The adapter alone may attribute a ready
entry to the original client's B0 handoff, never to a reconnect or new login.
"""
from copy import deepcopy
import re

from return_scroll_profiles import FIELDS, ordinary_return_scroll

SAFE_INTEGER = 2**53 - 1


def integer(value, low=0, high=SAFE_INTEGER):
    return type(value) is int and low <= value <= high


def valid_cell(value):
    return (type(value) is list and len(value) == 2
            and all(integer(v, 0, 255) for v in value))


def map_id(value):
    return type(value) is str and re.fullmatch(r'[0-9]{3}', value) is not None


def valid_request_id(value):
    return type(value) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value) is not None


def validate_record(record, source):
    if record is None:
        return
    limits = {'slot': 79, 'item': 65535, 'count': 65535, 'option': 255,
              'option_level': 255, 'duration': 2**32-1,
              'synergy': 255, 'synergy_level': 255}
    if (type(record) is not dict or set(record) != FIELDS
            or any(not integer(record[k], 0, limit) for k, limit in limits.items())
            or record['slot'] != source):
        raise ValueError('Invalid return-scroll source observation')


class ReturnScrollUse:
    def __init__(self, request_id, epoch, source_slot, item, character, from_map, from_cell):
        profile = ordinary_return_scroll(item, source_slot)
        if (not valid_request_id(request_id) or not integer(epoch)
                or profile is None or type(character) is not str or not character
                or not map_id(from_map) or not valid_cell(from_cell)):
            raise ValueError('Invalid ordinary return-scroll intent')
        after = deepcopy(item) if item['count'] > 1 else None
        if after is not None:
            after['count'] -= 1
        self._view = {'kind': 'use_return_scroll', 'request_id': request_id,
            'epoch': epoch, 'source_slot': source_slot, 'item': deepcopy(item),
            'profile_id': profile['profile_id'], 'status': 'pending',
            'character': character, 'from': {'map': from_map, 'cell': deepcopy(from_cell)},
            'expected_after': {'source': after},
            'observed': {'source85': False, 'transition': False, 'entry_inventory': False},
            'to': None, 'consumption_evidence': None}

    @property
    def status(self):
        return self._view['status']

    @property
    def source(self):
        return self._view['source_slot']

    def public(self):
        return deepcopy(self._view)

    def _evidence(self):
        seen = self._view['observed']
        self._view['consumption_evidence'] = (
            'source85_and_entry_inventory' if seen['source85'] and seen['entry_inventory']
            else 'source85' if seen['source85']
            else 'normal_entry_inventory' if seen['entry_inventory'] else None)

    def observe_source(self, record):
        validate_record(record, self.source)
        if self.status not in ('pending', 'transitioning'):
            return self.status
        if record != self._view['expected_after']['source']:
            return self.finish('conflict')
        self._view['observed']['source85'] = True
        self._evidence()
        return self.status

    def transition(self):
        if self.status in ('pending', 'transitioning'):
            self._view['observed']['transition'] = True
            self._view['status'] = 'transitioning'
        return self.status

    def ready(self, epoch, map, cell, record):
        if not integer(epoch) or not map_id(map) or not valid_cell(cell):
            raise ValueError('Invalid return-scroll entry observation')
        validate_record(record, self.source)
        if self.status not in ('pending', 'transitioning'):
            return self.status
        if not self._view['observed']['transition']:
            return self.finish('unconfirmed')
        self._view['to'] = {'epoch': epoch, 'map': map, 'cell': deepcopy(cell)}
        if record != self._view['expected_after']['source']:
            return self.finish('conflict')
        self._view['observed']['entry_inventory'] = True
        self._evidence()
        self._view['status'] = 'confirmed'
        return self.status

    def finish(self, status):
        if type(status) is not str or status not in ('unconfirmed', 'conflict'):
            raise ValueError('Only unresolved outcomes may be forced')
        if self.status in ('pending', 'transitioning'):
            self._view['status'] = status
        return self.status
