"""One shared pocket equipment owner for bounded equip and unequip receipts.

The host projects each packet first, then supplies real lifecycle and economic
before/after values, and checks continuity after every packet. Public dispatch,
provider injection and Growth MRO integration belong to the root host.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from equipment_session import EquipmentSession
from pet_equipment_intent import PetEquipmentIntent
from pet_unequip_intent import PetUnequipIntent
from pet_equipment_profiles import (SUPPORTED_ITEMS, compatible_slots, ordinary_source,
                                    profile as verified_profile, valid_duration)
from pet_lifecycle import PetLifecycle
from pet_summon_session import SAFE_INTEGER, strict_equal

SEND_TIMEOUT = REPLY_TIMEOUT = 3
FIELDS = {'epoch', 'entry_generation', 'request_id', 'pocket_slot',
          'equipment_slot', 'bag_slot', 'expected_pet', 'expected_item'}
UNEQUIP_FIELDS = {'epoch', 'entry_generation', 'request_id', 'pocket_slot',
                  'equipment_slot', 'expected_pet', 'expected_bag_slot'}


class PetEquipmentSession(EquipmentSession):
    def init_shop_purchase(self):
        self.pet_equipment_pending = None
        self.pet_equipment_requests = {}
        self.pet_equipment_operation = None
        self.pet_equipment_history = None
        self.pet_equipment_history_character = None
        self.pet_equipment_context = None
        self.pet_equipment_uncertain = False
        self._pet_equipment_reservation = None
        super().init_shop_purchase()

    def reset_shop_purchase_entry(self):
        self._invalidate_pet_equipment()
        super().reset_shop_purchase_entry()
        self.pet_equipment_requests = {}
        character = self.world['player'].get('name')
        previous = self.pet_equipment_history
        self.pet_equipment_operation = (dict(deepcopy(previous), prior_session=True)
            if previous and type(character) is str and character
            and character == self.pet_equipment_history_character else None)
        self.pet_equipment_uncertain = False
        self.pet_equipment_context = (self.epoch, self.client, self.world,
            getattr(self.client, 'zone', None), self.entry_generation)

    def _pet_equipment_owned(self, context):
        return (context is not None and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3])

    def _pet_equipment_current(self, context):
        return (self._pet_equipment_owned(context) and self.pet_equipment_context is context
                and self.entry_generation == context[4])

    def _pet_equipment_operation_current(self, operation):
        return (operation is not None and self._pet_equipment_current(operation['context'])
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def invalidate_shop_purchase(self):
        self._invalidate_pet_equipment()
        super().invalidate_shop_purchase()

    def _invalidate_pet_equipment(self):
        operation = self.pet_equipment_pending
        if operation is not None:
            self._finish_pet_equipment(operation, 'unconfirmed')
            # set_phase revokes owner/entry before invalidating this chain.
            # Publish sealed uncertainty only into the same owned world.
            if (self._pet_equipment_owned(operation['context'])
                    and not strict_equal(self.pet_equipment_operation, operation['receipt']['result'])):
                self.pet_equipment_operation = deepcopy(operation['receipt']['result'])
                self.emit('pet_equipment_operation', operation=deepcopy(self.pet_equipment_operation))
            # Synchronous entry reset may follow replacement of world/context.
            # Only this exact pending pointer may become retained old history.
            if self.pet_equipment_pending is operation:
                self._archive_pet_equipment(operation)
                self.pet_equipment_pending = None
                self.pet_equipment_uncertain = True
        self.pet_equipment_context = None

    def _archive_pet_equipment(self, operation):
        self.pet_equipment_history = deepcopy(operation['receipt']['result'])
        self.pet_equipment_history_character = operation['character']

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        own = (self.pet_equipment_pending is not None
               and self._pet_equipment_reservation is self.pet_equipment_pending)
        if (self.pet_equipment_pending is not None or self.pet_equipment_uncertain) and not own:
            raise ValueError('请等待宠物穿装或脱下结果重新同步；不要重复提交')

    def _equipment_other_idle(self):
        # Legacy equipment's private gate begins after EquipmentSession in the
        # MRO. Retain its own reservation bypass, but never bypass this owner.
        if self.pet_equipment_pending is not None or self.pet_equipment_uncertain:
            raise ValueError('请等待宠物穿装或脱下结果重新同步；不要重复提交')
        super()._equipment_other_idle()

    def _pet_equipment_other_idle(self, operation=None):
        if operation is not None and self.pet_equipment_pending is not operation:
            raise ValueError('宠物装备操作预约已失效')
        previous = self._pet_equipment_reservation
        self._pet_equipment_reservation = operation
        try:
            # Full dynamic MRO: includes Growth and every host economic owner.
            # This exact-object exception exists only in this synchronous scope.
            self.check_shop_idle()
            self.check_skill_idle()
            if (self.pending is not None or self.world['combat']['target']
                    or self.inventory_intent is not None or self.world['pickup_pending']
                    or self.dialog_session.pending is not None or self.dialog_session.uncertain):
                raise ValueError('请先结束移动、战斗、物品或NPC未决操作')
        finally:
            self._pet_equipment_reservation = previous

    def _pet_equipment_profile(self, item):
        """Trusted host injection only; default has no business capability."""
        return None

    def _pet_equipment_verified_profile(self, item):
        expected = verified_profile(item)
        supplied = self._pet_equipment_profile(item)
        return deepcopy(expected) if (expected is not None
            and strict_equal(supplied, expected)) else None

    def _pet_equipment_capabilities(self, *, unequip):
        items = {}
        for item in SUPPORTED_ITEMS:
            profile = self._pet_equipment_verified_profile(item)
            if profile is None:
                continue
            cap = dict(item=item, profile_id=profile['configuration_profile'],
                       source_count=1, duration_type=profile['duration_type'])
            if not unequip:
                cap['required_level'] = profile['require_level']
            items[str(item)] = cap
        return {'items': items}

    def pet_equipment_capabilities_view(self):
        return self._pet_equipment_capabilities(unequip=False)

    def pet_unequip_capabilities_view(self):
        return self._pet_equipment_capabilities(unequip=True)

    def _pet_equipment_kind_view(self, kind):
        result = self.pet_equipment_operation
        return deepcopy(result) if result and result.get('kind') == kind and (
            result['epoch'] == self.epoch or result.get('prior_session') is True) else None

    def _pet_equipment_kind_operations(self, kind):
        return [deepcopy(r['result']) for r in self.pet_equipment_requests.values()
                if r['result']['kind'] == kind and r['result']['epoch'] == self.epoch]

    def pet_equipment_operation_view(self):
        return self._pet_equipment_kind_view('pet_equipment')

    def pet_equipment_operations_view(self):
        return self._pet_equipment_kind_operations('pet_equipment')

    def pet_unequip_operation_view(self):
        return self._pet_equipment_kind_view('pet_equipment_unequip')

    def pet_unequip_operations_view(self):
        return self._pet_equipment_kind_operations('pet_equipment_unequip')

    def _publish_pet_equipment(self, operation):
        if self._pet_equipment_operation_current(operation):
            self.pet_equipment_operation = deepcopy(operation['receipt']['result'])
            self.emit('pet_equipment_operation', operation=deepcopy(self.pet_equipment_operation))

    def _finish_pet_equipment(self, operation, status=None):
        if operation['receipt']['result']['status'] != 'pending':
            return
        if status is not None:
            operation['pure'].finish(status)
        operation['receipt']['result'] = operation['pure'].public()
        self._publish_pet_equipment(operation)
        if (self.pet_equipment_pending is operation
                and self._pet_equipment_operation_current(operation)):
            self._archive_pet_equipment(operation)
            self.pet_equipment_pending = None
            self.pet_equipment_uncertain = operation['receipt']['result']['status'] not in ('confirmed', 'rejected')

    def _recover_pet_equipment(self, operation):
        if not self._pet_equipment_operation_current(operation):
            return
        context = operation['context']
        self.set_phase('reconnecting', reason='Pet equipment requires authoritative resync')
        if self._pet_equipment_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    def abort_pet_equipment(self):
        operation = self.pet_equipment_pending
        if operation is not None:
            self._finish_pet_equipment(operation, 'unconfirmed')
            self._recover_pet_equipment(operation)

    def _pet_equipment_identity(self):
        selected = getattr(self.client, 'character', None)
        player = self.world['player']
        if (type(selected) is not dict or type(selected.get('slot')) is not int
                or not 0 <= selected['slot'] <= SAFE_INTEGER
                or type(selected.get('name')) is not str or not selected['name']
                or type(selected.get('type')) is not int
                or selected['name'] != player.get('name')
                or not strict_equal(selected['type'], player.get('type'))):
            raise ValueError('当前角色归属不一致')
        return {k: selected[k] for k in ('slot', 'name', 'type')}

    def _pet_equipment_ready(self):
        if not self._pet_equipment_current(self.pet_equipment_context):
            raise ValueError('请等待重新入图')
        snapshot = self._equipment_ready()
        if type(self.owner_pets) is not PetLifecycle:
            raise ValueError('缺少完整宠物生命周期')
        self._pet_equipment_identity()
        return snapshot

    def _pet_equipment_world_fields(self):
        return {k: deepcopy(self.world.get(k)) for k in
                ('map', 'skills', 'skill_points', 'quests', 'synthesis_techniques')}

    def _pet_equipment_selection(self, obj, operation=None, *, unequip=False):
        snapshot = self._pet_equipment_ready()
        self._pet_equipment_other_idle(operation)
        inventory = self.world['inventory']
        pet = self.world['pets'].get('1:' + str(obj['pocket_slot']))
        if unequip:
            if (not strict_equal(pet, obj['expected_pet'])
                    or pet is None or pet['stats_current'] is not True or pet['variant'] != 0
                    or pet['hp'] <= 0):
                raise ValueError('宠物或可信脱下配置已变化，请重新选择')
            count = pet['equipment_slots']
            items, durations = pet['equipment_items'], pet['equipment_durations']
            if (type(count) is not int or not 1 <= count <= 3
                    or type(items) is not list or type(durations) is not list
                    or len(items) != 3 or len(durations) != 3
                    or any(type(i) is not int for i in items)
                    or any(type(d) is not int or not 0 <= d <= 0xffffffff for d in durations)
                    or any((i == 0) != (d == 0) for i, d in zip(items, durations))
                    or any(items[n] != 0 for n in range(count, 3))
                    or obj['equipment_slot'] >= count):
                raise ValueError('请选择已开放的可信装备槽，未知依赖不能脱下')
            slot = obj['equipment_slot']
            item = items[slot]
            profile = self._pet_equipment_verified_profile(item)
            if (profile is None or not valid_duration(item, durations[slot])
                    or not compatible_slots(item, items, durations, removing=slot)):
                raise ValueError('宠物装备配置、时效或其他槽位无法核实')
            first = next((n for n in range(80) if str(n) not in inventory['pocket']), None)
            if first is None or first != obj['expected_bag_slot']:
                raise ValueError('背包首空位置已变化或背包已满')
        else:
            source = inventory['pocket'].get(str(obj['bag_slot']))
            profile = self._pet_equipment_verified_profile(source['item']) if source else None
            if (profile is None or not strict_equal(source, obj['expected_item'])
                    or not strict_equal(pet, obj['expected_pet'])
                    or not ordinary_source(source)
                    or pet is None or pet['stats_current'] is not True or pet['variant'] != 0
                    or pet['hp'] <= 0 or pet['level'] < profile['require_level']):
                raise ValueError('宠物、单件源或可信配置已变化，请重新选择')
            count = pet['equipment_slots']
            if type(count) is not int or not 1 <= count <= 3:
                raise ValueError('宠物没有已开放装备槽')
            if not compatible_slots(source['item'], pet['equipment_items'], pet['equipment_durations']):
                raise ValueError('请先检查宠物的其他装备槽，护镜只支持单独穿戴')
            first = next((i for i in range(count) if pet['equipment_items'][i] == 0
                          and pet['equipment_durations'][i] == 0), None)
            if first != obj['equipment_slot']:
                raise ValueError('请选择宠物首个已开放空装备槽')
        selected = dict(snapshot=snapshot, inventory=deepcopy(inventory),
            role=deepcopy(self.world['player']), profile=profile,
            identity=self._pet_equipment_identity(), world_fields=self._pet_equipment_world_fields())
        if operation is not None and any(not strict_equal(v, operation[k]) for k,v in selected.items()):
            raise ValueError('完整角色、宠物或物品前像已变化')
        return selected

    async def equip_pocket_pet(self, obj):
        return await self._pet_equipment_submit(obj, unequip=False)

    async def unequip_pocket_pet(self, obj):
        return await self._pet_equipment_submit(obj, unequip=True)

    async def _pet_equipment_submit(self, obj, *, unequip):
        fields = UNEQUIP_FIELDS if unequip else FIELDS
        kind = 'pet_equipment_unequip' if unequip else 'pet_equipment'
        bag_field = 'expected_bag_slot' if unequip else 'bag_slot'
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != fields or not strict_equal(obj, obj)
                    or any(type(obj[k]) is not int or not 0 <= obj[k] <= limit for k,limit in
                           (('epoch',SAFE_INTEGER),('entry_generation',SAFE_INTEGER),
                            ('pocket_slot',19),('equipment_slot',2),(bag_field,79)))
                    or obj['epoch'] != self.epoch or obj['entry_generation'] != self.entry_generation
                    or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}',obj['request_id']) is None
                    or type(obj['expected_pet']) is not dict
                    or (not unequip and type(obj['expected_item']) is not dict)):
                raise ValueError('无效或过期的宠物装备操作确认字段')
            if not self._pet_equipment_current(self.pet_equipment_context):
                raise ValueError('请等待重新入图')
            cached = self.pet_equipment_requests.get(obj['request_id'])
            if cached is not None:
                if cached['result']['kind'] != kind or not strict_equal(cached['intent'], obj):
                    raise ValueError('该编号已用于不同宠物装备操作确认')
                return deepcopy(cached['result'])
            if len(self.pet_equipment_requests) >= 256:
                raise ValueError('本次入图宠物装备操作请求已达上限')
            obj = deepcopy(obj)
            frozen = self._pet_equipment_selection(obj, unequip=unequip)

            def prepare():
                if unequip:
                    return PetUnequipIntent(obj['request_id'], obj['pocket_slot'], obj['equipment_slot'],
                        self.owner_pets, expected_pet=obj['expected_pet'],
                        expected_bag_slot=obj['expected_bag_slot'], inventory=frozen['inventory'],
                        gold=frozen['role']['gold'], sequence=self.skill_rx_seq,
                        entry_generation=self.entry_generation,
                        profile_id=frozen['profile']['configuration_profile'])
                return PetEquipmentIntent(obj['request_id'],obj['pocket_slot'],obj['equipment_slot'],
                    obj['bag_slot'],self.owner_pets,expected_pet=obj['expected_pet'],
                    expected_item=obj['expected_item'],inventory=frozen['inventory'],gold=frozen['role']['gold'],
                    sequence=self.skill_rx_seq,entry_generation=self.entry_generation,
                    profile_id=frozen['profile']['configuration_profile'])

            pure = prepare()
            receipt = dict(intent=deepcopy(obj), result=pure.public())
            operation = dict(frozen, pure=pure, receipt=receipt, context=self.pet_equipment_context,
                owner_context=self.owner_pet_context, character=self.world['player']['name'],
                write_started=False, observed_snapshot=deepcopy(frozen['snapshot']),
                observed_inventory=deepcopy(frozen['inventory']), observed_role=deepcopy(frozen['role']),
                sequence=self.skill_rx_seq)
            self.pet_equipment_pending = operation
            self.pet_equipment_requests[obj['request_id']] = receipt
            self._publish_pet_equipment(operation)

            def guard():
                if (not self._pet_equipment_operation_current(operation)
                        or self.pet_equipment_pending is not operation):
                    return False
                try:
                    self._pet_equipment_selection(obj, operation, unequip=unequip)
                    fresh = prepare()
                    if fresh.payload != pure.payload:
                        return False
                except (ValueError, KeyError, TypeError):
                    return False
                operation.update(pure=fresh, sequence=self.skill_rx_seq, write_started=True)
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload,guard),SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self._finish_pet_equipment(operation,'unconfirmed')
                    self._recover_pet_equipment(operation)
                if isinstance(error,asyncio.CancelledError):
                    raise
            if not self._pet_equipment_operation_current(operation):
                self._finish_pet_equipment(operation,'unconfirmed')
            if self.pet_equipment_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if receipt['result']['status'] == 'pending':
                        self._finish_pet_equipment(operation,'unconfirmed')
                        self._recover_pet_equipment(operation)
                self.task(expire())
            return deepcopy(receipt['result'])

    def observe_pet_equipment(self,body,before,after,gold_before,gold_after,*,inventory_before,inventory_after):
        operation = self.pet_equipment_pending
        if not self._pet_equipment_operation_current(operation) or not operation['write_started']:
            return
        if self.skill_rx_seq <= operation['sequence']:
            return
        try:
            snapshot = self._pet_equipment_ready()
            self._pet_equipment_other_idle(operation)
            role = self._equipment_expected_role(operation,body)
            if (type(before) is not PetLifecycle or type(after) is not PetLifecycle
                    or not strict_equal(before.snapshot(),operation['observed_snapshot'])
                    or not strict_equal(after.snapshot(),snapshot)
                    or not strict_equal(inventory_before,operation['observed_inventory'])
                    or not strict_equal(inventory_after,self.world['inventory'])
                    or not strict_equal(role,self.world['player'])
                    or not strict_equal(self._pet_equipment_identity(),operation['identity'])
                    or not strict_equal(self._pet_equipment_world_fields(),operation['world_fields'])):
                raise ValueError('宠物装备操作观察缺少连续完整前后像')
            status = operation['pure'].observe(body,before,after,self.epoch,self.skill_rx_seq,
                inventory_before=inventory_before,inventory_after=inventory_after,
                gold_before=gold_before,gold_after=gold_after)
        except (ValueError,KeyError,TypeError):
            self._finish_pet_equipment(operation,'conflict')
            self._recover_pet_equipment(operation)
            return
        operation.update(observed_snapshot=after.snapshot(), observed_inventory=deepcopy(inventory_after),
                         observed_role=role,sequence=self.skill_rx_seq)
        if status is not None:
            self._finish_pet_equipment(operation)
            if operation['receipt']['result']['status'] not in ('confirmed','rejected'):
                self._recover_pet_equipment(operation)
        else:
            operation['receipt']['result'] = operation['pure'].public()
            self._publish_pet_equipment(operation)

    def check_pet_equipment_continuity(self):
        operation = self.pet_equipment_pending
        if not self._pet_equipment_operation_current(operation) or not operation['write_started']:
            return
        try:
            snapshot = self._pet_equipment_ready()
            self._pet_equipment_other_idle(operation)
            if (not strict_equal(snapshot,operation['observed_snapshot'])
                    or not strict_equal(self.world['inventory'],operation['observed_inventory'])
                    or not strict_equal(self.world['player'],operation['observed_role'])
                    or not strict_equal(self._pet_equipment_identity(),operation['identity'])
                    or not strict_equal(self._pet_equipment_world_fields(),operation['world_fields'])):
                raise ValueError('宠物装备操作期间发生未观察的状态变化')
        except (ValueError,KeyError,TypeError):
            self._finish_pet_equipment(operation,'conflict')
            self._recover_pet_equipment(operation)
