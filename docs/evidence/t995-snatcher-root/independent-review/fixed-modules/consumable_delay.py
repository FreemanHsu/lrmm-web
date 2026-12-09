"""T847 pure, conservative same-item client delay gate.

This is not an economic receipt, server rejection, or asset lock. The caller
owns identity/epoch lifetime, startup waiting, trusted delay selection, and
serialization with the write guard. Reserve only in that guard; after send
returns, record again to conservatively extend the same ID. Never roll back a
reservation merely because a send may have written before failing.

Expiry follows elapsed > delay; capacity is 20 distinct IDs. Pruning expired
IDs here is a conservative local policy, not an emulation of the original
multi-entry compression or Windows UI frame scheduling. No reset API is exposed.
"""
from fractions import Fraction
import math
import time


class ConsumableDelayGate:
    CAPACITY = 20
    MAX_DELAY_MS = 966

    def __init__(self, clock_ms=None):
        if clock_ms is not None and not callable(clock_ms):
            raise ValueError('Expected a monotonic millisecond clock')
        self._clock_ms = clock_ms if clock_ms is not None else self._monotonic_ms
        self._last_ms = None
        self._entries = {}

    @staticmethod
    def _monotonic_ms():
        return time.monotonic_ns() // 1_000_000

    @staticmethod
    def _validate_item(item):
        if type(item) is not int or not 1 <= item <= 65535:
            raise ValueError('Expected an unsigned nonzero item ID')

    def _now(self):
        value = self._clock_ms()
        if (type(value) not in (int, float) or value < 0
                or (type(value) is float and not math.isfinite(value))):
            raise ValueError('Clock must return finite nonnegative milliseconds')
        # Exact arithmetic also prevents large finite float timestamps from
        # rounding a small delay away. Production's clock returns integer ms.
        now = Fraction(value)
        if self._last_ms is not None and now < self._last_ms:
            raise ValueError('Monotonic clock moved backwards')
        self._last_ms = now
        self._entries = {item: entry for item, entry in self._entries.items()
                         if now - entry[0] <= entry[1]}
        return now

    @staticmethod
    def _remaining(entry, now):
        # A strict boundary still requires one whole millisecond when equal.
        return max(0, math.floor(entry[1] - (now - entry[0])) + 1)

    def allows(self, item):
        """Whether this ID is absent and there is room; no reservation is made."""
        self._validate_item(item)
        self._now()
        return item not in self._entries and len(self._entries) < self.CAPACITY

    def remaining_ms(self, item):
        """This ID's own wait (zero if absent), independent of capacity wait."""
        self._validate_item(item)
        now = self._now()
        entry = self._entries.get(item)
        return 0 if entry is None else self._remaining(entry, now)

    def record(self, item, delay_ms):
        """Reserve/extend an ID; caller supplies only a trusted profile delay.

        Existing IDs do not consume another slot or shorten their prior wait.
        Full capacity rejects a new ID without discarding a live reservation.
        This method deliberately has no inventory, quantity, HP, MP or ACK input.
        """
        self._validate_item(item)
        if type(delay_ms) is not int or not 0 <= delay_ms <= self.MAX_DELAY_MS:
            raise ValueError('Expected an integer client delay in 0..966 ms')
        now = self._now()
        entry = self._entries.get(item)
        if entry is None and len(self._entries) >= self.CAPACITY:
            raise ValueError('Client item delay capacity exhausted')
        if entry is None or delay_ms >= entry[1] - (now - entry[0]):
            self._entries[item] = (now, delay_ms)

    def snapshot(self):
        """Return isolated JSON-ready waits; owner/epoch/startup are caller-owned.

        capacity_remaining_ms is the earliest release only when all 20 slots
        are occupied; it is zero otherwise. Item keys are decimal strings.
        """
        now = self._now()
        remaining = {str(item): self._remaining(self._entries[item], now)
                     for item in sorted(self._entries)}
        return {'remaining_ms': remaining,
                'capacity_remaining_ms': (min(remaining.values())
                                          if len(remaining) == self.CAPACITY else 0)}
