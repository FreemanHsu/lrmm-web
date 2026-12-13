"""Ordinary equipment receipts; no retry, optimistic assets or save claims.

Feed each successfully reduced packet, with actual inventory/gold before and
after. Confirmed covers assets plus BC03, never all later pet effects.
"""
import asyncio
from copy import copy, deepcopy
import re
import struct

from client import ProtocolError
from equipment import equipment_event
from equipment_intent import EquipmentIntent
from equipment_profiles import ITEMS, hero_mask as verified_mask, profile as verified_profile
from pet_summon_session import SAFE_INTEGER, strict_equal
from shop_sale_session import ShopSaleSession

SEND_TIMEOUT = REPLY_TIMEOUT = 3
PROFILE_FIELDS = {'idx', 'type', 'maxCnt', 'require_level', 'require_type',
                  'require_value', 'equip_type', 'equip_part0', 'equip_part1',
                  'equip_part2', 'block_part0', 'block_part1', 'duration',
                  'duration_type', 'restrict_type', 'ech_type6', 'ech_typenum6',
                  'ech_x6', 'configuration_profile'}


class EquipmentSession(ShopSaleSession):
    def init_shop_purchase(self):
        self.equipment_pending = None
        self.equipment_requests = {}
        self.equipment_operation = None
        self.last_equipment_operation = None
        self._last_equipment_character = None
        self._equipment_context = None
        self._equipment_uncertain = False
        super().init_shop_purchase()

    def reset_shop_purchase_entry(self):
        self.invalidate_equipment()
        super().reset_shop_purchase_entry()
        self.equipment_requests = {}
        previous = self.last_equipment_operation
        character = self.world['player'].get('name')
        self.equipment_operation = (
            dict(deepcopy(previous), prior_session=True)
            if previous and type(character) is str and character
            and character == self._last_equipment_character else None)
        self._equipment_uncertain = False
        self._equipment_context = (self.epoch, self.client, self.world,
                                   getattr(self.client, 'zone', None), self.entry_generation)

    def _equipment_owned(self, context):
        return (context is not None and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3])

    def _equipment_current(self, context):
        return (self._equipment_owned(context) and self._equipment_context is context
                and self.entry_generation == context[4])

    def _equipment_operation_current(self, operation):
        return (operation is not None and self._equipment_current(operation['context'])
                and self.owner_pet_context is operation['owner_context']
                and self._owner_pet_current())

    def invalidate_shop_purchase(self):
        self.invalidate_equipment()
        super().invalidate_shop_purchase()

    def invalidate_equipment(self):
        operation = self.equipment_pending
        if operation is not None:
            self._finish_equipment(operation)
            # set_phase invalidates owner/generation before this synchronous hook.
            if (self._equipment_owned(operation['context'])
                    and not strict_equal(self.equipment_operation, operation['receipt']['result'])):
                self.equipment_operation = deepcopy(operation['receipt']['result'])
                self.emit('equipment_operation', operation=deepcopy(self.equipment_operation))
        self._equipment_context = None

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        if self.equipment_pending is not None or self._equipment_uncertain:
            raise ValueError('请等待装备结果重新同步；不要重复提交')

    def _equipment_other_idle(self):
        # Bypass only our own reservation; do not recurse into check_shop_idle.
        super().check_shop_purchase_idle()
        self.check_skill_idle()
        self.check_pet_summon_idle()
        self.check_pet_revive_idle()
        self.check_starter_reward_idle()
        if (self.shop_session.pending is not None or self.shop_session.uncertain
                or self.pending is not None or self.world['combat']['target']
                or self.inventory_intent is not None or self.world['pickup_pending']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _equipment_profile(self, item):
        """Internal production injection, never supplied by HTTP."""
        return None

    def _equipment_hero_mask(self, hero_type):
        return None

    def _ordinary_profile(self, item):
        profile = self._equipment_profile(item)
        if (type(item) is not int or item not in ITEMS or type(profile) is not dict
                or set(profile) != PROFILE_FIELDS
                or any(type(profile[k]) is not int for k in PROFILE_FIELDS - {'configuration_profile'})
                or profile['idx'] != item or profile['type'] != 1 or profile['maxCnt'] != 0
                or profile['duration'] != 0 or profile['duration_type'] != 0
                or profile['require_type'] != 0 or profile['require_value'] != 0
                or not 0 <= profile['require_level'] <= 255
                or not 0 <= profile['equip_type'] < 32
                # Bounded ordinary profile only: no restrict5 replacement path.
                or profile['restrict_type'] not in (0, 2, 14)
                or any(profile[k] != 0 for k in ('ech_type6', 'ech_typenum6', 'ech_x6'))
                or type(profile['configuration_profile']) is not str
                or not profile['configuration_profile'].strip()):
            return None
        slots = [profile[f'equip_part{i}'] for i in range(3)]
        blocks = [profile[f'block_part{i}'] for i in range(2)]
        allowed = [slot for slot in slots if slot != 0]
        if (not allowed or len(set(allowed)) != len(allowed)
                or any(not 0 <= slot <= 10 for slot in slots + blocks)):
            return None
        if not strict_equal(profile, verified_profile(item)):
            return None
        return deepcopy(profile)

    def _equipment_mask(self):
        hero_type = self.world['player'].get('type') if self.world else None
        mask = self._equipment_hero_mask(hero_type) if type(hero_type) is int else None
        return mask if type(mask) is int and mask == verified_mask(hero_type) else None

    @staticmethod
    def _wearable_for(mask, profile):
        # T387 and T1243 reviewed the legacy high-level profiles on type 0.
        # The new ordinary and beginner rows have independent four-type evidence.
        if profile['idx'] in (6162, 9003, 9004) and mask != verified_mask(0):
            return False
        return mask is not None and bool(mask & (1 << profile['equip_type']))

    def equipment_capabilities_view(self):
        items = {}
        mask = self._equipment_mask()
        for item in ITEMS:
            profile = self._ordinary_profile(item)
            if profile is not None:
                items[str(item)] = dict(item=item, required_level=profile['require_level'],
                    allowed_slots=[profile[f'equip_part{i}'] for i in range(3)
                                   if profile[f'equip_part{i}']], ordinary=True,
                    can_equip_type=self._wearable_for(mask, profile))
        return {'items': items}

    def equipment_operation_view(self):
        result = self.equipment_operation
        return (deepcopy(result) if result and
                (result['epoch'] == self.epoch or result.get('prior_session') is True) else None)

    def equipment_operations_view(self):
        return [deepcopy(receipt['result']) for receipt in self.equipment_requests.values()
                if receipt['result']['epoch'] == self.epoch]

    def _equipment_public(self, operation, status=None):
        result = operation['pure'].public()
        result['assets_status'] = result['status']
        if status is None:
            status = ('confirmed' if result['stats_observed'] else 'unconfirmed') if (
                result['status'] == 'assets_confirmed') else result['status']
        result['status'] = status
        return result

    def _publish_equipment(self, operation):
        if self._equipment_operation_current(operation):
            self.equipment_operation = deepcopy(operation['receipt']['result'])
            self.emit('equipment_operation', operation=deepcopy(self.equipment_operation))

    def _finish_equipment(self, operation, status='unconfirmed'):
        if operation['receipt']['result']['status'] != 'pending':
            return
        if status in ('conflict', 'unconfirmed'):
            operation['pure'].finish(status)
        operation['receipt']['result'] = self._equipment_public(operation, status)
        self._publish_equipment(operation)
        if self.equipment_pending is operation:
            self.last_equipment_operation = deepcopy(operation['receipt']['result'])
            self._last_equipment_character = operation['character']
            self.equipment_pending = None
            if status != 'confirmed':
                self._equipment_uncertain = True

    def _recover_equipment(self, operation):
        if not self._equipment_operation_current(operation):
            return
        context = operation['context']
        self.set_phase('reconnecting', reason='Equipment requires authoritative resync')
        if self._equipment_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    def _equipment_ready(self):
        if not self._equipment_current(self._equipment_context):
            raise ValueError('请等待重新入图')
        snapshot = self._sale_ready()
        motion = self.latest.get(0)
        if (self.motion_proof is not True or self.motion_attack_tainted is not False
                or not motion or motion.get('position_valid') is not True
                or motion.get('cell') != motion.get('target')):
            raise ValueError('请停止移动并等待服务器位置确认')
        return snapshot

    def _equipment_selection(self, kind, obj, frozen=None):
        snapshot = self._equipment_ready()
        self._equipment_other_idle()
        inventory = self.world['inventory']
        player = self.world['player']
        source = inventory['pocket' if kind == 'equip' else 'equipment'].get(
            str(obj['pocket_slot'] if kind == 'equip' else obj['equipment_slot']))
        profile = self._ordinary_profile(source['item']) if source else None
        if (profile is None or not strict_equal(source, obj['expected_item'])
                or source['count'] != 1 or source['duration'] != 0):
            raise ValueError('装备记录或普通装备配置不可用，请重新选择')
        allowed = [profile[f'equip_part{i}'] for i in range(3) if profile[f'equip_part{i}']]
        if obj['equipment_slot'] not in allowed:
            raise ValueError('该物品不能用于此装备位置')
        mask = self._equipment_mask() if kind == 'equip' else None
        if kind == 'equip':
            level = player.get('level')
            first = next((slot for slot in allowed if str(slot) not in inventory['equipment']), None)
            blocks = [profile[f'block_part{i}'] for i in range(2) if profile[f'block_part{i}']]
            # The verified bracelet and ring profiles have alternative slots. Ordinary
            # EquipItem checks and sets the requested slot only. SendEquipOff
            # clears both block flags but removes only its own item.
            if profile['equip_type'] in (24, 25):
                blocks = [obj['equipment_slot']]
            if first != obj['equipment_slot'] or any(str(slot) in inventory['equipment'] for slot in blocks):
                raise ValueError('装备位置已占用，请先脱下；不会自动交换')
            if type(level) is not int or not 0 <= level <= 65535 or level < profile['require_level']:
                raise ValueError('角色等级不足或尚未同步')
            if not self._wearable_for(mask, profile):
                raise ValueError('当前角色类型不能穿上该装备')
        result = dict(snapshot=snapshot, inventory=deepcopy(inventory), role=deepcopy(player),
                      profile=profile, mask=mask)
        if frozen is not None and any(not strict_equal(result[k], frozen[k]) for k in result):
            raise ValueError('装备、角色或宠物状态已变化，请重新选择')
        return result

    async def equip_item(self, obj):
        return await self._equipment_action('equip', obj)

    async def unequip_item(self, obj):
        return await self._equipment_action('unequip', obj)

    async def _equipment_action(self, kind, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id', 'equipment_slot', 'expected_item'}
            if kind == 'equip':
                fields.add('pocket_slot')
            if (type(obj) is not dict or set(obj) != fields
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or type(obj['equipment_slot']) is not int or not 1 <= obj['equipment_slot'] <= 10
                    or kind == 'equip' and (type(obj['pocket_slot']) is not int or not 0 <= obj['pocket_slot'] < 80)
                    or type(obj['expected_item']) is not dict or not strict_equal(obj, obj)):
                raise ValueError('无效或过期的装备确认字段')
            if not self._equipment_current(self._equipment_context):
                raise ValueError('请等待重新入图')
            cached = self.equipment_requests.get(obj['request_id'])
            intent = dict(kind=kind, **deepcopy(obj))
            if cached is not None:
                if not strict_equal(cached['intent'], intent):
                    raise ValueError('装备编号已用于不同确认')
                return deepcopy(cached['result'])
            if len(self.equipment_requests) >= 256:
                raise ValueError('本次入图装备请求已达上限，请重新登录')
            self.check_shop_idle()
            obj = deepcopy(obj)
            frozen = self._equipment_selection(kind, obj)

            def prepare():
                return EquipmentIntent(kind, obj['request_id'], obj['epoch'],
                    actor=frozen['role']['entity_id'], pocket_slot=obj.get('pocket_slot'),
                    equipment_slot=obj['equipment_slot'], inventory=frozen['inventory'],
                    sequence=self.skill_rx_seq)

            pure = prepare()
            receipt = dict(intent=intent, result=None)
            operation = dict(frozen, pure=pure, receipt=receipt,
                context=self._equipment_context, owner_context=self.owner_pet_context,
                character=self.world['player'].get('name'), write_started=False,
                observed_inventory=deepcopy(frozen['inventory']), observed_role=deepcopy(frozen['role']),
                observed_pets=copy(self.owner_pets), sequence=self.skill_rx_seq)
            receipt['result'] = self._equipment_public(operation)
            self.equipment_pending = operation
            self.equipment_requests[obj['request_id']] = receipt
            self._publish_equipment(operation)

            def guard():
                if not self._equipment_operation_current(operation) or self.equipment_pending is not operation:
                    return False
                try:
                    self._equipment_selection(kind, obj, operation)
                    operation['pure'] = prepare()
                except ValueError:
                    return False
                operation['sequence'] = self.skill_rx_seq
                operation['write_started'] = True
                return True

            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as error:
                if receipt['result']['status'] == 'pending':
                    self._finish_equipment(operation)
                    self._recover_equipment(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._equipment_operation_current(operation):
                self._finish_equipment(operation)
            if self.equipment_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if receipt['result']['status'] == 'pending':
                        self._finish_equipment(operation)
                        self._recover_equipment(operation)
                self.task(expire())
            return deepcopy(receipt['result'])

    def _equipment_expected_role(self, operation, body):
        """Replay decoded authoritative role values, never predict effects."""
        role = deepcopy(operation['observed_role'])
        if body[0] == 0xbc and len(body) > 1 and body[1] == 3:
            if len(body) != 33:
                raise ValueError('Invalid character stats')
            stats = list(struct.unpack_from('<14H', body, 2))
            role.update(stats=stats, free_points=int.from_bytes(body[30:32], 'little'),
                        budget=body[32], hp=stats[10], max_hp=stats[12])
        elif body[0] == 0xbd and len(body) > 1 and body[1] == 3:
            if len(body) != 5 or body[2] >= 14:
                raise ValueError('Invalid character stat delta')
            index, value = body[2], int.from_bytes(body[3:5], 'little')
            if 'stats' in role:
                role['stats'][index] = value
            if index == 10:
                role['hp'] = value
            elif index == 12:
                role['max_hp'] = value
        elif body[0] in (0x8a, 0x8b):
            event = equipment_event(body)
            if event['actor'] == role['entity_id']:
                role['appearance'] = event['appearance']
        return role

    def observe_equipment(self, body, *, inventory_before, inventory_after, gold_before, gold_after):
        operation = self.equipment_pending
        if not self._equipment_operation_current(operation) or not operation['write_started']:
            return
        if self.skill_rx_seq <= operation['sequence']:
            return
        try:
            snapshot = self._equipment_ready()
            self._equipment_other_idle()
            role = self._equipment_expected_role(operation, body)
            pets = copy(operation['observed_pets'])
            if body[0] in (0xbc, 0xbd) and len(body) > 1 and body[1] < 3:
                pets.apply(body, self.epoch, self.skill_rx_seq)
            if (type(gold_before) is not int or type(gold_after) is not int
                    or gold_before != operation['role']['gold'] or gold_after != gold_before
                    or not strict_equal(role, self.world['player'])
                    or not strict_equal(pets.snapshot(), snapshot)
                    or not strict_equal(inventory_before, operation['observed_inventory'])
                    or not strict_equal(inventory_after, self.world['inventory'])):
                raise ValueError('Unexpected equipment asset or owner change')
            outcome = operation['pure'].observe(body, self.epoch, self.skill_rx_seq,
                inventory_before=inventory_before, inventory_after=inventory_after)
        except ValueError:
            outcome = 'conflict'
        else:
            operation.update(observed_inventory=deepcopy(inventory_after), observed_role=role,
                             observed_pets=pets, sequence=self.skill_rx_seq)
        if outcome:
            status = self._equipment_public(operation)['status'] if outcome == 'assets_confirmed' else outcome
            self._finish_equipment(operation, status)
            if status != 'confirmed':
                self._recover_equipment(operation)
        else:
            operation['receipt']['result'] = self._equipment_public(operation)
            self._publish_equipment(operation)

    def check_equipment_continuity(self):
        operation = self.equipment_pending
        if not self._equipment_operation_current(operation) or not operation['write_started']:
            return
        try:
            snapshot = self._equipment_ready()
            self._equipment_other_idle()
            if (not strict_equal(snapshot, operation['observed_pets'].snapshot())
                    or not strict_equal(self.world['player'], operation['observed_role'])
                    or not strict_equal(self.world['inventory'], operation['observed_inventory'])):
                raise ValueError('Unobserved equipment state change')
        except ValueError:
            self._finish_equipment(operation, 'conflict')
            self._recover_equipment(operation)
