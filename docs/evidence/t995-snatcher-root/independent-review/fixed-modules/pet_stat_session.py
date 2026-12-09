"""Own active pet consumables, using the shared economic sender and recovery.

Only successful OwnerPet application can attribute a BD to a generation. Full
snapshots, life changes and reconnection never acknowledge an old consumption.
"""
from copy import copy, deepcopy

from pet_control import parse_pet_control
from pet_stat_consumables import PetStatItemUse, pet_consumable_profiles, pet_stat_use_request
from pet_summon_session import SAFE_INTEGER, strict_equal


def capabilities():
    fields = ('profile_id', 'item', 'name', 'target', 'quantity', 'stat_index',
              'stat', 'maximum_stat', 'amount', 'client_delay_ms')
    return {'profiles': [{k: p[k] for k in fields} for p in pet_consumable_profiles()]}


def _owner_assets(player):
    result = deepcopy(player)
    # Natural HP/MP replies are not economic changes. All other character data
    # (including status, maxima, gold, equipment and identity) remains frozen.
    result.pop('hp', None)
    result.pop('mp', None)
    result.pop('received_ms', None)
    result['stats'][10:12] = [None, None]
    return result


class PetStatItemSession:
    def _pet_stat_active(self):
        operation = self.inventory_intent
        return (operation if isinstance(operation, PetStatItemUse)
                and self.inventory_requests.get(operation.request_id, {}).get('status') == 'pending'
                else None)

    def _pet_stat_bound(self, operation):
        c = operation._gateway_pet_context
        return (self.epoch == c[0] and self.client is c[1] and self.world is c[2]
                and getattr(self.client, 'zone', None) is c[3]
                and self.entry_generation == c[4])

    def _pet_stat_current(self, operation):
        return (self._pet_stat_bound(operation)
                and self.owner_pet_context is operation._gateway_pet_context[5]
                and self._owner_pet_current()
                and strict_equal(getattr(self.client, 'character', None), operation._gateway_pet_frozen['character'])
                and all(strict_equal(self.world['player'].get(k), operation._gateway_pet_frozen['owner'].get(k))
                        for k in ('name', 'type', 'entity_id')))

    def _pet_stat_idle(self, operation=None):
        self.check_skill_idle()
        self.check_shop_idle()
        if (self.inventory_intent is not operation or self.world['pickup_pending']
                or self.pending is not None or self.world['combat']['target']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _pet_stat_target(self, target):
        record = self.owner_pets.snapshot()['records'].get(f"0:{target['slot']}")
        if record is None:
            raise ValueError('目标宠物已移除')
        view = record['projection']['view']
        identity = dict(slot=view['slot'], generation=record['generation'], resource=view['resource'])
        stats = view['stats']
        status = view.get('status', view.get('variant'))
        if (not strict_equal(identity, target) or view['storage'] != 0
                or record['projection']['stats_current'] is not True
                or type(stats) is not list or len(stats) != 14
                or any(type(v) is not int or not 0 <= v <= 65535 for v in stats)
                or type(status) is not int or status != 0
                or not strict_equal(status, view.get('variant'))
                or not 0 <= stats[10] <= stats[12] or stats[12] == 0
                or not 0 <= stats[11] <= stats[13]
                or view['hp'] != stats[10] or view['max_hp'] != stats[12]):
            raise ValueError('目标宠物身份、状态或完整属性已变化')
        return dict(status=status, hp=stats[10], mp=stats[11],
                    max_hp=stats[12], max_mp=stats[13])

    def _pet_stat_snapshot(self):
        self._pet_summon_ready()
        snapshot = self._skill_allocation_ready()
        player = self.world['player']
        selected = getattr(self.client, 'character', {}) or {}
        stats = player.get('stats')
        if (self.inventory_history_owner() is None
                or not strict_equal(selected.get('type'), player.get('type'))
                or type(stats) is not list or len(stats) != 14
                or any(type(v) is not int or not 0 <= v <= 65535 for v in stats)
                or not 0 < stats[10] <= stats[12] or stats[11] > stats[13]
                or player['hp'] != stats[10] or player['max_hp'] != stats[12]
                or 'status' in player and (type(player['status']) is not int or player['status'] != 0)):
            raise ValueError('主人身份或生命属性尚未完整同步')
        return dict(pets=snapshot, inventory=deepcopy(self.world['inventory']),
                    owner=_owner_assets(player), character=deepcopy(selected),
                    skills=deepcopy(self.world['skills']), points=self.world['skill_points'],
                    entry_map=self.world['map'],
                    techniques=deepcopy(self.world.get('synthesis_techniques')))

    async def use_pet_stat_inventory(self, obj):
        async with self.request_lock:
            if (type(obj) is not dict or set(obj) != {'epoch', 'request_id', 'source_slot',
                    'expected', 'target', 'expected_pet'}
                    or type(obj['epoch']) is not int or not 0 <= obj['epoch'] <= SAFE_INTEGER
                    or obj['epoch'] != self.epoch):
                raise ValueError('无效或过期的宠物药品确认字段')
            obj = deepcopy(obj)
            operation = PetStatItemUse(obj['request_id'], obj['source_slot'], obj['expected'],
                target=obj['target'], pet=obj['expected_pet'], barrier=self.skill_rx_seq)
            if not strict_equal(obj, obj):
                raise ValueError('无效宠物药品确认字段')
            old = self.inventory_requests.get(operation.request_id)
            if old is not None:
                expected = operation.public()
                if any(not strict_equal(old.get(k), expected[k]) for k in
                       ('kind', 'request_id', 'source_slot', 'item', 'target', 'pet_before')):
                    raise ValueError('操作编号已用于另一请求')
                return deepcopy(old)
            history = self._inventory_previous
            if history and history[1]['operation']['request_id'] == operation.request_id:
                raise ValueError('历史物品操作编号不能用于新的发送')
            if len(self.inventory_requests) >= 256:
                raise ValueError('本次会话操作较多，请重新登录后继续')
            frozen = self._pet_stat_snapshot()
            self._pet_stat_idle()
            if (not strict_equal(frozen['inventory']['pocket'].get(str(obj['source_slot'])), obj['expected'])
                    or not strict_equal(self._pet_stat_target(obj['target']), obj['expected_pet'])):
                raise ValueError('源物品或目标宠物属性已变化，请重新选择')
            operation._gateway_pet_context = (self.epoch, self.client, self.world,
                self.client.zone, self.entry_generation, self.owner_pet_context)
            operation._gateway_pet_frozen = frozen
            operation._gateway_pet_sequence = self.skill_rx_seq
            self.prepare_stat_item_delay(operation)
            return await self.submit_economic(operation, pet_stat_use_request(obj['source_slot'], obj['target']['slot']))

    def pet_stat_item_writable(self, operation):
        if not self._pet_stat_current(operation):
            return False
        try:
            self._pet_stat_idle(operation)
            return (self.stat_delay_writable(operation)
                    and strict_equal(self._pet_stat_snapshot(), operation._gateway_pet_frozen)
                    and strict_equal(self._pet_stat_target(operation.public()['target']),
                                     operation.public()['pet_before']))
        except ValueError:
            return False

    def _pet_stat_finish(self, operation, outcome):
        if not self._pet_stat_bound(operation):
            # Detach without interrupting the replacement transport. Only the
            # still-owned old world may retain this operation's terminal receipt.
            operation.finish('unconfirmed')
            c = operation._gateway_pet_context
            if (self.inventory_intent is operation and self.epoch == c[0]
                    and self.world is c[2]):
                self.finish_inventory('unconfirmed')
            return
        self.finish_inventory(outcome or 'pending')
        if outcome in ('unconfirmed', 'conflict'):
            self.reconcile_inventory()

    def _pet_stat_observing(self):
        operation = self._pet_stat_active()
        if operation is None:
            return None
        if not self._pet_stat_current(operation):
            self._pet_stat_finish(operation, 'unconfirmed')
            return None
        try:
            self._pet_summon_ready()
            self._pet_stat_target(operation.public()['target'])
        except ValueError:
            self._pet_stat_finish(operation, 'unconfirmed')
            return None
        if (not getattr(operation, '_gateway_write_gate_passed', False)
                or self.skill_rx_seq <= operation._gateway_rx_floor):
            return None
        return operation

    def _pet_stat_consistent(self, operation, **updates):
        self._pet_stat_idle(operation)
        expected = dict(operation._gateway_pet_frozen, **updates)
        if not strict_equal(self._pet_stat_snapshot(), expected):
            raise ValueError('宠物药品期间出现未归属资产变化')

    def observe_pet_stat_inventory(self, slot=None, full=False):
        operation = self._pet_stat_active()
        if operation is None or self.skill_rx_seq <= operation._gateway_pet_sequence and not full:
            return
        if full:
            self._pet_stat_finish(operation, 'unconfirmed')
            return
        operation = self._pet_stat_observing()
        if operation is None:
            return
        try:
            inventory = deepcopy(operation._gateway_pet_frozen['inventory'])
            key = str(operation.source)
            pocket = self.world['inventory']['pocket']
            # Only this actual source85 may replace the frozen source row.
            if slot == operation.source:
                if key in pocket:
                    inventory['pocket'][key] = deepcopy(pocket[key])
                else:
                    inventory['pocket'].pop(key, None)
            self._pet_stat_consistent(operation, inventory=inventory)
            outcome = operation.observe_source(pocket, slot, self.skill_rx_seq, opcode=0x85)
            operation._gateway_pet_frozen['inventory'] = inventory
            operation._gateway_pet_sequence = self.skill_rx_seq
        except ValueError:
            outcome = 'conflict'
        self._pet_stat_finish(operation, outcome)

    def observe_pet_stat_owner(self, body, before, after):
        operation = self._pet_stat_active()
        if operation is None or self.skill_rx_seq <= operation._gateway_pet_sequence:
            return
        if body[0] in (0x67, 0xBC):
            self._pet_stat_finish(operation, 'unconfirmed')
            return
        if not self._pet_stat_current(operation):
            self._pet_stat_finish(operation, 'unconfirmed')
            return
        try:
            self._pet_stat_target(operation.public()['target'])
        except ValueError:
            self._pet_stat_finish(operation, 'unconfirmed')
            return
        written = (getattr(operation, '_gateway_write_gate_passed', False)
                   and self.skill_rx_seq > operation._gateway_rx_floor)
        try:
            if (not strict_equal(before.snapshot(), operation._gateway_pet_frozen['pets'])
                    or after is not self.owner_pets or after.snapshot()['last_sequence'] != self.skill_rx_seq):
                raise ValueError('Missing current applied owner-pet observation')
            parsed = parse_pet_control(body)
            if parsed['opcode'] != 0xBD or parsed['index'] not in (10, 11):
                raise ValueError('Unexpected pet asset change')
            candidate = copy(before)
            candidate.apply(body, self.epoch, self.skill_rx_seq)
            pets = candidate.snapshot()
            if not strict_equal(pets, after.snapshot()):
                raise ValueError('Owner-pet application does not match the actual BD')
            self._pet_stat_consistent(operation, pets=pets)
            # Identity comes from the applied current lifecycle, never HTTP.
            row = pets['records'][f"0:{parsed['active_slot']}"]
            view = row['projection']['view']
            target = dict(slot=view['slot'], generation=row['generation'], resource=view['resource'])
            operation._gateway_pet_frozen['pets'] = pets
            operation._gateway_pet_sequence = self.skill_rx_seq
            # Queued natural replies update the frozen lifecycle but are never
            # ACKs. The write guard still checks exact selected HP/MP before use.
            if not written:
                return
            outcome = operation.observe_pet_stat(self.world['inventory']['pocket'], target,
                parsed['index'], parsed['value'], self.skill_rx_seq, opcode=0xBD)
        except ValueError:
            if not written:
                return  # The real write guard will reject the changed preimage.
            outcome = 'conflict'
        self._pet_stat_finish(operation, outcome)

    def check_pet_stat_continuity(self):
        operation = self._pet_stat_observing()
        if operation is None:
            return
        try:
            self._pet_stat_idle(operation)
            self._pet_stat_consistent(operation)
        except ValueError:
            self._pet_stat_finish(operation, 'conflict')
