"""Fixed ordinary stack-transfer family established by T832.

This approval is independent of purchase/use profiles and local configuration.
Only the complete ordinary zero-attribute wire record is eligible.
"""

TRANSFER_ITEMS = (311, 319, 875, 3704, 3705, 8101, 8127, 8143, 8144,
                  8205, 8344, 8345, 9391)
MAX_COUNT = 999
_FIELDS = frozenset(('slot', 'item', 'count', 'option', 'option_level',
                     'duration', 'synergy', 'synergy_level'))
_ZERO = _FIELDS - {'slot', 'item', 'count'}


def transfer_capability():
    """Return a fresh public capability, with no mutable shared references."""
    return {'profile_id': 'ordinary-stack-transfer-v1',
            'items': list(TRANSFER_ITEMS), 'max_count': MAX_COUNT}


def ordinary_stack(record, slot):
    """Recognize a complete approved ordinary stack at a strict pocket slot."""
    return (type(slot) is int and 0 <= slot < 80
            and type(record) is dict and set(record) == _FIELDS
            and all(type(value) is int for value in record.values())
            and record['slot'] == slot and record['item'] in TRANSFER_ITEMS
            and 1 <= record['count'] <= MAX_COUNT
            and all(record[field] == 0 for field in _ZERO))
