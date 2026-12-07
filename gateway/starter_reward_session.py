"""First-grant owner adapter. Integrate the documented hooks before enabling API.

Only this adapter sends choice2, once, behind a synchronous durable write guard.
All packet hooks run AFTER successful authoritative reducers and BEFORE awaits.
No timeout, recovery, read, or lifecycle hook sends a business packet.
"""
import asyncio
from copy import deepcopy
import re

from gameplay import inventory_delta
from movement_guard import reported_near
from npc import npc_request
from owner_pet_session import _rows
from pet_summon_session import strict_equal
from pet_view import PetView
from quest_state import parse_nickname_update, parse_quest_update
from shop_session import ShopSession
from starter_reward_configuration import load_starter_configuration
from starter_reward_journal import StarterRewardJournal, MAX_COUNTER
from starter_reward_snapshot import PROFILE, canonical_baseline, character_baseline

SEND_TIMEOUT = 3
SOURCE_TIMEOUT = 30  # Local observation budget, not a game rule or A7 timeout.
_FIELDS = {'epoch', 'request_id', 'profile', 'npc_key', 'expected_resource',
           'revision', 'baseline_digest'}


def _envelope(value):
    if type(value) is not dict or set(value) != _FIELDS:
        raise ValueError('Invalid starter reward fields')
    for key in ('epoch', 'revision'):
        if type(value[key]) is not int or not 1 <= value[key] <= MAX_COUNTER:
            raise ValueError('Invalid starter reward counter')
    if (type(value['request_id']) is not str
            or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value['request_id']) is None
            or type(value['profile']) is not str or value['profile'] != PROFILE
            or type(value['npc_key']) is not str
            or re.fullmatch(r'5:(?:[0-9]|[1-5][0-9]|6[0-3])', value['npc_key']) is None
            or type(value['expected_resource']) is not int or value['expected_resource'] != 383
            or type(value['baseline_digest']) is not str
            or re.fullmatch(r'[0-9a-f]{64}', value['baseline_digest']) is None):
        raise ValueError('Invalid starter reward intent')
    return deepcopy(value)


