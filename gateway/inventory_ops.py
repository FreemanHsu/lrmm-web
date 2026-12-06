"""1707 pocket moves; transport and session ownership belong to the gateway.

Client 0x48bb9b -> 0x4910e9 writes 83, type=0, source, target, countLE16.
See docs/research/inventory-operations.md for static evidence and limitations.
"""
import copy
import struct


def move_request(source: int, target: int, count: int) -> bytes:
    """Encode a type-zero item move without coercing untrusted input."""
    if any(type(slot) is not int or not 0 <= slot < 80 for slot in (source, target)):
        raise ValueError('Invalid inventory slot')
    if source == target:
        raise ValueError('Source and target must differ')
    if type(count) is not int or not 1 <= count <= 65535:
        raise ValueError('Invalid inventory count')
    return struct.pack('<BBBBH', 0x83, 0, source, target, count)


class InventoryMove:
    """Compare authoritative updates with a full-stack move to an empty slot.

    The caller applies each server update first and supplies string-keyed pocket
    data, as returned by gameplay.inventory_entry. No world state is mutated.
    A result describes observed state, not a transaction ID echoed by the server.
    """
    _FIELDS = ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level')

    def __init__(self, request_id, source, target, item):
        move_request(source, target, item['count'])
        self.request_id = request_id
        self.source = source
        self.target = target
        self.observed = set()
        self._item = copy.deepcopy(item)

    def _matches(self, item):
        # The slot changes and server-owned duration may elapse during the move.
        return isinstance(item, dict) and all(
            field in item and field in self._item and item[field] == self._item[field]
            for field in self._FIELDS
        )

    def observe(self, pocket: dict, slot: int | None = None, full: bool = False) -> str | None:
        if full:
            self.observed.update((self.source, self.target))
        elif type(slot) is int and slot in (self.source, self.target):
            self.observed.add(slot)
        if not {self.source, self.target}.issubset(self.observed):
            return None
        source, target = pocket.get(str(self.source)), pocket.get(str(self.target))
        if source is None and self._matches(target):
            return 'confirmed'
        if target is None and self._matches(source):
            return 'rejected'
        return 'conflict'

    def public(self) -> dict:
        return copy.deepcopy({
            'request_id': self.request_id,
            'source_slot': self.source,
            'target_slot': self.target,
            'item': self._item,
        })
