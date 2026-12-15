"""Standalone 8593 session mixin; the host retains login and map transport.

Initialize once per owner, not on every entry/reconnect. Route only the active
GameClient's packets here after incrementing skill_rx_seq, before world gates.
Call transition(opcode) after that early observer and before begin_transition;
entry() after 66 projection; ready() after the host's complete 68/69 barrier.
"""
import asyncio
from copy import deepcopy

from client import ProtocolError
from gameplay import inventory_delta
from return_scroll import ReturnScrollUse, integer, map_id, valid_cell, valid_request_id
from return_scroll_profiles import ordinary_return_scroll, return_scroll_profile, return_scroll_request

SEND_TIMEOUT = 3
REPLY_TIMEOUT = 15
ACTIVE = ('pending', 'transitioning')


class ReturnScrollSession:
    def init_return_scroll(self):
        self._return_scroll_pending = None
        self._return_scroll_requests = {}
        self._return_scroll_guard_owner = None
        self._return_scroll_last = None
        self._return_scroll_packet = None

    def return_scroll_capability_view(self):
        return {'profiles': [return_scroll_profile()]}

    def _return_scroll_context(self):
        return (self.epoch, self.client, self.world,
                getattr(self.client, 'zone', None), self.entry_generation)

    def _return_scroll_current(self, context):
        return (context is not None and type(self.epoch) is int
                and type(self.entry_generation) is int
                and self.epoch == context[0] and self.client is context[1]
                and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3]
                and self.entry_generation == context[4])

    def _return_scroll_character(self):
        return (self.world or {}).get('player', {}).get('name')

    def _return_scroll_view(self, operation):
        result = operation['use'].public()
        if operation['prior_session'] or operation['client'] is not self.client:
            result['prior_session'] = True
        return result

    def return_scroll_operation_view(self):
        operation = self._return_scroll_pending
        if operation is None:
            return None
        same_handoff = (self.world is None and operation['b0']
                        and operation['client'] is self.client
                        and not operation['prior_session'])
        if not same_handoff and self._return_scroll_character() != operation['intent_character']:
            return None
        return self._return_scroll_view(operation)

    def _publish_return_scroll(self):
        result = self.return_scroll_operation_view()
        if result != self._return_scroll_last:
            self._return_scroll_last = deepcopy(result)
            self.emit('return_scroll_operation', operation=result)

    def check_return_scroll_idle(self):
        operation = self._return_scroll_pending
        if (operation is not None and operation is not self._return_scroll_guard_owner
                and (operation['use'].status in ACTIVE or operation['uncertain'])):
            raise ValueError('请等待回城卷轴结果与完整状态同步，不要重复提交')

    def _return_scroll_other_idle(self, operation=None):
        # Synchronous, exact-owner exemption prevents the shared shop gate from
        # rejecting this operation's reservation during its own write guard.
        self._return_scroll_guard_owner = operation
        try:
            self.check_return_scroll_idle()
            self.check_skill_idle()
            self.check_shop_idle()
        finally:
            self._return_scroll_guard_owner = None
        if (self.inventory_intent is not None or self.world['pickup_pending']
                or self.pending is not None or self.world['combat']['target']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _return_scroll_before(self, obj):
        w = self.world
        if (self.ready is not True or self.loaded is not True or self.phase != 'online'
                or not w or self.client is None or getattr(self.client, 'zone', None) is None
                or 0x68 not in self.seen
                or w.get('pets_snapshot_complete') is not True
                or w.get('skills_snapshot_complete') is not True
                or not self._owner_pet_current()):
            raise ValueError('请等待角色、宠物、技能和背包完整同步')
        p = w['player']
        hp, maximum = p.get('hp'), p.get('max_hp')
        motion = self.latest.get(0, {})
        source = w['inventory']['pocket'].get(str(obj['source_slot']))
        if (not integer(hp, 1, 65535) or not integer(maximum, hp, 65535)
                or ('status' in p and (not integer(p['status'], 0, 255) or p['status'] == 1))
                or type(p.get('name')) is not str or not p['name']
                or not integer(p.get('entity_id'), 0, 8191)
                or not map_id(w.get('map')) or not valid_cell(p.get('cell'))
                or not valid_cell(motion.get('cell')) or not valid_cell(motion.get('target'))
                or motion['cell'] != motion['target']
                or motion.get('position_valid') is not True
                or motion.get('position_requires_resync', False) is not False
                or ('motion_revision' in motion and not integer(motion['motion_revision']))
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or ordinary_return_scroll(source, obj['source_slot']) is None
                or source != obj['expected']):
            raise ValueError('角色、位置或源槽物品已变化，请重新选择')
        pets = w.get('pets')
        if type(pets) is not dict or any(type(row) is not dict for row in pets.values()):
            raise ValueError('请等待宠物完整状态同步')
        # Roster revision also advances on natural BC/BD ticks. Freeze actual
        # identities and equipment/state, not HP/MP or projection revisions.
        identities = {key: {field: deepcopy(row.get(field)) for field in
            ('generation', 'resource', 'storage', 'slot', 'variant', 'status',
             'equipment_slots', 'equipment_items')} for key, row in pets.items()}
        return (p['name'], p['entity_id'], self.owner_pet_context,
                identities, deepcopy(getattr(self.client, 'character', None)),
                deepcopy(motion['cell']), motion.get('motion_revision'))

    def _return_scroll_finish(self, operation, status):
        if operation is not self._return_scroll_pending or operation['use'].status not in ACTIVE:
            return False
        operation['use'].finish(status)
        operation['uncertain'] = True
        self._publish_return_scroll()
        return True

    def return_scroll_phase(self, phase):
        if phase == 'online':
            return
        operation = self._return_scroll_pending
        if operation is None:
            return
        preserve = (phase == 'transitioning' and operation['b0']
                    and operation['client'] is self.client and operation['entry'] is None
                    and operation['use'].status == 'transitioning'
                    and not operation['prior_session'])
        if not preserve:
            operation['prior_session'] = True
            self._return_scroll_finish(operation, 'unconfirmed')
            self._publish_return_scroll()

    def observe_return_scroll_packet(self, body):
        self._return_scroll_packet = None
        if type(body) is not bytes or not body:
            return False
        if body[0] in (0xb0, 0xb1):
            valid = body == b'\xb0' or (len(body) == 13 and body[:2] == b'\xb1\x01')
            if valid:
                self._return_scroll_packet = (body[0], self.skill_rx_seq)
            return False
        operation = self._return_scroll_pending
        if (body[0] != 0x85 or operation is None or operation['use'].status not in ACTIVE
                or not operation['write_started'] or operation['prior_session']
                or self.skill_rx_seq <= operation['rx_floor']
                or operation['entry'] is not None or operation['client'] is not self.client
                or getattr(self.client, 'zone', None) is not operation['context'][3]):
            return False
        old_world = self._return_scroll_current(operation['context'])
        handoff = operation['b0'] and self.world is None and self.phase == 'transitioning'
        if not old_world and not handoff:
            return False
        slot, record = inventory_delta(body)
        if slot != operation['use'].source:
            return False
        # Generic mode2 is not T893's proven ordinary consumption removal.
        if body[2] == 2:
            self._return_scroll_finish(operation, 'unconfirmed')
        else:
            operation['use'].observe_source(record)
            if operation['use'].status == 'conflict':
                operation['uncertain'] = True
            self._publish_return_scroll()
        if operation['uncertain']:
            self._return_scroll_recover(operation)
        return True

    def return_scroll_transition(self, opcode):
        operation = self._return_scroll_pending
        if operation is None or operation['use'].status not in ACTIVE:
            return
        packet = self._return_scroll_packet
        self._return_scroll_packet = None
        valid = (type(opcode) is int and packet == (opcode, self.skill_rx_seq)
                 and operation['write_started'] and self.skill_rx_seq > operation['rx_floor']
                 and operation['client'] is self.client and not operation['prior_session'])
        if (valid and opcode == 0xb0 and not operation['b0']
                and self._return_scroll_current(operation['context'])
                and self._return_scroll_character() == operation['intent_character']
                and self.world['player'].get('entity_id') == operation['before'][1]):
            operation['b0'] = True
            operation['use'].transition()
        elif (valid and opcode == 0xb1 and operation['b0'] and not operation['b1']
                and operation['entry'] is None and self.world is None
                and self.phase == 'transitioning'
                and getattr(self.client, 'zone', None) is operation['context'][3]):
            operation['b1'] = True
        else:
            self._return_scroll_finish(operation, 'unconfirmed')
        self._publish_return_scroll()

    def return_scroll_entry(self):
        operation = self._return_scroll_pending
        if operation is None:
            return
        if operation['use'].status in ACTIVE:
            c = operation['context']
            zone = getattr(self.client, 'zone', None)
            if (operation['b0'] and operation['write_started'] and not operation['prior_session']
                    and operation['client'] is self.client and operation['entry'] is None
                    and self.world is not None and self.world is not c[2]
                    and integer(self.entry_generation, c[4]+1)
                    and integer(self.epoch, c[0]+1)
                    and zone is not None and (zone is c[3] or operation['b1'])
                    and self._return_scroll_character() == operation['intent_character']):
                operation['entry'] = self._return_scroll_context()
            else:
                operation['prior_session'] = True
                self._return_scroll_finish(operation, 'unconfirmed')
        elif not self._return_scroll_current(operation['entry'] or operation['context']):
            operation['prior_session'] = True
        self._publish_return_scroll()

    def return_scroll_ready(self):
        operation = self._return_scroll_pending
        if operation is None:
            return
        complete = (self.ready is True and self.loaded is True and self.phase == 'online'
                    and self.world is not None and 0x68 in self.seen
                    and self.world.get('pets_snapshot_complete') is True
                    and self.world.get('skills_snapshot_complete') is True)
        if not complete:
            return
        if operation['use'].status in ACTIVE:
            if (not operation['prior_session'] and operation['b0']
                    and self._return_scroll_current(operation['entry'])
                    and self._return_scroll_character() == operation['intent_character']):
                try:
                    operation['use'].ready(self.epoch, self.world['map'], self.world['player']['cell'],
                        self.world['inventory']['pocket'].get(str(operation['use'].source)))
                except ValueError:
                    self._return_scroll_finish(operation, 'unconfirmed')
                operation['uncertain'] = operation['use'].status != 'confirmed'
                self._publish_return_scroll()
                if operation['uncertain']:
                    self._return_scroll_recover(operation)
            elif operation['entry'] is not None or operation['prior_session']:
                self._return_scroll_finish(operation, 'unconfirmed')
        elif operation['prior_session']:
            # A fresh full entry releases the asset lock but cannot acknowledge
            # an old command. Keep its immutable terminal receipt/history.
            operation['uncertain'] = False
        self._publish_return_scroll()

    def _return_scroll_recover(self, operation):
        if (operation is not self._return_scroll_pending or operation['client'] is not self.client
                or operation['use'].status not in ('unconfirmed', 'conflict')
                or operation['recovery_started']):
            return
        context = operation['entry'] or operation['context']
        handoff = (operation['b0'] and operation['entry'] is None and self.world is None
                   and self.phase == 'transitioning' and not operation['prior_session'])
        if not self._return_scroll_current(context) and not handoff:
            return
        operation['recovery_started'] = True
        client, zone = self.client, getattr(self.client, 'zone', None)
        self.set_phase('reconnecting', reason='Return scroll requires authoritative resync')
        if self.client is client and getattr(client, 'zone', None) is zone and zone is not None:
            zone.writer.transport.abort()

    async def _return_scroll_expire(self, operation):
        await asyncio.sleep(REPLY_TIMEOUT)
        if self._return_scroll_finish(operation, 'unconfirmed'):
            self._return_scroll_recover(operation)

    async def use_return_scroll(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'source_slot', 'expected'}
                    or not integer(obj['epoch']) or not valid_request_id(obj['request_id'])
                    or ordinary_return_scroll(obj['expected'], obj['source_slot']) is None):
                raise ValueError('无效回城卷轴请求')
            cached = self._return_scroll_requests.get(obj['request_id'])
            if cached is not None:
                if (cached['intent'] != obj or cached['client'] is not self.client
                        or cached['prior_session'] or self._return_scroll_character() not in
                        (cached['intent_character'], None)):
                    raise ValueError('历史操作编号不能重新使用')
                return self._return_scroll_view(cached)
            if obj['epoch'] != self.epoch:
                raise ValueError('地图或会话已变化，请重新选择')
            obj = deepcopy(obj)
            self.check_return_scroll_idle()
            before = self._return_scroll_before(obj)
            owner_motion = self.latest[0]
            self._return_scroll_other_idle()
            if len(self._return_scroll_requests) >= 256:
                raise ValueError('操作记录已达上限，请重新建立会话')
            use = ReturnScrollUse(obj['request_id'], self.epoch, obj['source_slot'], obj['expected'],
                                  before[0], self.world['map'], before[5])
            operation = {'use': use, 'intent': deepcopy(obj), 'intent_character': before[0],
                'context': self._return_scroll_context(), 'client': self.client, 'before': before,
                'write_started': False, 'rx_floor': None, 'b0': False, 'b1': False,
                'entry': None, 'prior_session': False, 'uncertain': False, 'recovery_started': False}
            self._return_scroll_pending = operation
            self._return_scroll_requests[obj['request_id']] = operation
            self._publish_return_scroll()

            def guard():
                if (operation is not self._return_scroll_pending or use.status != 'pending'
                        or not self._return_scroll_current(operation['context'])):
                    return False
                try:
                    after = self._return_scroll_before(obj)
                    # A new owner report may name the same cell after a change of intent.
                    if (self.latest[0] is not owner_motion
                            or after[:2] != before[:2] or after[2] is not before[2]
                            or after[3:] != before[3:]):
                        return False
                    self._return_scroll_other_idle(operation)
                except ValueError:
                    return False
                operation['write_started'] = True
                operation['rx_floor'] = self.skill_rx_seq
                return True

            try:
                await asyncio.wait_for(operation['client'].send_guarded(
                    return_scroll_request(obj['source_slot']), guard), SEND_TIMEOUT)
            except (Exception, asyncio.CancelledError) as error:
                if self._return_scroll_finish(operation, 'unconfirmed'):
                    self._return_scroll_recover(operation)
                if not isinstance(error, (OSError, ProtocolError, TimeoutError)):
                    raise
            if use.status in ACTIVE:
                self.task(self._return_scroll_expire(operation))
            return self._return_scroll_view(operation)
