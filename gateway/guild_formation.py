"""Read-only correlation of one isolated guild formation. No wire adapter.

The inputs are private, normalized observations from independent connections,
never browser claims. The caller supplies fresh account/role aliases and
correlates the proposal, authenticated replies and result with the same attempt.
No verdict authorizes a write, replay or refund.
"""
from dataclasses import dataclass

from guild_view import GuildView, Roster, label, serial


@dataclass(frozen=True)
class Founder:
    account: int
    actor: int
    name: str
    epoch: int
    entry: int
    level: int
    gold: int
    outside: bool

    def identity(self):
        return self.account, self.actor, self.name


@dataclass(frozen=True)
class Quote:
    attempt: int
    name: str
    fee: int
    # The first row is the initiating leader. Order does not convey consent.
    founders: tuple


@dataclass(frozen=True)
class Reply:
    attempt: int
    actor: int
    epoch: int
    entry: int
    agreed: bool


@dataclass(frozen=True)
class Result:
    attempt: int
    created: bool
    guild: int


@dataclass(frozen=True)
class Observation:
    player: Founder
    roster: Roster | None


def _valid(player):
    return (type(player) is Founder and label(player.name)
            and all(map(serial, (player.account, player.actor, player.epoch, player.entry)))
            and serial(player.level) and player.level <= 65535 and type(player.outside) is bool
            and type(player.gold) is int and 0 <= player.gold <= 0xffffffff)


def _participants(quote):
    if (type(quote) is not Quote or not serial(quote.attempt) or not label(quote.name)
            or type(quote.fee) is not int or quote.fee != 1_000_000
            or type(quote.founders) is not tuple or len(quote.founders) != 4):
        raise ValueError('建会报价或人数待核对')
    group = quote.founders
    if (not all(_valid(p) and p.outside and p.level >= 20 for p in group)
            or group[0].level < 30 or group[0].gold < quote.fee
            or any(len(set(column)) != 4 for column in zip(*(p.identity() for p in group)))):
        raise ValueError('发起身份、会籍、等级或余额待核对')
    return {p.actor:p for p in group}


def _image(rows, participants, quote, result, *, relog):
    """Require four separately observed views. Online presence may differ."""
    if type(rows) is not tuple or len(rows) != 4:
        return False
    seen = set()
    leader = quote.founders[0].actor
    expected = {(p.actor, p.name, p.actor == leader) for p in participants.values()}
    for row in rows:
        if type(row) is not Observation or not _valid(row.player):
            return False
        p = row.player
        before = participants.get(p.actor)
        if (not before or before.identity() != p.identity() or p.actor in seen
                or p.level != before.level or p.outside == result.created):
            return False
        if relog:
            if p.epoch <= before.epoch:
                return False
        elif (p.epoch, p.entry) != (before.epoch, before.entry):
            return False
        seen.add(p.actor)
        debit = quote.fee if result.created and p.actor == leader else 0
        if p.gold != before.gold - debit:
            return False
        if not result.created:
            if row.roster is not None:
                return False
            continue
        view = GuildView(p.epoch, p.entry, p.actor, p.name)
        roster = row.roster
        if (type(roster) is not Roster or not view.replace(view.binding()[:3], 1, roster=roster)
                or roster.guild != result.guild or roster.name != quote.name
                or {(m.key, m.name, m.leader) for m in roster.members} != expected):
            return False
    return True


def review(quote, replies, result=None, *, settled=(), relogged=()):
    """Report matches only for a witnessed result plus both independent images.

    The four-member outcome and quoted fee are the specific scenario being
    checked. Divergence needs review, never compensation based on this model.
    """
    participants = _participants(quote)
    votes = {}
    leader = quote.founders[0].actor
    if type(replies) is not tuple:
        return 'unconfirmed'
    for vote in replies:
        if (type(vote) is not Reply or type(vote.agreed) is not bool
                or not all(map(serial, (vote.attempt, vote.actor, vote.epoch, vote.entry)))
                or vote.attempt != quote.attempt or vote.actor == leader):
            return 'unconfirmed'
        voter = participants.get(vote.actor)
        if (not voter or (vote.epoch, vote.entry) != (voter.epoch, voter.entry)
                or vote.actor in votes and votes[vote.actor] != vote.agreed):
            return 'unconfirmed'
        votes[vote.actor] = vote.agreed
    if (type(result) is not Result or not serial(result.attempt) or result.attempt != quote.attempt
            or type(result.created) is not bool or type(result.guild) is not int):
        return 'unconfirmed'
    if result.created:
        if len(votes) != 3 or not all(votes.values()) or not 1 <= result.guild <= 65535:
            return 'unconfirmed'
    elif result.guild or False not in votes.values():
        # A generic error is not evidence of a promoter declining.
        return 'unconfirmed'
    if not (_image(settled, participants, quote, result, relog=False)
            and _image(relogged, participants, quote, result, relog=True)):
        return 'unconfirmed'
    return 'creation_observed' if result.created else 'decline_observed'
