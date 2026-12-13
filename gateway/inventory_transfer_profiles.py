"""T832 ordinary stacks (v1), plus the verified 357 quest leaf (v2).

This approval is independent of purchase/use profiles and local configuration.
Only the complete ordinary zero-attribute wire record is eligible.
"""

TRANSFER_ITEMS = (311, 319, 875, 3704, 3705, 8101, 8127, 8143, 8144,
                  8205, 8344, 8345, 9391)
# Keep the 13-item v1 wire list byte-for-byte stable for older clients.
# S0-C item.csv, T1797: 357 maxCnt=999, duration/type=0. T832 83 type0
# checks the item and quantity, not its NPC-sale or player-trade rights.
TRANSFER_ITEMS_V2 = tuple(sorted((*TRANSFER_ITEMS, 357)))
MAX_COUNT = 999
_FIELDS = frozenset(('slot', 'item', 'count', 'option', 'option_level',
                     'duration', 'synergy', 'synergy_level'))
_ZERO = _FIELDS - {'slot', 'item', 'count'}


def transfer_capability(*, version=1):
    """Return the exact requested profile without mutable shared references."""
    if type(version) is not int or version not in (1, 2):
        raise ValueError('Unknown transfer capability version')
    items = TRANSFER_ITEMS if version == 1 else TRANSFER_ITEMS_V2
    return {'profile_id': f'ordinary-stack-transfer-v{version}',
            'items': list(items), 'max_count': MAX_COUNT}


def ordinary_stack(record, slot):
    """Recognize a complete approved ordinary stack at a strict pocket slot."""
    return (type(slot) is int and 0 <= slot < 80
            and type(record) is dict and set(record) == _FIELDS
            and all(type(value) is int for value in record.values())
            and record['slot'] == slot and record['item'] in TRANSFER_ITEMS_V2
            and 1 <= record['count'] <= MAX_COUNT
            and all(record[field] == 0 for field in _ZERO))
