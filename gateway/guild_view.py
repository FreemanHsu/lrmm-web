"""Per-entry guild read model. No wire opcodes, timers, writes or rank guesses.

The adapter must supply a complete roster with opaque membership identities
and explicit grants. An entry badge, display name or party is insufficient.
"""
from dataclasses import dataclass
from collections import deque

MAX_SERIAL = (1 << 53) - 1
ACTIONS = frozenset(('invite', 'approve', 'remove', 'assign', 'transfer', 'leave', 'channel'))


def serial(value):
    return type(value) is int and 0 < value <= MAX_SERIAL


def label(value):
    return type(value) is str and value.isprintable() and bool(value.strip())


@dataclass(frozen=True)
class Member:
    key: int
    name: str
    leader: bool
    online: bool


@dataclass(frozen=True)
class Roster:
    guild: int
    name: str
    members: tuple
    grants: frozenset


@dataclass(frozen=True)
class Invitation:
    ticket: int
    recipient: int
    guild: int
    name: str
    inviter: str


class GuildView:
    def __init__(self, epoch, entry, owner, name):
        if not all(map(serial, (epoch, entry, owner))) or not label(name):
            raise ValueError('公会会话身份不完整')
        self.epoch, self.entry, self.owner, self.name = epoch, entry, owner, name
        self.revision = self.sequence = 0
        self.closed = False
        self._clear('unknown')

    def _clear(self, mode):
        self.mode, self.roster, self.invitation = mode, None, None
        self.messages = deque(maxlen=32)

    def close(self):
        self.closed = True
        self._clear('unknown')

    def _valid(self, roster):
        if (type(roster) is not Roster or not serial(roster.guild) or not label(roster.name)
                or type(roster.grants) is not frozenset or not roster.grants <= ACTIONS
                or type(roster.members) is not tuple or not roster.members):
            return False
        keys, names = set(), set()
        leaders = 0
        for m in roster.members:
            if (type(m) is not Member or not serial(m.key) or not label(m.name)
                    or type(m.leader) is not bool or type(m.online) is not bool
                    or m.key in keys or m.name in names):
                return False
            if m.key == self.owner:
                if m.name != self.name or not m.online:
                    return False
                if ('transfer' in roster.grants and not m.leader
                        or 'leave' in roster.grants and m.leader):
                    return False
            keys.add(m.key)
            names.add(m.name)
            leaders += int(m.leader)
        return self.owner in keys and leaders == 1

    def replace(self, scope, revision, *, roster=None, invitation=None):
        """Apply one authoritative full image. None/None is explicit nonmembership."""
        if (self.closed or type(scope) is not tuple or not all(map(serial, scope))
                or scope != (self.epoch, self.entry, self.owner)):
            return False
        if not serial(revision):
            self.close()
            return False
        if revision < self.revision:
            return False
        if roster is not None:
            valid = invitation is None and self._valid(roster)
            mode = 'member'
        elif invitation is not None:
            valid = (type(invitation) is Invitation and serial(invitation.ticket)
                     and serial(invitation.recipient) and invitation.recipient == self.owner
                     and serial(invitation.guild) and label(invitation.name)
                     and label(invitation.inviter) and invitation.inviter != self.name)
            mode = 'invited'
        else:
            valid, mode = True, 'outside'
        if revision == self.revision:
            if not valid or (self.mode, self.roster, self.invitation) != (mode, roster, invitation):
                self._clear('unknown')
            return False
        self.revision = revision
        self.sequence = 0
        self._clear(mode if valid else 'unknown')
        if valid:
            self.roster, self.invitation = roster, invitation
        return valid

    def binding(self):
        return self.epoch, self.entry, self.owner, self.revision

    def permits(self, binding, action):
        return (self.roster is not None and type(binding) is tuple and all(map(serial, binding))
                and binding == self.binding() and type(action) is str and action in self.roster.grants)

    def matches_invitation(self, binding, ticket):
        return (self.invitation is not None and type(binding) is tuple and all(map(serial, binding))
                and binding == self.binding() and serial(ticket) and ticket == self.invitation.ticket)

    def receive(self, binding, guild, sender, sequence, text):
        if (not self.permits(binding, 'channel') or not serial(guild) or guild != self.roster.guild
                or not serial(sequence) or sequence <= self.sequence or not serial(sender)
                or not label(text)):
            return False
        for member in self.roster.members:
            if member.key == sender and member.online:
                self.sequence = sequence
                self.messages.append((member.name, text))
                return True
        return False

    def public(self):
        """A detached projection for this owner only, without internal identifiers."""
        view = dict(epoch=self.epoch, entry_generation=self.entry, revision=self.revision,
                    owner=self.name, mode=self.mode)
        if self.invitation:
            view.update(name=self.invitation.name, inviter=self.invitation.inviter)
        if self.roster:
            view.update(name=self.roster.name,
                        members=[dict(name=m.name, leader=m.leader, online=m.online)
                                 for m in self.roster.members],
                        channel='channel' in self.roster.grants, sequence=self.sequence,
                        messages=[dict(sender=s, text=t) for s, t in self.messages])
        return view
