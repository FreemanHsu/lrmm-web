"""Ordinary hero dead-return: one C0, then B0 and a complete new entry.

The host filters packet callbacks by GameClient identity, calls entry() only
after parsed 66, and ready() only after its full guarded 69 barrier. A fresh
login may revive the hero by itself, so it can never acknowledge an old C0.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError

SEND_TIMEOUT = 3
REPLY_TIMEOUT = 15
SAFE_INTEGER = 2**53 - 1


def integer(value, low=0, high=SAFE_INTEGER):
    return type(value) is int and low <= value <= high


def cell(value):
    return (type(value) is list and len(value) == 2
            and all(integer(v, 0, 255) for v in value))


class HeroRevivalSession:
    def init_hero_revival(self):
        self._hero_death_revision = 0
        self._hero_death = None
        self._hero_entry = None
        self._hero_revival = None
        self._hero_revival_requests = {}
        self._hero_last_snapshot = None

    def _hero_context(self):
        return (self.epoch, self.client, self.world,
                getattr(self.client, 'zone', None), self.entry_generation)

    def _hero_current(self, context):
        return (context is not None and context[0] == self.epoch
                and context[1] is self.client and context[2] is self.world
                and context[3] is getattr(self.client, 'zone', None)
                and context[4] == self.entry_generation)

    def _hero_character(self):
        return (self.world or {}).get('player', {}).get('name')

    def _hero_dead_ready(self):
        death = self._hero_death
        if (death is None or not self._hero_current(death['context'])
                or not self._hero_current(self._hero_entry)
                or self.ready is not True or self.loaded is not True
                or self.phase != 'online' or self.client is None
                or getattr(self.client, 'zone', None) is None):
            return False
        player = self.world['player']
        stats = player.get('stats')
        return (self.world.get('map') not in ('101', '102')
                and self.world.get('pets_snapshot_complete') is True
                and self.world.get('skills_snapshot_complete') is True
                and type(self.world.get('map')) is str
                and type(player.get('name')) is str and bool(player['name'])
                and integer(player.get('entity_id'), 0, 8191)
                and player['entity_id'] == death['entity']
                and player['name'] == death['character']
                and type(player.get('status')) is int and player['status'] == 1
                and type(player.get('hp')) is int and player['hp'] == 0
                and type(stats) is list and len(stats) == 14
                and all(integer(v, 0, 65535) for v in stats)
                and stats[10] == stats[11] == 0 and stats[12] > 0
                and cell(death['cell']))

    def hero_revival_snapshot(self):
        operation = self._hero_revival
        result = None
        same_transition = (operation is not None and self.world is None
                           and operation['client'] is self.client and operation['b0'])
        if operation is not None and (same_transition
                or operation['result']['character'] == self._hero_character()):
            result = deepcopy(operation['result'])
            if operation['client'] is not self.client:
                result['prior_session'] = True
        claimed = (operation is not None
                   and operation['revision'] == self._hero_death_revision)
        return {'eligible': self._hero_dead_ready() and not claimed,
                'death_revision': self._hero_death_revision, 'operation': result}

    def publish_hero_revival(self):
        state = self.hero_revival_snapshot()
        if state != self._hero_last_snapshot:
            self._hero_last_snapshot = deepcopy(state)
            self.emit('hero_revival', state=state)

    def _hero_finish(self, operation, status):
        # Timers and late HTTP returns may only touch their exact operation.
        if (operation is not self._hero_revival
                or operation['result']['status'] not in ('pending', 'transitioning')):
            return False
        operation['result']['status'] = status
        self.publish_hero_revival()
        return True

    def hero_revival_phase(self, phase):
        if phase == 'online':
            return
        operation = self._hero_revival
        preserve = (phase == 'transitioning' and operation is not None
                    and operation['client'] is self.client
                    and operation['result']['status'] == 'transitioning'
                    and operation['b0'] and operation['entry'] is None)
        if operation is not None and not preserve:
            self._hero_finish(operation, 'unconfirmed')
        self._hero_death = None
        self._hero_entry = None

    def hero_revival_transition(self, opcode):
        """Before begin_transition changes epoch/world; B1 alone is not proof."""
        operation = self._hero_revival
        if operation is None:
            return
        if (opcode == 0xb0 and operation['result']['status'] == 'pending'
                and operation['write_started']
                and self._hero_current(operation['context'])):
            operation['b0'] = True
            operation['result']['status'] = 'transitioning'
        elif not (operation['b0'] and operation['client'] is self.client
                  and operation['result']['status'] == 'transitioning'
                  and operation['entry'] is None):
            self._hero_finish(operation, 'unconfirmed')

    def hero_revival_entry(self):
        self._hero_entry = self._hero_context()
        self._hero_death = None
        self._hero_revival_requests = {}
        operation = self._hero_revival
        if operation is not None and operation['result']['status'] in ('pending', 'transitioning'):
            if (operation['b0'] and operation['write_started']
                    and operation['client'] is self.client
                    and operation['entry'] is None
                    and self.world is not operation['context'][2]
                    and self.entry_generation != operation['context'][4]
                    and self._hero_character() == operation['result']['character']):
                operation['entry'] = self._hero_entry
            else:
                self._hero_finish(operation, 'unconfirmed')

    def observe_hero_death(self, body):
        """Only own current 11-byte 6E creates a death revision, never HP0."""
        if (type(body) is not bytes or len(body) != 11 or body[0] != 0x6e
                or not self._hero_current(self._hero_entry)
                or self.ready is not True or self.phase != 'online'):
            return False
        player = self.world['player']
        if int.from_bytes(body[1:3], 'little') != (3 << 13 | player['entity_id']):
            return False
        if body[3] == 1:
            if self._hero_death is None:
                self._hero_death_revision += 1
                self._hero_death = {'context': self._hero_context(),
                    'entity': player['entity_id'], 'character': player['name'],
                    'cell': list(body[4:6])}
            self._hero_death['cell'] = list(body[4:6])
            # These are local outstanding motion/combat plans, not assets.
            self.pending = None
            self.world.get('combat', {})['target'] = None
            player['cell'] = list(body[4:6])
            player['hp'] = 0
            player['stats'][10] = 0
        else:
            self._hero_death = None
            if self._hero_revival is not None:
                self._hero_finish(self._hero_revival, 'unconfirmed')
        self.publish_hero_revival()
        return True

    def hero_revival_ready(self):
        operation = self._hero_revival
        if (operation is not None and operation['result']['status'] == 'transitioning'
                and operation['client'] is self.client
                and self._hero_current(operation['entry'])
                and self.ready is True and self.loaded is True and self.phase == 'online'):
            player = self.world['player']
            stats = player.get('stats')
            if (player.get('name') == operation['result']['character']
                    and player.get('status', 0) != 1
                    and type(stats) is list and len(stats) == 14
                    and all(integer(v, 0, 65535) for v in stats)
                    and 0 < stats[10] == stats[12] and stats[11] == stats[13]
                    and type(player.get('hp')) is int and player['hp'] == stats[10]
                    and type(player.get('max_hp')) is int and player['max_hp'] == stats[12]
                    and cell(player.get('cell'))):
                operation['result']['to'] = {'epoch': self.epoch, 'map': self.world['map'],
                    'cell': deepcopy(player['cell']), 'hp': stats[10], 'max_hp': stats[12],
                    'mp': stats[11], 'max_mp': stats[13]}
                self._hero_finish(operation, 'confirmed')
            else:
                self._hero_finish(operation, 'unconfirmed')
        self.publish_hero_revival()

    def _hero_revival_other_idle(self):
        """Host supplies shared pending-asset checks, without an alive gate."""
        raise NotImplementedError

    def check_hero_revival_idle(self):
        operation = self._hero_revival
        if operation is not None and operation['result']['status'] in ('pending', 'transitioning'):
            raise ValueError('请等待角色回城复活结果同步')

    def _hero_recover(self, operation):
        if (operation is not self._hero_revival or operation['client'] is not self.client
                or operation['result']['status'] != 'unconfirmed'):
            return
        # Once a new entry has superseded this operation, never abort it.
        context = operation['entry'] or operation['context']
        if not self._hero_current(context) and not (
                operation['b0'] and operation['entry'] is None and self.world is None
                and self.phase == 'transitioning'):
            return
        client, zone = self.client, getattr(self.client, 'zone', None)
        self.set_phase('reconnecting', reason='Hero revival requires authoritative resync')
        if self.client is client and getattr(client, 'zone', None) is zone and zone is not None:
            zone.writer.transport.abort()

    async def _hero_expire(self, operation):
        await asyncio.sleep(REPLY_TIMEOUT)
        if self._hero_finish(operation, 'unconfirmed'):
            self._hero_recover(operation)

    async def revive_hero(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'death_revision'}
                    or not integer(obj['epoch']) or obj['epoch'] != self.epoch
                    or not integer(obj['death_revision'], 1)
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None):
                raise ValueError('无效或过期的角色复活请求')
            cached = self._hero_revival_requests.get(obj['request_id'])
            if cached is not None:
                if cached['intent'] != obj:
                    raise ValueError('请求编号已用于不同复活意图')
                return deepcopy(cached['result'])
            if (obj['death_revision'] != self._hero_death_revision
                    or not self.hero_revival_snapshot()['eligible']):
                raise ValueError('请等待当前角色死亡状态完整同步')
            self._hero_revival_other_idle()
            death = self._hero_death
            operation = {'intent': deepcopy(obj), 'context': self._hero_context(),
                'client': self.client, 'revision': self._hero_death_revision,
                'write_started': False, 'b0': False, 'entry': None,
                'result': {'kind': 'hero_revive', 'request_id': obj['request_id'],
                    'epoch': self.epoch, 'character': self._hero_character(), 'status': 'pending',
                    'from': {'map': self.world['map'], 'entity': death['entity'],
                             'cell': deepcopy(death['cell'])}, 'to': None}}
            self._hero_revival = operation
            self._hero_revival_requests[obj['request_id']] = operation
            self.publish_hero_revival()

            def guard():
                if (operation is not self._hero_revival or self._hero_death is not death
                        or operation['revision'] != self._hero_death_revision
                        or death['cell'] != operation['result']['from']['cell']
                        or operation['result']['status'] != 'pending'
                        or not self._hero_current(operation['context'])
                        or not self._hero_dead_ready()):
                    return False
                try:
                    self._hero_revival_other_idle()
                except ValueError:
                    return False
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(operation['client'].send_guarded(b'\xc0', guard), SEND_TIMEOUT)
            except (Exception, asyncio.CancelledError) as error:
                if self._hero_finish(operation, 'unconfirmed'):
                    self._hero_recover(operation)
                if not isinstance(error, (OSError, ProtocolError, TimeoutError)):
                    raise
            if operation['result']['status'] in ('pending', 'transitioning'):
                self.task(self._hero_expire(operation))
            # Detached late HTTP returns retain their original operation/epoch.
            return deepcopy(operation['result'])
