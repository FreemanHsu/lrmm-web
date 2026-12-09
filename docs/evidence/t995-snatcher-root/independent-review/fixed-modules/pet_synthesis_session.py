"""Read-only type4/mode1 and unlabelled C2 adapter; no A0, retries or asset writes."""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from owner_pet_session import _rows
from pet_revive_session import PetReviveSession, POLICY
from pet_summon_session import strict_equal
from pet_synthesis import synthesis_open_request, synthesis_query_request
from pet_synthesis_service import PetSynthesisService
from storage_pet import decode_storage_pet
from pet_view import PetView

SEND_TIMEOUT = REPLY_TIMEOUT = 3


def pet_synthesis_capabilities(*, execution=False):
    return {str(resource): dict(map=row['map'], name=row['name'], open=True, query=True,
                               read_only=not execution, **({'execute': True} if execution else {})) for resource, row in POLICY.items()}


class PetSynthesisSession:
    def init_pet_synthesis_session(self):
        self.pet_synthesis_flow = PetSynthesisService()
        self._pet_synthesis_context = self._pet_synthesis_operation = None

    def reset_pet_synthesis_entry(self):
        self.pet_synthesis_flow = PetSynthesisService()
        self._pet_synthesis_operation = None
        self._pet_synthesis_context = (self.epoch, self.client, self.world,
            self.pet_synthesis_flow, self.client.zone, self.entry_generation)
        self._publish_pet_synthesis()

    def _pet_synthesis_owned(self, context):
        return (context is not None and type(self.epoch) is int and self.epoch == context[0]
            and self.client is context[1] and self.world is context[2]
            and self.pet_synthesis_flow is context[3]
            and getattr(self.client, 'zone', None) is context[4])

    def _pet_synthesis_current(self, context):
        return (self._pet_synthesis_owned(context) and self._pet_synthesis_context is context
                and self.entry_generation == context[5])

    def pet_synthesis_service_view(self):
        return self.pet_synthesis_flow.view()

    def _publish_pet_synthesis(self, receipt=None):
        self.emit('pet_synthesis_service', state=self.pet_synthesis_service_view(),
                  result=deepcopy(receipt))

    def check_pet_synthesis_idle(self):
        if self.pet_synthesis_flow.pending is not None or self.pet_synthesis_flow.uncertain:
            raise ValueError('请等待宠物合成查询重新同步')

    def invalidate_pet_synthesis_phase(self):
        flow = self.pet_synthesis_flow
        receipt = flow.expire(flow.pending['request_id']) if flow.pending else None
        flow.close()
        flow.uncertain = True
        self._pet_synthesis_context = self._pet_synthesis_operation = None
        self._publish_pet_synthesis(receipt)

    def _recover_pet_synthesis(self, context, request_id):
        if not self._pet_synthesis_current(context):
            return
        receipt = context[3].expire(request_id)
        if receipt is None:
            return  # A received reply wins over late drain errors/timeouts.
        self._publish_pet_synthesis(receipt)
        self.set_phase('reconnecting', reason='Pet synthesis query requires authoritative resync')
        if self._pet_synthesis_owned(context):
            context[4].writer.transport.abort()

    def invalidate_pet_synthesis_npc(self, key):
        context, flow = self._pet_synthesis_context, self.pet_synthesis_flow
        active = flow.pending or flow.service
        if (not self._pet_synthesis_current(context) or active is None
                or key != f"5:{active['npc']}"):
            return
        if flow.pending is not None:
            self._recover_pet_synthesis(context, active['request_id'])
        else:
            flow.close()
            self._pet_synthesis_operation = None
            self._publish_pet_synthesis()

    def _pet_synthesis_ready(self):
        PetReviveSession._pet_revive_ready(self)

    def _pet_synthesis_other_idle(self):
        # Invoke base revive gate to skip only our own shared reservation.
        PetReviveSession._pet_revive_other_idle(self)
        self.check_pet_revive_idle()
        self.check_starter_reward_idle()
        self.check_storage_idle()

    def _pet_synthesis_entity(self, key, npc, resource, captured=None):
        return PetReviveSession._pet_revive_entity(self, key, npc, resource, captured)

    def _pet_synthesis_sources(self, obj, captured=None):
        snapshot = self.owner_pets.snapshot()
        if (snapshot['epoch'] != self.epoch or snapshot['retired']
                or not strict_equal(_rows(snapshot['records']), self.world['pets'])
                or self.world['inventory']['equipment']):
            raise ValueError('请同步宠物，并卸下角色装备后查询')
        sources = {}
        for role in ('main', 'sub'):
            slot = obj[role + '_slot']
            row = self.world['pets'].get(f'1:{slot}')
            if (type(row) is not dict or not strict_equal(row, obj['expected_' + role])
                    or row.get('variant') != 0 or row.get('stats_current') is not True
                    or row.get('storage') != 1 or row.get('slot') != slot):
                raise ValueError('请选择当前完整同步的普通存活口袋宠物')
            raw = decode_storage_pet(row.get('record_hex'), expected_storage=1, expected_slot=slot)
            original = PetView.from_packet(b'\x67' + bytes.fromhex(row['record_hex'])).public()
            if not strict_equal(snapshot['records'][f'1:{slot}']['projection'], original):
                raise ValueError('宠物需要新的完整原始记录')
            if (any(not strict_equal(row.get(key), raw[key]) for key in
                    ('resource', 'variant', 'level', 'sex', 'stats', 'budget', 'synergy',
                     'equipment_slots', 'equipment_items', 'equipment_durations'))
                    or not 0 <= raw['equipment_slots'] <= 3 or any(raw['equipment_items'])
                    or any(raw['equipment_durations'])):
                raise ValueError('宠物需要新的无装备完整原始记录')
            sources[role] = deepcopy(snapshot['records'][f'1:{slot}'])
        if captured is not None and not strict_equal(sources, captured):
            raise ValueError('合成查询来源宠物已变化')
        return sources

    def _pet_synthesis_validate_operation(self, operation):
        self._pet_synthesis_ready()
        if self.owner_pet_context is not operation['owner_context']:
            raise ValueError('合成查询宠物归属已变化')
        self._pet_synthesis_other_idle()
        self._pet_synthesis_entity(operation['key'], operation['npc'], operation['resource'], operation)
        if operation['kind'] == 'query':
            pending = self.pet_synthesis_flow.pending
            if (not (pending and pending['closed'])
                    and not strict_equal(self.pet_synthesis_flow.service, operation['intent']['expected_service'])):
                raise ValueError('合成服务版本已变化')
            self._pet_synthesis_sources(operation['intent'], operation['sources'])

    def check_pet_synthesis_continuity(self):
        context, operation = self._pet_synthesis_context, self._pet_synthesis_operation
        flow = self.pet_synthesis_flow
        if (not self._pet_synthesis_current(context) or operation is None
                or not (flow.pending or flow.result)):
            return
        try:
            self._pet_synthesis_validate_operation(operation)
        except (ValueError, KeyError, TypeError):
            if flow.pending:
                self._recover_pet_synthesis(context, operation['request_id'])
            else:
                flow.result = None
                flow.revision += 1
                self._pet_synthesis_operation = None
                self._publish_pet_synthesis()

    def observe_pet_synthesis(self, body, t):
        context, operation = self._pet_synthesis_context, self._pet_synthesis_operation
        flow = self.pet_synthesis_flow
        if (not self._pet_synthesis_current(context) or operation is None or flow.pending is None
                or not operation['write_started'] or type(self.skill_rx_seq) is not int
                or self.skill_rx_seq <= operation['rx_floor']):
            self.emit('pet_synthesis_ignored', reason='No current written pending query', received_ms=t)
            return
        try:
            self._pet_synthesis_validate_operation(operation)
            receipt = flow.receive(body)
        except (ValueError, KeyError, TypeError):
            self._recover_pet_synthesis(context, operation['request_id'])
            raise
        self._publish_pet_synthesis(receipt)
        return receipt

    async def pet_synthesis_action(self, path, obj):
        async with self.request_lock:
            kind = path.removeprefix('/api/pets/synthesis/')
            fields = {'epoch', 'request_id'}
            if kind == 'open':
                fields |= {'npc_key', 'expected_resource'}
            elif kind == 'query':
                fields |= {'expected_service', 'main_slot', 'sub_slot', 'expected_main', 'expected_sub'}
            elif kind != 'close':
                raise ValueError('未知宠物合成操作')
            if type(obj) is not dict or set(obj) != fields:
                raise ValueError('无效合成查询字段')
            if (type(obj['epoch']) is not int or obj['epoch'] != self.epoch
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None):
                raise ValueError('无效或过期的合成查询身份')
            context, flow = self._pet_synthesis_context, self.pet_synthesis_flow
            if not self._pet_synthesis_current(context):
                raise ValueError('请等待重新入图')
            request_id = obj['request_id']
            if kind == 'close':
                active = flow.pending or flow.service
                if active is None or active['request_id'] != request_id:
                    raise ValueError('旧合成查询不能关闭新窗口')
                flow.close()
                self._publish_pet_synthesis()
                return dict(status='closed', request_id=request_id)
            cached = flow.cached(obj)
            if cached is not None:
                return cached
            self.check_pet_synthesis_idle()
            self._pet_synthesis_ready()
            self._pet_synthesis_other_idle()
            sources = None
            if kind == 'open':
                key, resource = obj['npc_key'], obj['expected_resource']
                if (type(key) is not str or re.fullmatch(r'5:(0|[1-9][0-9]?)', key) is None
                        or type(resource) is not int):
                    raise ValueError('无效合成服务NPC身份')
                npc = int(key[2:])
                payload = synthesis_open_request(npc)
            else:
                if flow.service is None or not strict_equal(obj['expected_service'], flow.service):
                    raise ValueError('合成服务已变化，请重新打开')
                npc, resource = flow.service['npc'], flow.service['resource']
                key = f'5:{npc}'
                payload = synthesis_query_request(npc, obj['main_slot'], obj['sub_slot'])
                sources = self._pet_synthesis_sources(obj)
            entity = self._pet_synthesis_entity(key, npc, resource)
            if type(self.skill_rx_seq) is not int or self.skill_rx_seq < 0:
                raise ValueError('无效查询接收屏障')
            self.close_shop_sale_for_handoff()
            flow.request(kind, obj, npc, resource)
            operation = dict(kind=kind, request_id=request_id, key=key, npc=npc, resource=resource,
                entity=entity, cell=tuple(entity['cell']), intent=deepcopy(obj), sources=sources,
                owner_context=self.owner_pet_context,
                rx_floor=self.skill_rx_seq, write_started=False)
            self._pet_synthesis_operation = operation
            self._publish_pet_synthesis()

            def guard():
                if (not self._pet_synthesis_current(context) or self._pet_synthesis_operation is not operation
                        or flow.pending is None or flow.pending['request_id'] != request_id):
                    return False
                try:
                    self._pet_synthesis_validate_operation(operation)
                except (ValueError, KeyError, TypeError):
                    return False
                if type(self.skill_rx_seq) is not int or self.skill_rx_seq < operation['rx_floor']:
                    return False
                operation['rx_floor'] = self.skill_rx_seq
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(context[1].send_guarded(payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                self._recover_pet_synthesis(context, request_id)
                if isinstance(error, asyncio.CancelledError):
                    raise
                if not self._pet_synthesis_owned(context):
                    raise ValueError('旧合成查询连接已失效') from error
            if not self._pet_synthesis_current(context) and self._pet_synthesis_owned(context):
                return deepcopy(flow.requests[request_id]['receipt'])
            if not self._pet_synthesis_current(context):
                raise ValueError('旧合成查询结果已失效')

            async def expire():
                await asyncio.sleep(REPLY_TIMEOUT)
                self._recover_pet_synthesis(context, request_id)

            if flow.pending is not None and flow.pending['request_id'] == request_id:
                self.task(expire())
            return deepcopy(flow.requests[request_id]['receipt'])
