"""Pure local creation draft; no name input, request encoding or transport.

The owner must invalidate on client/phase/selection changes and call
assert_context under its request lock before applying an HTTP intention.
``valid`` means the draft has not been invalidated, never creation readiness.
"""
from character_selection_session import _characters


STATS = ('str', 'dex', 'aim', 'luck')
# T147: original UI indices. T150 confirms wire order 0,1,2,3 only.
HEAD_OPTIONS = (
    (8569, 23017, 22176),
    (10719, 23938, 32736),
    (5624, 19848, 19008),
    (605, 21928, 24288),
)


def _integer(value, minimum, maximum=None):
    return (type(value) is int and value >= minimum
            and (maximum is None or value <= maximum))


def _templates(rows):
    # This evidence gate is narrower than the 03 parser's protocol domain.
    if type(rows) is not list or len(rows) != 4:
        raise ValueError('当前仅支持已核验的四模板顺序0、1、2、3')
    result = []
    for index, row in enumerate(rows):
        if type(row) is not dict or set(row) != {'type', *STATS, 'points'}:
            raise ValueError('无效创建模板字段')
        if not _integer(row['type'], 0, 3) or row['type'] != index:
            raise ValueError('当前仅支持已核验的四模板顺序0、1、2、3')
        if any(not _integer(row[field], 0, 65535)
               for field in (*STATS, 'points')):
            raise ValueError('创建模板属性和点数必须为u16整数')
        result.append(dict(row))
    return tuple(result)


class CharacterCreationDraft:
    """Snapshot of one observed empty 02 slot and the corresponding 03 data.

    ``allocated`` holds final attribute values, including the baseline.
    The constructor selects type 0; every select_type resets all allocation
    and the head to that type's first original candidate. Input and public
    dictionaries never alias private state. Invalid operations are atomic.
    """

    def __init__(self, epoch, selection_id, slot, characters, templates):
        if (not _integer(epoch, 0) or not _integer(selection_id, 1)
                or not _integer(slot, 0, 2)):
            raise ValueError('无效创建草稿上下文或槽位')
        occupied = _characters(characters)
        if any(row['slot'] == slot for row in occupied):
            raise ValueError('目标角色槽已被当前02列表占用')
        parsed = _templates(templates)
        self._epoch = epoch
        self._selection_id = selection_id
        self._slot = slot
        self._templates = parsed
        self._valid = True
        self.select_type(0)

    def _require_valid(self):
        if not self._valid:
            raise ValueError('角色创建草稿已失效')

    def assert_context(self, epoch, selection_id):
        """Reject stale or non-integer identities without changing the draft."""
        self._require_valid()
        if (not _integer(epoch, 0) or not _integer(selection_id, 1)
                or epoch != self._epoch or selection_id != self._selection_id):
            raise ValueError('角色创建草稿会话已变化')

    def select_type(self, character_type):
        self._require_valid()
        if not _integer(character_type, 0, 3):
            raise ValueError('未知或未核验的创建类型')
        row = self._templates[character_type]
        base = {stat: row[stat] for stat in STATS}
        self._type = character_type
        self._base = base
        self._allocated = dict(base)
        self._remaining = row['points']
        self._head = HEAD_OPTIONS[character_type][0]

    def select_head(self, head):
        self._require_valid()
        if (not _integer(head, 0, 65535)
                or head not in HEAD_OPTIONS[self._type]):
            raise ValueError('外观必须属于当前类型的原候选值')
        self._head = head

    def allocate(self, stat, delta):
        self._require_valid()
        if (type(stat) is not str or stat not in STATS
                or not _integer(delta, -65535, 65535)):
            raise ValueError('无效创建属性或分配增量')
        value = self._allocated[stat] + delta
        remaining = self._remaining - delta
        if (not self._base[stat] <= value <= 65535
                or not 0 <= remaining <= self._templates[self._type]['points']):
            raise ValueError('属性不能低于模板、超过u16或超出可分配点数')
        self._allocated[stat] = value
        self._remaining = remaining

    def public(self):
        """Return an independent snapshot, including after invalidation."""
        return {
            'epoch': self._epoch, 'selection_id': self._selection_id,
            'slot': self._slot, 'type': self._type, 'head': self._head,
            'base': dict(self._base), 'allocated': dict(self._allocated),
            'remaining': self._remaining, 'valid': self._valid,
        }

    def invalidate(self):
        """Permanently revoke this draft; repeated calls are harmless."""
        self._valid = False
