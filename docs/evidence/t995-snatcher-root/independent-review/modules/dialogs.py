"""Pure single-session NPC dialog state; transport and policy stay with callers.

An A7 reply means only ``received``, not that a business operation succeeded.
After an unconfirmed request, callers must rebuild the session in a new epoch.
"""
from copy import deepcopy
import re

from npc import npc_request


class DialogSession:
    """Serialize local intents without inventing an on-wire transaction ID."""

    def __init__(self):
        self.pending = None
        self.dialog = None
        self.requests = {}
        self.revision = 0
        self.uncertain = False

    def request(self, request_id, npc, resource, choice=1, revision=None):
        """Record an approved intent and return (isolated result, should_send).

        The caller checks the NPC/branch policy before calling, and owns the
        connection epoch, visibility, resource identity, and transport lock.
        """
        if not isinstance(request_id, str) or not re.fullmatch(
                r'[A-Za-z0-9_-]{1,80}', request_id):
            raise ValueError('Invalid NPC request ID')
        npc_request(npc, choice)
        if type(resource) is not int or not 1 <= resource <= 65535:
            raise ValueError('Invalid NPC resource')
        if revision is not None and (type(revision) is not int or revision < 0):
            raise ValueError('Invalid NPC dialog revision')

        intent = {'request_id': request_id, 'npc': npc, 'resource': resource,
                  'choice': choice, 'requested_revision': revision}
        previous = self.requests.get(request_id)
        if previous is not None:
            if any(previous[key] != value for key, value in intent.items()):
                raise ValueError('NPC request ID reused with different intent')
            return deepcopy(previous), False
        if self.pending is not None or self.uncertain:
            raise ValueError('NPC session has an unresolved request')
        if len(self.requests) >= 256:
            raise ValueError('NPC session request limit reached')

        if revision is None:
            if choice != 1:
                raise ValueError('Initial NPC contact requires choice one')
        elif (self.dialog is None or self.dialog['npc'] != npc
              or self.dialog['resource'] != resource
              or self.dialog['revision'] != revision
              or sum(option['id'] == choice for option in self.dialog['options']) != 1):
            raise ValueError('NPC choice does not match the current dialog')

        result = {**intent, 'status': 'pending'}
        self.dialog = None
        self.pending = {**result, 'closed': False}
        self.requests[request_id] = deepcopy(result)
        return deepcopy(result), True

    def receive(self, parsed, current_resource):
        """Accept an already parsed reply only for the current pending identity."""
        if (self.pending is None or parsed['npc'] != self.pending['npc']
                or type(current_resource) is not int
                or current_resource != self.pending['resource']):
            return None
        pending = self.pending
        self.revision += 1
        self.dialog = None if pending['closed'] else {
            **deepcopy(parsed), 'resource': pending['resource'],
            'revision': self.revision, 'request_id': pending['request_id'],
        }
        result = deepcopy(self.requests[pending['request_id']])
        result['status'] = 'closed' if pending['closed'] else 'received'
        self.requests[pending['request_id']] = result
        self.pending = None
        return deepcopy(result)

    def close(self):
        """Hide the local dialog while retaining any outstanding reply lock."""
        self.dialog = None
        self.revision += 1
        if self.pending is not None:
            self.pending['closed'] = True

    def expire(self, request_id):
        """Mark only the matching pending intent unconfirmed; never retry it."""
        if self.pending is None or self.pending['request_id'] != request_id:
            return None
        result = deepcopy(self.requests[request_id])
        result['status'] = 'unconfirmed'
        self.requests[request_id] = result
        self.pending = None
        self.dialog = None
        self.uncertain = True
        return deepcopy(result)

    def view(self):
        """Return isolated UI state without exposing the request history."""
        return deepcopy({'dialog': self.dialog, 'pending': self.pending,
                         'uncertain': self.uncertain})
