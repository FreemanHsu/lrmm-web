"""Offline-capable Manager character-choice lifecycle; no transport or config.

The owner invalidates on every non-selecting phase and client replacement.
Only explicit logout/new login clears the selected slot/name and manual mode.
"""
import asyncio
from copy import deepcopy


def _integer(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def _name(value):
    if (type(value) is not str or not value or '\0' in value
            or '\ufffd' in value):
        raise ValueError('无效角色名称')
    try:
        encoded = value.encode('gb18030', errors='strict')
        valid = len(encoded) <= 12 and encoded.decode('gb18030') == value
    except UnicodeError:
        valid = False
    if not valid:
        raise ValueError('无效角色名称')


def _characters(rows):
    """Project only the public 02 fields, validating before any state change."""
    if type(rows) is not list or len(rows) > 3:
        raise ValueError('无效角色列表')
    result, slots = [], set()
    fields = {'slot', 'name', 'type', 'level', 'stats', 'status',
              'status_time', 'pets'}
    for row in rows:
        if type(row) is not dict or not fields <= row.keys():
            raise ValueError('无效角色记录')
        if not _integer(row['slot'], 2) or row['slot'] in slots:
            raise ValueError('无效或重复角色槽位')
        _name(row['name'])
        for field, maximum in (('type', 255), ('level', 65535),
                               ('status', 255), ('status_time', 0xffffffff)):
            if not _integer(row[field], maximum):
                raise ValueError('无效角色记录')
        if (type(row['stats']) is not list or len(row['stats']) != 3
                or any(not _integer(value, 65535) for value in row['stats'])):
            raise ValueError('无效角色属性')
        if type(row['pets']) is not list or len(row['pets']) > 255:
            raise ValueError('无效角色宠物列表')
        pets = []
        for pet in row['pets']:
            if (type(pet) is not dict or not {'slot', 'resource'} <= pet.keys()
                    or not _integer(pet['slot'], 255)
                    or not _integer(pet['resource'], 65535)):
                raise ValueError('无效角色宠物记录')
            pets.append({'slot': pet['slot'], 'resource': pet['resource']})
        public = {field: deepcopy(row[field]) for field in fields - {'pets'}}
        public['pets'] = pets
        result.append(public)
        slots.add(row['slot'])
    return result


class CharacterSelectionSession:
    def init_character_selection(self):
        self.character_selection = None
        self._manual_character_selection = False
        self._selected_character = None
        self._character_selection_serial = 0
        self._character_selection_future = None
        self._character_selection_context = None

    def invalidate_character_selection(self):
        future = self._character_selection_future
        self._character_selection_context = None
        self._character_selection_future = None
        if future is not None and not future.done():
            future.cancel()
        had_selection = self.character_selection is not None
        self.character_selection = None
        if had_selection:
            self.emit('character_selection', selection=None)

    def _character_selection_current(self, context):
        return (context is not None and self._character_selection_context is context
                and type(self.epoch) is int and self.epoch == context[0]
                and self.client is context[1] and self.desired is True
                and self.phase == 'selecting'
                and self._character_selection_future is context[4])

    def _publish_character_selection(self, context, status):
        self.character_selection = {
            'epoch': context[0], 'selection_id': context[2], 'status': status,
            'characters': deepcopy(context[3]),
        }
        self.emit('character_selection', selection=deepcopy(self.character_selection))

    async def choose_character(self, client, rows):
        if (client is None or client is not self.client or self.desired is not True
                or type(self.epoch) is not int or self.epoch < 0):
            raise ValueError('角色选择会话已变化')
        characters = _characters(rows)
        if self._selected_character is not None:
            selected = self._selected_character
            if not any(row['slot'] == selected['slot'] and row['name'] == selected['name']
                       for row in characters):
                raise ValueError('此前选择的角色已不在原槽位，请重新登录')
            return dict(selected)
        previous = self._character_selection_context
        if self._character_selection_current(previous):
            raise ValueError('当前角色选择尚未结束')
        self.invalidate_character_selection()
        self._character_selection_serial += 1
        future = asyncio.get_running_loop().create_future()
        context = (self.epoch, client, self._character_selection_serial, characters, future)
        self._character_selection_context = context
        self._character_selection_future = future
        accepted = False
        try:
            self.set_phase('selecting')
            if not self._character_selection_current(context):
                raise ValueError('角色选择会话已变化')
            self._publish_character_selection(context, 'waiting')
            selected = await future
            if not self._character_selection_current(context):
                raise ValueError('角色选择会话已变化')
            self._selected_character = dict(selected)
            accepted = True
            return dict(selected)
        finally:
            # A cancelled old callback must never erase a replacement lobby.
            if not accepted and self._character_selection_context is context:
                self.invalidate_character_selection()

    async def select_character(self, obj):
        async with self.request_lock:
            if type(obj) is not dict or set(obj) != {'epoch', 'selection_id', 'slot', 'name'}:
                raise ValueError('角色选择只接受当前会话与角色身份')
            if (type(obj['epoch']) is not int or obj['epoch'] != self.epoch
                    or type(obj['selection_id']) is not int or obj['selection_id'] <= 0
                    or not _integer(obj['slot'], 2)):
                raise ValueError('无效或过期的角色选择')
            _name(obj['name'])
            context = self._character_selection_context
            if (not self._character_selection_current(context)
                    or obj['selection_id'] != context[2] or context[4].done()):
                raise ValueError('角色选择已提交或会话已变化')
            if not any(row['slot'] == obj['slot'] and row['name'] == obj['name']
                       for row in context[3]):
                raise ValueError('角色不在当前列表的对应槽位')
            context[4].set_result({'slot': obj['slot'], 'name': obj['name']})
            self._publish_character_selection(context, 'submitted')
            return {'selected': True, 'epoch': context[0],
                    'selection_id': context[2], 'slot': obj['slot']}
