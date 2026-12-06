"""Pure mode-zero shop catalog state, with no transport or economic effects.

A received catalog is data, never proof of a purchase. Callers own epoch,
client/world identity, visible NPC identity, range, policy and shared locks.
An uncertain request requires a fresh session; it must never be resent.
"""
from copy import deepcopy
import re


def _request_id(value):
    if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value):
        raise ValueError('Invalid shop catalog request ID')


def _integer(value, minimum, maximum, field):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f'Invalid shop catalog {field}')


def _catalog(parsed):
    """Require precisely the data shape produced by shop.shop_catalog."""
    if type(parsed) is not dict or set(parsed) != {'npc', 'mode', 'tax_ratio', 'items'}:
        raise ValueError('Invalid shop catalog fields')
    _integer(parsed['npc'], 0, 63, 'NPC index')
    _integer(parsed['mode'], 0, 0, 'mode')
    _integer(parsed['tax_ratio'], 0, 255, 'tax ratio')
    items = parsed['items']
    if type(items) is not list or len(items) > 100:
        raise ValueError('Invalid shop catalog items')
    for slot, item in enumerate(items):
        if type(item) is not dict or set(item) != {'slot', 'kind', 'resource', 'base_price'}:
            raise ValueError('Invalid shop catalog item fields')
        _integer(item['slot'], slot, slot, 'slot')
        _integer(item['kind'], 0, 255, 'kind')
        _integer(item['resource'], 0, 0xffffffff, 'item resource')
        _integer(item['base_price'], 0, 0xffffffff, 'base price')


class ShopCatalogSession:
    """Serialize explicitly approved catalog reads without an on-wire ID."""

    def __init__(self):
        self.pending = None
        self.catalog = None
        self.requests = {}
        self.revision = 0
        self.uncertain = False

    def request(self, request_id, npc, resource):
        """Return (isolated current result, should_send), always for mode zero."""
        _request_id(request_id)
        _integer(npc, 0, 63, 'NPC index')
        _integer(resource, 1, 65535, 'NPC resource')
        intent = {'request_id': request_id, 'npc': npc, 'resource': resource, 'mode': 0}
        previous = self.requests.get(request_id)
        if previous is not None:
            if any(previous[key] != value for key, value in intent.items()):
                raise ValueError('Shop catalog request ID reused with different intent')
            return deepcopy(previous), False
        if self.pending is not None or self.uncertain:
            raise ValueError('Shop catalog session has an unresolved request')
        if len(self.requests) >= 256:
            raise ValueError('Shop catalog session request limit reached')
        result = {**intent, 'status': 'pending'}
        self.catalog = None
        self.pending = {**result, 'closed': False}
        self.requests[request_id] = deepcopy(result)
        return deepcopy(result), True

    def receive(self, parsed, current_resource):
        """Accept a validated reply only for the still-pending NPC identity.

        Invalid parsed data raises before state changes. Missing or different
        current resource identity is ignored without releasing the pending lock.
        """
        _catalog(parsed)
        if (self.pending is None or parsed['npc'] != self.pending['npc']
                or type(current_resource) is not int
                or current_resource != self.pending['resource']):
            return None
        pending = self.pending
        self.revision += 1
        self.catalog = None if pending['closed'] else {
            **deepcopy(parsed), 'resource': pending['resource'],
            'revision': self.revision, 'request_id': pending['request_id'],
        }
        result = deepcopy(self.requests[pending['request_id']])
        result['status'] = 'closed' if pending['closed'] else 'received'
        self.requests[pending['request_id']] = result
        self.pending = None
        return deepcopy(result)

    def close(self):
        """Hide the catalog locally; an outstanding request keeps its lock."""
        self.catalog = None
        self.revision += 1
        if self.pending is not None:
            self.pending['closed'] = True

    def expire(self, request_id):
        """Latch only the matching pending read as unconfirmed, never retry."""
        _request_id(request_id)
        if self.pending is None or self.pending['request_id'] != request_id:
            return None
        result = deepcopy(self.requests[request_id])
        result['status'] = 'unconfirmed'
        self.requests[request_id] = result
        self.pending = None
        self.catalog = None
        self.uncertain = True
        return deepcopy(result)

    def view(self):
        """Return isolated current UI state without request history."""
        return deepcopy({'catalog': self.catalog, 'pending': self.pending,
                         'uncertain': self.uncertain})