class StarterRewardSession:
    def init_starter_reward_session(self, path, *, directory=None):
        """Owner-only fixed program path; never pass a path from HTTP input."""
        self.starter_reward_journal = None
        self._starter_reward_registry = None
        self._starter_reward_namespaced = directory is not None
        self._starter_reward_bound_identity = None
        self._starter_reward_faults = {}
        self._starter_reward_character_operations = {}
        self._starter_reward_configuration = None
        self._starter_reward_operation = None
        self._starter_reward_post_entry = None
        self._starter_reward_reentry_client = None
        self._starter_reward_fault = None
        self._starter_reward_init_error = None
        try:
            if directory is None:
                self.starter_reward_journal = StarterRewardJournal(path)
            else:
                from starter_reward_registry import StarterRewardRegistry
                self._starter_reward_registry = StarterRewardRegistry(path, directory)
        except (ValueError, OSError):
            self._starter_reward_init_error = 'storage_unavailable'
        try:
            self._starter_reward_configuration = load_starter_configuration()
        except (ValueError, OSError):
            if self._starter_reward_init_error is None:
                self._starter_reward_init_error = 'configuration_unavailable'

    @property
    def starter_reward_epoch_high_water(self):
        journal = self._starter_reward_registry or self.starter_reward_journal
        return journal.epoch_high_water if journal is not None else 0

    def current_starter_baseline(self):
        factory = character_baseline if self._starter_reward_namespaced else canonical_baseline
        return factory(self.current_starter_snapshot())

    @staticmethod
    def _starter_reward_identity_key(identity):
        return None if identity is None else tuple(identity.get(k) for k in ('slot', 'name', 'type'))

    def _starter_reward_bound(self):
        return (not self._starter_reward_namespaced or
                strict_equal(self._starter_reward_bound_identity, self._starter_reward_identity()))

    def _starter_reward_bind(self, *, create=False):
        """Bind only after accepted66; create only after a valid action baseline."""
        if not self._starter_reward_namespaced:
            return self.starter_reward_journal
        registry = self._starter_reward_registry
        if registry is None or registry.faulted:
            raise ValueError('Starter namespace storage unavailable')
        identity = self._starter_reward_identity()
        if identity is None:
            raise ValueError('No selected starter character')
        if not self._starter_reward_bound():
            old_key = self._starter_reward_identity_key(self._starter_reward_bound_identity)
            self._starter_reward_faults[old_key] = self._starter_reward_fault
            self._starter_reward_character_operations[old_key] = self._starter_reward_operation
            self._starter_reward_fault = self._starter_reward_faults.get(
                self._starter_reward_identity_key(identity))
            self._starter_reward_operation = self._starter_reward_character_operations.get(
                self._starter_reward_identity_key(identity))
            self._starter_reward_post_entry = None
            self._starter_reward_reentry_client = None
            self.starter_reward_journal = None
            self._starter_reward_bound_identity = deepcopy(identity)
        self.starter_reward_journal = registry.journal(identity, create=create)
        return self.starter_reward_journal

    def _starter_reward_operation_current(self, operation):
        return (self._starter_reward_operation is operation
                and self._starter_reward_current(operation['context'])
                and operation['journal'] is self.starter_reward_journal
                and strict_equal(operation['identity'], self._starter_reward_identity()))

    def _starter_reward_context(self):
        return (self.epoch, self.client, self.world,
                getattr(self.client, 'zone', None), self.entry_generation)

    def _starter_reward_current(self, context):
        return (context is not None and type(self.epoch) is int
                and type(self.entry_generation) is int
                and self.epoch == context[0] and self.client is context[1]
                and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3]
                and self.entry_generation == context[4])

    def _starter_reward_identity(self):
        character = getattr(self.client, 'character', None)
        if type(character) is not dict:
            return None
        return {key: character.get(key) for key in ('slot', 'name', 'type')}

    def _starter_reward_fail(self, reason, operation=None):
        if operation is not None and (operation['journal'] is not self.starter_reward_journal
                or not strict_equal(operation['identity'], self._starter_reward_identity())):
            self._starter_reward_faults[self._starter_reward_identity_key(operation['identity'])] = reason
            return
        if self._starter_reward_fault is None:
            self._starter_reward_fault = reason
            self.emit('starter_reward_unavailable', reason=reason)

    def advance_starter_reward_epoch(self):
        """After owner assigns an epoch; failure must not interrupt lifecycle."""
        journal = self._starter_reward_registry or self.starter_reward_journal
        if journal is None or journal.faulted:
            return False
        try:
            journal.advance_epoch(self.epoch)
        except (Exception, asyncio.CancelledError):
            self._starter_reward_fail('storage_unavailable')
            return False
        return True

    def check_starter_reward_idle(self):
        journal = self.starter_reward_journal
        if self._starter_reward_namespaced:
            registry = self._starter_reward_registry
            if (registry is None or registry.faulted or not self._starter_reward_bound()
                    or self._starter_reward_fault is not None):
                raise ValueError('首次奖励角色记录待同步或存储不可用')
            if journal is None:
                return  # A never-registered character has no pending reward.
        if (journal is None or self._starter_reward_fault is not None
                or journal.state()['blocks_actions']):
            raise ValueError('首次奖励结果待同步或存储不可用；仅可同步、退出和重新登录')

    def _starter_reward_other_idle(self):
        # Deliberately bypass the owner's common gate (which includes US).
        self.check_skill_idle()
        ShopSession.check_shop_idle(self)
        self.check_pet_summon_idle()
        self.check_pet_revive_idle()
        if (self.pending is not None or self.inventory_intent is not None
                or self.world['pickup_pending'] or self.world['combat']['target']
                or self.dialog_session.pending is not None or self.dialog_session.uncertain):
            raise ValueError('请先结束移动、战斗、物品或NPC未决操作')

    def _starter_reward_ready(self):
        if (self.phase != 'online' or self.ready is not True or self.loaded is not True
                or not self.world or self.client is None
                or getattr(self.client, 'zone', None) is None
                or type(self.epoch) is not int or type(self.entry_generation) is not int):
            raise ValueError('请等待当前角色完整入图')
        player = self.world['player']
        hp, maximum = player.get('hp'), player.get('max_hp')
        if (type(hp) is not int or type(maximum) is not int
                or not 0 < hp <= maximum <= 65535 or player.get('status') == 1):
            raise ValueError('角色生命状态未知或已死亡')

    def _starter_reward_entity(self, key, captured=None):
        entity = self.world['entities'].get(key)
        if (type(entity) is not dict or type(entity.get('kind')) is not int
                or entity['kind'] != 5 or type(entity.get('id')) is not int
                or key != '5:' + str(entity['id']) or not 0 <= entity['id'] <= 63
                or type(entity.get('resource')) is not int or entity['resource'] != 383
                or self.world['map'] != '130' or entity.get('status') == 1
                or captured is not None and entity is not captured['entity']):
            raise ValueError('首次奖励NPC身份已变化')
        cell = entity.get('cell')
        if (type(cell) is not list or len(cell) != 2
                or any(type(n) is not int or not 0 <= n <= 255 for n in cell)
                or not 0 <= cell[0] < self.width or not 0 <= cell[1] < self.height
                or captured is not None and cell != captured['cell']
                or self.motion_proof is not True or self.motion_attack_tainted is not False
                or not reported_near(self.latest.get(0), cell, 16,
                                     self.flags, self.width, self.height)):
            raise ValueError('请靠近首次奖励NPC并等待服务器位置确认')
        return entity

    def _starter_reward_candidate(self):
        if self._starter_reward_init_error or self._starter_reward_fault:
            raise ValueError('首次奖励证据或存储不可用')
        self.check_starter_reward_idle()
        state = self.starter_reward_journal.state() if self.starter_reward_journal is not None else {
            'epoch_high_water': self.starter_reward_epoch_high_water,
            'tombstone': None, 'uncertain_mark': None}
        if (self._starter_reward_namespaced
                and self._starter_reward_registry.is_legacy(self._starter_reward_identity())):
            raise ValueError('历史首次奖励记录仅供核对，不能重新领取')
        if type(self.epoch) is not int or self.epoch < state['epoch_high_water']:
            raise ValueError('当前会话低于首次奖励耐久水位')
        if state['tombstone'] is not None or state['uncertain_mark'] is not None:
            raise ValueError('首次奖励已经可能发送，禁止重领')
        self._starter_reward_ready()
        self._starter_reward_other_idle()
        flow, dialog = self.dialog_session, self.dialog_session.dialog
        if (type(dialog) is not dict or type(dialog.get('npc')) is not int
                or type(dialog.get('resource')) is not int or dialog['resource'] != 383
                or type(dialog.get('revision')) is not int or dialog['revision'] != flow.revision
                or not 1 <= dialog['revision'] <= MAX_COUNTER
                or type(dialog.get('options')) is not list
                or any(type(row) is not dict or type(row.get('id')) is not int
                       for row in dialog['options'])
                or sum(type(row) is dict and type(row.get('id')) is int and row['id'] == 2
                       for row in dialog['options']) != 1):
            raise ValueError('请先打开当前NPC的原始奖励菜单')
        key = '5:' + str(dialog['npc'])
        entity = self._starter_reward_entity(key)
        baseline = self.current_starter_baseline()
        candidate = dict(epoch=self.epoch, profile=PROFILE, npc_key=key,
                         expected_resource=383, revision=dialog['revision'],
                         baseline_digest=baseline['digest'])
        return candidate, baseline, entity

    def starter_reward_summary(self):
        journal = self.starter_reward_journal
        state = journal.state() if journal is not None else None
        operations = [] if state is None else [receipt for receipt in state['operations']
                     if strict_equal(receipt['identity'], self._starter_reward_identity())]
        reason = self._starter_reward_init_error or self._starter_reward_fault
        registry = self._starter_reward_registry
        unavailable = (registry is None or registry.faulted) if self._starter_reward_namespaced else journal is None
        if reason is None and (unavailable or state is not None and state['storage_fault']):
            reason = 'storage_unavailable'
        if not self._starter_reward_bound():
            operations = []
            reason = reason or 'candidate_unavailable'
        if reason is None and state is not None and (state['tombstone'] is not None or state['uncertain_mark'] is not None):
            reason = 'profile_already_attempted'
        candidate = None
        if reason is None:
            try:
                candidate = self._starter_reward_candidate()[0]
            except ValueError:
                reason = 'candidate_unavailable'
        return dict(profile=PROFILE, available=candidate is not None, reason=reason,
                    candidate=candidate, operations=operations,
                    storage_fault=unavailable or journal is not None and journal.faulted,
                    revision=0 if state is None else state['revision'])

    def _starter_reward_publish(self):
        self.emit('starter_reward', state=self.starter_reward_summary())

    async def starter_reward_action(self, obj):
        obj = _envelope(obj)
        async with self.request_lock:
            journal = self.starter_reward_journal
            if not self._starter_reward_bound() and not (self.phase == 'offline' and self.client is None):
                raise ValueError('首次奖励角色归属已改变')
            if journal is None and not self._starter_reward_namespaced:
                raise ValueError('首次奖励存储不可用')
            # Compare the ORIGINAL envelope before any current epoch/menu gate.
            previous = next((r for r in ([] if journal is None else journal.state()['operations'])
                             if r['request_id'] == obj['request_id']), None)
            if previous is not None:
                if not strict_equal(previous['intent'], obj):
                    raise ValueError('首次奖励编号已用于不同确认')
                return previous
            candidate, baseline, entity = self._starter_reward_candidate()
            if not strict_equal(candidate, {k: v for k, v in obj.items() if k != 'request_id'}):
                raise ValueError('首次奖励选择已变化，请重新确认')
            if journal is None:
                try:
                    journal = self._starter_reward_bind(create=True)
                except (ValueError, OSError):
                    self._starter_reward_fail('storage_unavailable')
                    raise
            request = dict(request_id=obj['request_id'], epoch=self.epoch,
                           entry_generation=self.entry_generation, menu_revision=obj['revision'],
                           choice=2, npc=dict(id=entity['id'], resource=383, map='130',
                                             cell=list(entity['cell'])))
            journal.prepare(request, baseline, self._starter_reward_configuration['manifest'])
            operation = dict(request_id=obj['request_id'], context=self._starter_reward_context(),
                             journal=journal, identity=deepcopy(self._starter_reward_identity()),
                             baseline=baseline, entity=entity, cell=list(entity['cell']),
                             key=obj['npc_key'], flow=self.dialog_session,
                             menu=deepcopy(self.dialog_session.dialog), closed_revision=None,
                             source_reason=None, destination_entry=None)
            self._starter_reward_operation = operation
            self._starter_reward_close_menu()
            operation['closed_revision'] = self.dialog_session.revision
            # Own the coroutine before yielding; HTTP waiter cancellation never
            # reaches it. Owner shutdown may still cancel self.tasks normally.
            operation['task'] = self.task(self._starter_reward_send(operation))
            self._starter_reward_publish()
        return await asyncio.shield(operation['task'])

    def _starter_reward_close_menu(self):
        self.dialog_session.close()

    def _starter_reward_guard(self, operation):
        if not self._starter_reward_operation_current(operation):
            return False
        journal = operation['journal']
        if self._starter_reward_fault is not None or journal.faulted:
            return False
        try:
            self._starter_reward_ready()
            self._starter_reward_other_idle()
            self._starter_reward_entity(operation['key'], operation)
            flow = operation['flow']
            if (self.dialog_session is not flow or flow.dialog is not None
                    or type(flow.revision) is not int or flow.revision != operation['closed_revision']
                    or not strict_equal(self.current_starter_baseline(), operation['baseline'])
                    or type(self.skill_rx_seq) is not int or not 0 <= self.skill_rx_seq <= MAX_COUNTER
                    or journal.get(operation['request_id'])['delivery']['state'] != 'prepared'):
                return False
        except ValueError:
            return False
        # No await, publication, callback, or additional validation after fsync.
        journal.mark_may_have_sent(operation['request_id'], self.skill_rx_seq)
        return True

    async def _starter_reward_send(self, operation):
        journal, identity = operation['journal'], operation['request_id']
        try:
            await asyncio.wait_for(operation['context'][1].send_guarded(
                npc_request(operation['menu']['npc'], 2),
                lambda: self._starter_reward_guard(operation)), SEND_TIMEOUT)
        except (Exception, asyncio.CancelledError) as error:
            self._starter_reward_finish_source(operation, 'cancelled' if isinstance(error, asyncio.CancelledError)
                                        else 'send_failed')
            if isinstance(error, asyncio.CancelledError):
                raise
            self._starter_reward_recover(operation)
        else:
            if journal.get(identity)['source']['state'] == 'observing':
                self.task(self._starter_reward_expire(operation))
        if self._starter_reward_operation_current(operation):
            self._starter_reward_publish()
        return journal.get(identity)

    def _starter_reward_finish_source(self, operation, reason):
        journal, identity = operation['journal'], operation['request_id']
        operation['source_reason'] = operation['source_reason'] or reason
        if journal.faulted:
            self._starter_reward_fail('storage_unavailable', operation)
            return
        receipt = journal.get(identity)
        try:
            if receipt['delivery']['state'] == 'prepared':
                journal.mark_not_sent(identity, 'cancelled' if reason == 'cancelled' else 'guard_rejected')
            elif receipt['source']['state'] == 'observing':
                journal.seal_source(identity, reason)
        except (Exception, asyncio.CancelledError):
            self._starter_reward_fail('storage_unavailable', operation)

    def invalidate_starter_reward(self, reason='disconnected'):
        """Call before phase/world/client/zone replacement, including logout."""
        if reason not in ('entry_changed', 'disconnected', 'logout', 'cancelled'):
            raise ValueError('Invalid starter lifecycle reason')
        operation = self._starter_reward_operation
        if operation is not None:
            self._starter_reward_finish_source(operation, reason)
        self._starter_reward_post_entry = None
        self._starter_reward_publish()

    def _starter_reward_recover(self, operation):
        receipt = operation['journal'].get(operation['request_id'])
        if (not self._starter_reward_operation_current(operation)
                or receipt['delivery']['state'] != 'may_have_sent'
                or any(receipt['postcondition'].values())):
            return
        self.set_phase('reconnecting', reason='Starter reward requires authoritative resync')
        # set_phase may synchronously replace a connection or world. Never let
        # this old callback abort that replacement, even on the same client.
        context = operation['context']
        if (self._starter_reward_operation is operation
                and type(self.epoch) is int and self.epoch == context[0]
                and self.client is context[1] and self.world is context[2]
                and getattr(self.client, 'zone', None) is context[3]
                and operation['journal'] is self.starter_reward_journal
                and strict_equal(operation['identity'], self._starter_reward_identity())
                and not any(operation['journal'].get(operation['request_id'])['postcondition'].values())):
            context[3].writer.transport.abort()

    async def _starter_reward_expire(self, operation):
        await asyncio.sleep(SOURCE_TIMEOUT)
        receipt = operation['journal'].get(operation['request_id'])
        if receipt['source']['state'] != 'observing' or not self._starter_reward_operation_current(operation):
            return
        self._starter_reward_finish_source(operation, 'timeout')
        self._starter_reward_publish()
        self._starter_reward_recover(operation)

    def observe_starter_reward_packet(self, body):
        """Success-only source hook, never a reducer and never an ACK."""
        operation = self._starter_reward_operation
        journal = None if operation is None else operation['journal']
        if (operation is None or journal is None or self._starter_reward_fault or journal.faulted
                or not self._starter_reward_operation_current(operation) or not body
                or body[0] not in (0x85, 0x67, 0x42, 0x57)):
            return False
        receipt = journal.get(operation['request_id'])
        sequence = self.skill_rx_seq
        if (receipt['source']['state'] != 'observing' or type(sequence) is not int
                or sequence <= receipt['source']['last_sequence']):
            return False
        try:
            if body[0] == 0x85:
                slot, item = inventory_delta(body)
                if not strict_equal(self.world['inventory']['pocket'].get(str(slot)), item):
                    raise ValueError('Item reducer projection mismatch')
                payload = dict(slot=slot, item=item)
            elif body[0] == 0x67:
                parsed = PetView.from_packet(body).public()
                view, origin = parsed['view'], parsed['origin']
                state = self.owner_pets.snapshot()
                key = f"{view['storage']}:{view['slot']}"
                row = _rows(state['records']).get(key)
                if (not self._owner_pet_current() or state['last_sequence'] != sequence
                        or row is None or not strict_equal(row, self.world['pets'].get(key))
                        or not strict_equal(row['origin'], origin)):
                    raise ValueError('Pet reducer projection mismatch')
                payload = {key: origin[key] for key in ('record_hex', 'raw_hash')}
                payload.update({key: view[key] for key in ('storage', 'slot', 'resource', 'variant')})
            else:
                if not self._quest_current() or self.quest_last_sequence != sequence:
                    raise ValueError('Quest reducer sequence mismatch')
                if body[0] == 0x42:
                    payload = parse_quest_update(body)
                    if not strict_equal(self.world['quests'].get(str(payload['quest'])), payload['state']):
                        raise ValueError('Quest reducer projection mismatch')
                else:
                    payload = dict(nickname=parse_nickname_update(body))
                    if not strict_equal(self.world['player']['nickname'], payload['nickname']):
                        raise ValueError('Title reducer projection mismatch')
            journal.observe_validated(operation['request_id'], dict(
                epoch=self.epoch, entry_generation=self.entry_generation, sequence=sequence,
                kind=f'{body[0]:02x}', payload=payload))
        except (Exception, asyncio.CancelledError):
            self._starter_reward_fail('storage_unavailable' if journal.faulted else 'observation_unavailable')
            return False
        self._starter_reward_publish()
        return True

    def reset_starter_reward_entry(self):
        """After a real66 and snapshot reset, bind a provable comparison stage."""
        self._starter_reward_post_entry = None
        if self._starter_reward_namespaced:
            try:
                self._starter_reward_bind()
            except (ValueError, OSError):
                self._starter_reward_fail('storage_unavailable')
                return
            if self._starter_reward_registry.is_legacy(self._starter_reward_identity()):
                return  # Preserve original receipt bytes, including its tombstone.
        journal = self.starter_reward_journal
        if journal is None or journal.faulted:
            return
        identity = journal.state()['tombstone']
        if identity is None:
            return
        receipt = journal.get(identity)
        if (not strict_equal(receipt['identity'], self._starter_reward_identity())
                or type(self.epoch) is not int or self.epoch <= receipt['original_epoch']
                or receipt['source']['state'] != 'sealed'):
            return
        operation = self._starter_reward_operation
        if receipt['prior_session'] or (operation is not None and self.client is not operation['context'][1]):
            if self.client is self._starter_reward_reentry_client:
                return  # Another map on this login is not its reentry snapshot.
            self._starter_reward_reentry_client = self.client
            stage = 'reentry'
        elif (operation is not None and operation['source_reason'] == 'entry_changed'
              and operation['destination_entry'] is None):
            stage = 'destination_entry'
            operation['destination_entry'] = self._starter_reward_context()
        else:
            return  # A second map change on the same client is not reentry.
        if receipt['postcondition'][stage] is not None:
            return
        self._starter_reward_post_entry = dict(context=self._starter_reward_context(), stage=stage,
            request_id=identity, journal=journal, identity=deepcopy(self._starter_reward_identity()))

    def compare_starter_reward_entry(self):
        """After each successful full-snapshot hook; incomplete never occupies stage."""
        entry = self._starter_reward_post_entry
        journal = None if entry is None else entry['journal']
        if (entry is None or journal is None or journal.faulted
                or journal is not self.starter_reward_journal
                or not strict_equal(entry['identity'], self._starter_reward_identity())
                or not self._starter_reward_current(entry['context'])):
            return None
        try:
            result = journal.record_postcondition(entry['request_id'],
                        self.current_starter_snapshot(), entry['stage'])
        except (Exception, asyncio.CancelledError):
            self._starter_reward_fail('storage_unavailable' if journal.faulted else 'postcondition_unavailable')
            self._starter_reward_post_entry = None
            return None
        if result['recorded']:
            # A fresh login's durable full comparison can recover only a local
            # source observer failure. It never repairs unavailable storage or
            # changes the sealed source, delivery, or permanent tombstone.
            if (entry['stage'] == 'reentry'
                    and result['comparison']['state'] == 'visible_targets_match'
                    and self._starter_reward_fault == 'observation_unavailable'):
                self._starter_reward_fault = None
            self._starter_reward_post_entry = None
            self._starter_reward_publish()
        return result
