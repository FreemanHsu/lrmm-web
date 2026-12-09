"""Pure, read-only type4 service session; no fee, payment or pet mutation.

The adapter owns epoch/client/world/zone, visible type4 policy, distance,
shared operation locks and receive attribution. A four-byte 9C alone never
identifies a service type. See T219/T224; this module does not open an API.
"""
from copy import deepcopy
import re

from pet_revive import parse_revive_service


def _request_id(value):
    if type(value) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value) is None:
        raise ValueError('Invalid revive service request ID')


def _integer(value, minimum, maximum, field):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f'Invalid revive service {field}')


class PetReviveService:
    """One pending read; local close cannot release an outstanding reply.

    Only the adapter may decide that an input belongs to this service. After
    expire, this instance remains uncertain until replaced by a fresh entry;
    there is no retry/reset method. Receipts are bounded and deep-copied.
    """

    def __init__(self):
        self.pending = None
        self.service = None
        self.requests = {}
        self.revision = 0
        self.uncertain = False

    def request(self, request_id, npc, resource):
        _request_id(request_id)
        _integer(npc, 0, 63, 'NPC index')
        _integer(resource, 1, 65535, 'NPC resource')
        intent = dict(request_id=request_id, npc=npc, resource=resource, mode=0)
        previous = self.requests.get(request_id)
        if previous is not None:
            if any(previous[key] != value for key, value in intent.items()):
                raise ValueError('Revive service request ID reused with different intent')
            return deepcopy(previous), False
        if self.pending is not None or self.uncertain:
            raise ValueError('Revive service has an unresolved request')
        if len(self.requests) >= 256:
            raise ValueError('Revive service request limit reached')
        result = {**intent, 'status': 'pending'}
        self.service = None
        self.pending = {**result, 'closed': False}
        self.requests[request_id] = deepcopy(result)
        return deepcopy(result), True

    def receive(self, body, current_resource):
        """Validate full raw 9C before mutating; identity mismatch keeps lock.

        A no-pending valid packet is ignored. Invalid current input raises;
        callers must discard old contexts *before* invoking this method.
        """
        parsed = parse_revive_service(body)
        pending = self.pending
        if (pending is None or pending['npc'] != parsed['npc']
                or type(current_resource) is not int
                or pending['resource'] != current_resource):
            return None
        self.revision += 1
        self.service = None if pending['closed'] else {
            'service': 'pet_revive', **parsed, 'resource': pending['resource'],
            'request_id': pending['request_id'], 'revision': self.revision,
        }
        result = {**self.requests[pending['request_id']],
                  'status': 'closed' if pending['closed'] else 'received'}
        self.requests[pending['request_id']] = result
        self.pending = None
        return deepcopy(result)

    def close(self):
        """Local visibility only, before or after reply; never an on-wire cancel."""
        self.service = None
        self.revision += 1
        if self.pending is not None:
            self.pending['closed'] = True

    def expire(self, request_id):
        """Latch matching unresolved request, preserving its no-resend receipt."""
        _request_id(request_id)
        if self.pending is None or self.pending['request_id'] != request_id:
            return None
        result = {**self.requests[request_id], 'status': 'unconfirmed'}
        self.requests[request_id] = result
        self.pending = None
        self.service = None
        self.uncertain = True
        return deepcopy(result)

    def view(self):
        return deepcopy(dict(service=self.service, pending=self.pending,
                             uncertain=self.uncertain))
