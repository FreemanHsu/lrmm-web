"""Offline only. Check the candidate 1707 formation result against four private views.

The body has no proposal ID. The caller must have independently associated
each receipt with the sole outstanding attempt on that actor's connection.
Do not install this as an unsolicited roster handler or persist the raw tail.
"""
from dataclasses import dataclass, field

from guild_formation import Result, _participants, review
from guild_view import serial


@dataclass(frozen=True)
class Receipt:
    attempt: int
    actor: int
    epoch: int
    entry: int
    body: bytes = field(repr=False)


def _candidate(body, name, leader):
    # Only the observed static 12/10 founding roles. Never infer grants.
    if type(body) is not bytes or body[:2] != b'\xc8\x00':
        return None
    if body == b'\xc8\x00\x05':
        return 0  # Possible refusal. Still requires an explicit negative vote.
    if not 16 <= len(body) <= 27 or body[2] or body[5] != (12 if leader else 10):
        return None
    # The final two words and dword are private, not cost or invitation IDs.
    raw = body[6:-9]
    if body[-9] or b'\0' in raw:
        return None
    try:
        if raw.decode('gb18030') != name or raw != name.encode('gb18030'):
            return None
    except UnicodeError:
        return None
    return int.from_bytes(body[3:5], 'little') or None


def review_receipts(quote, replies, receipts, *, settled=(), relogged=()):
    """No result without four matching replies, membership, fees and relog."""
    participants = _participants(quote)
    if type(receipts) is not tuple:
        return 'unconfirmed'
    leader = quote.founders[0].actor
    seen = {}
    guild = None
    for row in receipts:
        if (type(row) is not Receipt or row.attempt != quote.attempt
                or not all(map(serial, (row.attempt, row.actor, row.epoch, row.entry)))):
            return 'unconfirmed'
        p = participants.get(row.actor)
        if not p or (row.epoch, row.entry) != (p.epoch, p.entry):
            return 'unconfirmed'
        value = _candidate(row.body, quote.name, row.actor == leader)
        if (value is None or guild is not None and value != guild
                or row.actor in seen and seen[row.actor] != row.body):
            return 'unconfirmed'
        seen[row.actor] = row.body
        guild = value
    if len(seen) != 4:
        return 'unconfirmed'
    return review(quote, replies, Result(quote.attempt, guild != 0, guild),
                  settled=settled, relogged=relogged)
