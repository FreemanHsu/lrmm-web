"""Explicit NPC251 handoff, exclusive A7 ownership and durable no-replay.

The original reply carries no hidden value or save acknowledgement. Public
receipts retain that uncertainty, including after a fresh complete entry.
"""
import asyncio
from copy import deepcopy
import hashlib
import json
import re
import uuid

from client import ProtocolError
from npc import npc_dialog
from pet_summon_session import SAFE_INTEGER, strict_equal
from quest_action_session import QuestActionSession
from quest_handoff import TreeHandoffIntent, handoff_request

PROFILE = 'npc251-tree-handoff-v1'
FIELDS = {'epoch', 'request_id', 'npc_key', 'expected_resource', 'revision', 'baseline_digest'}
SEND_TIMEOUT = REPLY_TIMEOUT = 3


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False)


def digest(value):
    from quest_handoff_journal import _json, MAX_BASELINE_BYTES
    if type(value) is not dict:
        raise ValueError('Tree handoff baseline must be a complete object')
    _json(value)
    raw = canonical(value).encode('ascii')
    if len(raw) > MAX_BASELINE_BYTES:
        raise ValueError('Tree handoff baseline exceeds bounded storage')
    return hashlib.sha256(raw).hexdigest()


def envelope(value):
    if (type(value) is not dict or set(value) != FIELDS
            or any(type(value[k]) is not int or not 0 <= value[k] <= SAFE_INTEGER
                   for k in ('epoch', 'revision'))
            or type(value['expected_resource']) is not int or value['expected_resource'] != 251
            or type(value['npc_key']) is not str
            or re.fullmatch(r'5:(?:[0-9]|[1-5][0-9]|6[0-3])', value['npc_key']) is None
            or type(value['baseline_digest']) is not str
            or re.fullmatch(r'[0-9a-f]{64}', value['baseline_digest']) is None
            or type(value['request_id']) is not str):
        raise ValueError('无效的神树询问确认字段')
    try:
        if str(uuid.UUID(value['request_id'])) != value['request_id']:
            raise ValueError()
    except (ValueError, AttributeError):
        raise ValueError('无效的神树询问编号') from None
    return deepcopy(value)


class QuestHandoffSession(QuestActionSession):
    def init_shop_purchase(self):
        self.quest_handoff_pending = None
        self._handoff_uncertain = False
        self._handoff_context = None
        self._handoff_journal = None
        self._handoff_fault = None
        self._handoff_revision = 0
        self._handoff_revision_exhausted = False
        self._handoff_candidates = []
        self._handoff_bindings = {}
        self._handoff_fingerprint = None
        self._handoff_last_view = None
        self._handoff_fault_records = {}
        self._handoff_idle_owner = None
        super().init_shop_purchase()

    def init_quest_handoff(self, directory):
        try:
            from quest_handoff_journal import QuestHandoffJournal
            self._handoff_journal = QuestHandoffJournal(directory)
        except (OSError, ValueError):
            self._handoff_fault = 'storage_unavailable'

    @property
    def quest_handoff_epoch_high_water(self):
        return self._handoff_journal.epoch_high_water if self._handoff_journal is not None else 0

    def advance_quest_handoff_epoch(self):
        journal = self._handoff_journal
        if journal is None or self._handoff_fault is not None:
            return
        try:
            journal.advance_epoch(self.epoch)
        except (OSError, ValueError):
            self._handoff_fault = 'storage_unavailable'

    def reset_shop_purchase_entry(self):
        self.invalidate_quest_handoff()
        super().reset_shop_purchase_entry()
        self._handoff_uncertain = False
        self._handoff_context = self._quest_action_context
        self._handoff_candidates = []
        self._handoff_bindings = {}
        self._handoff_fingerprint = None

    def invalidate_shop_purchase(self):
        self.invalidate_quest_handoff()
        super().invalidate_shop_purchase()

    def invalidate_quest_handoff(self):
        operation = self.quest_handoff_pending
        if operation is not None:
            self._handoff_finish(operation, reason='context_ended')
        self._handoff_context = None
        self._handoff_candidates = []
        self._handoff_bindings = {}
        self._handoff_fingerprint = None

    def check_shop_purchase_idle(self):
        super().check_shop_purchase_idle()
        self.check_quest_handoff_idle()

    def check_skill_idle(self):
        super().check_skill_idle()
        self.check_quest_handoff_idle()

    def check_quest_handoff_idle(self):
        own = (self.quest_handoff_pending is not None
               and self._handoff_idle_owner is self.quest_handoff_pending
               and self._handoff_current(self.quest_handoff_pending))
        if self._handoff_uncertain or self.quest_handoff_pending is not None and not own:
            raise ValueError('请等待神树询问结果重新同步；不要重复提交')

    def _handoff_current(self, operation=None):
        context = self._handoff_context if operation is None else operation['context']
        return (context is not None and context is self._handoff_context
                and self._quest_action_current(context)
                and (operation is None or self.owner_pet_context is operation['owner_context']
                     and self._owner_pet_current()))

    def _handoff_identity(self):
        if not self._handoff_current() or self.world is None:
            raise ValueError('请等待当前角色完整入图')
        slot, name, kind = self._learning_character()
        selected = getattr(self.client, 'character', None)
        if (type(selected) is not dict or type(slot) is not int or not 0 <= slot <= 2
                or type(name) is not str or not 1 <= len(name) <= 24
                or type(kind) is not int or not 0 <= kind <= 255
                or selected.get('name') != name or type(selected.get('type')) is not int
                or selected.get('type') != kind):
            raise ValueError('当前角色身份尚未绑定')
        return dict(slot=slot, name=name, type=kind)

    def _handoff_storage_ready(self):
        if (self._handoff_journal is None or self._handoff_fault is not None
                or self._handoff_journal.faulted):
            raise ValueError('询问记录暂不可用；不会重新发送')
        if self._handoff_journal.epoch_high_water != self.epoch:
            raise ValueError('请等待询问记录与当前会话同步')

    def _handoff_snapshot(self, operation=None):
        # Use the existing complete original66/67/68/43/skills barriers. This
        # conservative first flow does not exempt natural stat changes.
        if not self._handoff_current(operation):
            raise ValueError('神树询问会话已变化')
        # All legacy other-idle chains also call dynamic check_skill_idle.
        # The only exemption is this exact owner, synchronous and finally-cleared.
        prior_owner = self._handoff_idle_owner
        self._handoff_idle_owner = operation
        try:
            self.check_shop_idle()
            self.check_storage_idle()
            self._learning_other_idle(operation)
            frozen = self._quest_action_snapshot(operation)
        finally:
            self._handoff_idle_owner = prior_owner
        w = self.world
        # D114 request 1 may increment switch 10. Never offer the initial
        # handoff again if the server log already lists a later tree stage.
        if any(str(i) in w['quests'] for i in range(3, 13)):
            raise ValueError('日志已有神树后续任务，请核对任务页')
        quest = w['quests'].get('2')
        owner = w['player']
        motion = self.latest.get(0)
        if (w['map'] != '017' or type(quest) is not int or quest != 2
                or type(owner.get('hp')) is not int or owner['hp'] <= 0
                or type(motion) is not dict or motion.get('position_valid') is not True
                or type(motion.get('cell')) is not list or len(motion['cell']) != 2
                or any(type(v) is not int or not 0 <= v <= 255 for v in motion['cell'])
                or motion.get('cell') != motion.get('target')
                or motion.get('position_requires_resync', False) is not False
                or type(owner.get('status', 0)) is not int or owner.get('status', 0) != 0
                or self.motion_proof is not True or self.motion_attack_tainted is not False):
            raise ValueError('请完成神树任务并靠近神树，等待角色静止同步')
        # The public codec has already made raw records JSON-native. Canonical
        # copying preserves every asset field while severing mutable aliases.
        if w.get('synthesis_techniques_complete') is not True:
            raise ValueError('请等待合成技巧完整同步')
        frozen.update(synthesis_techniques=deepcopy(w['synthesis_techniques']),
                      synthesis_techniques_complete=True,
                      skill_effects=deepcopy(w['skill_effects']))
        digest(frozen)
        return frozen

    def _handoff_entity(self, key, frozen=None):
        entity = self._quest_action_entity(key, frozen)
        if entity['resource'] != 251:
            raise ValueError('请选择当前可见神树')
        return entity

    def _handoff_records(self, identity):
        if self._handoff_journal is None:
            return []
        records = self._handoff_journal.records(identity)
        overrides = self._handoff_fault_records.get(canonical(identity), {})
        return [deepcopy(overrides.get(record['envelope']['request_id'], record)) for record in records]

    def _handoff_public(self, record):
        request, context = record['envelope'], record['context']
        return dict(deepcopy(record['receipt']), original_epoch=request['epoch'],
                    entry_generation=context['entry_generation'], npc_key=request['npc_key'],
                    candidate_revision=request['revision'], baseline_digest=request['baseline_digest'],
                    operation_revision=record['revision'],
                    journal_revision=max(record['revision'], self._handoff_journal.revision),
                    delivery=record['delivery'], reason=record['reason'],
                    prior_session=bool(record.get('prior_session') or request['epoch'] != self.epoch
                                       or context['entry_generation'] != self.entry_generation),
                    storage_fault=bool(record.get('storage_fault') or self._handoff_fault is not None
                                       or self._handoff_journal.faulted))

    def quest_handoff_view(self):
        operations, candidates, bindings, fingerprint = [], [], {}, None
        prevents_repeat = False
        reason = '请等待当前角色与任务完整同步'
        try:
            identity = self._handoff_identity()
            records = self._handoff_records(identity)
            operations = [self._handoff_public(row) for row in records]
            prevents_repeat = any(row['delivery'] == 'may_have_sent' for row in records)
            self._handoff_storage_ready()
            if prevents_repeat:
                raise ValueError('本角色已提交过询问；保留原结果，不会重复发送')
            if self.quest_handoff_pending is not None or self._handoff_uncertain:
                raise ValueError('请等待本次询问重新同步')
            frozen = self._handoff_snapshot()
            baseline_digest = digest(frozen)
            for key, entity in self.world['entities'].items():
                if type(entity) is not dict or entity.get('resource') != 251:
                    continue
                try:
                    entity = self._handoff_entity(key)
                except (ValueError, KeyError, TypeError):
                    continue
                bindings[key] = dict(entity=entity, cell=list(entity['cell']), baseline=frozen)
            fingerprint = (id(self._handoff_context), baseline_digest,
                           tuple((key, id(row['entity']), tuple(row['cell']))
                                 for key, row in sorted(bindings.items())))
            reason = None if bindings else '请靠近当前地图可见的神树'
        except (ValueError, KeyError, TypeError) as error:
            reason = str(error) if isinstance(error, ValueError) else '当前询问状态尚未完整同步'
        if fingerprint != self._handoff_fingerprint:
            if self._handoff_revision < SAFE_INTEGER:
                self._handoff_revision += 1
            else:
                self._handoff_revision_exhausted = True
            self._handoff_fingerprint = fingerprint
        if self._handoff_revision_exhausted:
            bindings = {}
            reason = '本会话询问版本已达上限，当前不能继续询问'
        for key, binding in sorted(bindings.items()):
            candidates.append(dict(epoch=self.epoch, npc_key=key, expected_resource=251,
                                   revision=self._handoff_revision,
                                   baseline_digest=digest(binding['baseline'])))
        self._handoff_candidates, self._handoff_bindings = deepcopy(candidates), bindings
        return dict(profile=PROFILE, available=bool(candidates), reason=reason,
                    candidates=candidates, operations=operations,
                    storage_fault=bool(self._handoff_fault is not None or self._handoff_journal is not None
                                       and self._handoff_journal.faulted),
                    blocks_actions=self.quest_handoff_pending is not None or self._handoff_uncertain,
                    prevents_repeat=prevents_repeat, revision=self._handoff_revision)

    def publish_quest_handoff(self):
        state = self.quest_handoff_view()
        if not strict_equal(state, self._handoff_last_view):
            self._handoff_last_view = deepcopy(state)
            self.emit('quest_handoff', state=state)

    def _handoff_flow(self, operation):
        flow = operation['context'][5]
        pending = flow.pending
        if (flow is not self.dialog_session or flow.dialog is not None
                or flow.revision != operation['dialog_revision'] or pending is None
                or pending.get('request_id') != operation['request']['request_id']
                or pending.get('npc') != operation['entity']['id']
                or pending.get('resource') != 251 or pending.get('choice') != 1
                or pending.get('requested_revision') is not None or pending.get('closed') is not True
                or not strict_equal(flow.requests.get(pending['request_id']), operation['dialog_request'])):
            raise ValueError('神树对话预约已变化')
        return flow

    def _handoff_continuity(self, operation):
        if not self._handoff_current(operation) or not strict_equal(self._handoff_identity(), operation['identity']):
            raise ValueError('神树询问所属角色或会话已变化')
        current = self._handoff_snapshot(operation)
        self._handoff_entity(operation['request']['npc_key'], operation)
        self._handoff_flow(operation)
        if not strict_equal(current, operation['baseline']):
            raise ValueError('询问期间角色或完整资产已变化')

    def _handoff_fault_record(self, operation):
        record = deepcopy(operation['record'])
        receipt = deepcopy(record['receipt'])
        receipt.update(status='unconfirmed', may_have_sent=True)
        record.update(receipt=receipt, delivery='may_have_sent', reason='storage_unavailable', storage_fault=True)
        self._handoff_fault_records.setdefault(canonical(operation['identity']), {})[
            operation['request']['request_id']] = record
        operation['record'] = record
        self._handoff_fault = 'storage_unavailable'

    def _handoff_finish(self, operation, *, reason, status='unconfirmed', raw=None, sequence=None):
        pending = operation['record']['receipt']['status'] == 'pending'
        fault_pending = (operation['record'].get('storage_fault')
                         and self.quest_handoff_pending is operation)
        if not pending and not fault_pending:
            return
        if pending:
            try:
                operation['record'] = self._handoff_journal.finish(operation['identity'],
                    operation['request']['request_id'], status=status, reason=reason, raw=raw, sequence=sequence)
            except (OSError, ValueError):
                self._handoff_fault_record(operation)
        if operation['pure'].public()['status'] == 'pending':
            operation['pure'].finish()
        flow = operation['context'][5]
        if status not in ('reply_observed', 'unexpected_reply') or operation['record'].get('storage_fault'):
            flow.expire(operation['request']['request_id'])
            if self._handoff_current(operation):
                self._handoff_uncertain = True
        if self.quest_handoff_pending is operation:
            self.quest_handoff_pending = None
        if self._quest_action_owned(operation['context']):
            self.publish_quest_handoff()

    def _handoff_recover(self, operation):
        if not self._handoff_current(operation):
            return
        context = operation['context']
        self._handoff_uncertain = True
        self.set_phase('reconnecting', reason='Tree handoff requires authoritative resync')
        if self._quest_action_owned(context) and context[3] is not None:
            context[3].writer.transport.abort()

    async def quest_handoff_action(self, value):
        obj = envelope(value)
        async with self.request_lock:
            identity = self._handoff_identity()
            cached = next((row for row in self._handoff_records(identity)
                           if row['envelope']['request_id'] == obj['request_id']), None)
            if cached is not None:
                if not strict_equal(cached['envelope'], obj):
                    raise ValueError('询问编号已用于不同确认')
                return self._handoff_public(cached)
            self._handoff_storage_ready()
            self.check_shop_idle()
            view = self.quest_handoff_view()
            candidate = next((row for row in view['candidates'] if row['npc_key'] == obj['npc_key']), None)
            if not strict_equal(candidate, {k: v for k, v in obj.items() if k != 'request_id'}):
                raise ValueError('神树或完整前像已变化，请重新预览')
            binding = self._handoff_bindings[obj['npc_key']]
            entity, baseline = binding['entity'], deepcopy(binding['baseline'])
            context = dict(entry_generation=self.entry_generation, map='017', npc_id=entity['id'], npc_cell=list(entity['cell']))
            record = self._handoff_journal.prepare(identity, obj, context=context,
                                                   baseline=baseline, sequence=self.skill_rx_seq)
            pure = TreeHandoffIntent(obj['request_id'], npc=entity['id'], sequence=self.skill_rx_seq)
            flow = self.dialog_session
            try:
                result, send = flow.request(obj['request_id'], entity['id'], 251, choice=1, revision=None)
                if not send:
                    raise ValueError('询问编号不能再次发送')
                flow.close()
            except (ValueError, KeyError, TypeError):
                try:
                    self._handoff_journal.finish(identity, obj['request_id'], reason='reservation_failed')
                except (OSError, ValueError):
                    # No send task/guard exists yet: known zero-write, even if
                    # sealing prepared fails. Latch host fault independently
                    # of the store and expose no resumable prepared record.
                    self._handoff_fault = 'storage_unavailable'
                    failed = deepcopy(record)
                    failed['receipt'].update(status='unconfirmed')
                    failed.update(delivery='not_sent', reason='storage_unavailable', storage_fault=True)
                    self._handoff_fault_records.setdefault(canonical(identity), {})[obj['request_id']] = failed
                if flow.pending is not None and flow.pending.get('request_id') == obj['request_id']:
                    flow.expire(obj['request_id'])
                self.publish_quest_handoff()
                raise
            operation = dict(context=self._handoff_context, owner_context=self.owner_pet_context,
                identity=identity, request=obj, baseline=baseline, entity=entity, resource=251, cell=list(entity['cell']),
                pure=pure, record=record, dialog_revision=flow.revision, dialog_request=deepcopy(result),
                write_started=False)
            self.quest_handoff_pending = operation
            operation['task'] = self.task(self._handoff_send(operation))
            self.publish_dialog()
            self.publish_quest_handoff()
        return await asyncio.shield(operation['task'])

    def _handoff_guard(self, operation):
        if self.quest_handoff_pending is not operation or operation['write_started']:
            return False
        try:
            self._handoff_storage_ready()
            self._handoff_continuity(operation)
            sequence = self.skill_rx_seq
            probe = deepcopy(operation['pure'])
            if not probe.mark_write_started(sequence=sequence):
                return False
        except (ValueError, KeyError, TypeError):
            return False
        try:
            record = self._handoff_journal.mark_may_have_sent(operation['identity'],
                operation['request']['request_id'], sequence=sequence)
        except (OSError, ValueError):
            self._handoff_fault_record(operation)
            raise
        # Synchronous from durable reservation to the transport write.
        operation['record'] = record
        if not operation['pure'].mark_write_started(sequence=sequence):
            raise ProtocolError('Tree handoff write marker changed')
        operation['write_started'] = True
        return True

    async def _handoff_send(self, operation):
        try:
            await asyncio.wait_for(operation['context'][1].send_guarded(
                handoff_request(operation['entity']['id']), lambda: self._handoff_guard(operation)), SEND_TIMEOUT)
        except (Exception, asyncio.CancelledError) as error:
            if (operation['record']['receipt']['status'] == 'pending'
                    or operation['record'].get('storage_fault') and self.quest_handoff_pending is operation):
                self._handoff_finish(operation, reason='send_failed')
                self._handoff_recover(operation)
            if isinstance(error, asyncio.CancelledError):
                raise
        else:
            if operation['record']['receipt']['status'] == 'pending':
                self.task(self._handoff_expire(operation))
        if self._handoff_current(operation):
            self.publish_quest_handoff()
        return self._handoff_public(operation['record'])

    async def _handoff_expire(self, operation):
        await asyncio.sleep(REPLY_TIMEOUT)
        if self._handoff_current(operation) and operation['record']['receipt']['status'] == 'pending':
            self._handoff_finish(operation, reason='reply_timeout')
            self._handoff_recover(operation)

    def route_quest_handoff_dialog(self, body, sequence):
        operation = self.quest_handoff_pending
        if operation is None:
            return False
        # Exclusive ownership precedes the generic A7 parser/consumer.
        try:
            self._handoff_continuity(operation)
            outcome = operation['pure'].observe(body, sequence=sequence)
            if outcome in ('reply_observed', 'unexpected_reply'):
                self._handoff_finish(operation, reason='reply_observed', status=outcome,
                                     raw=bytes(body), sequence=sequence)
                if not operation['record'].get('storage_fault'):
                    flow = operation['context'][5]
                    result = flow.receive(npc_dialog(body), 251)
                    if result is None or result['status'] != 'closed':
                        raise ValueError('Closed handoff dialog receipt lost')
                    self.publish_dialog(result)
                else:
                    self._handoff_recover(operation)
        except (ValueError, KeyError, TypeError):
            self._handoff_finish(operation, reason='reply_unconfirmed')
            self._handoff_recover(operation)
        self.publish_quest_handoff()
        return True

    def invalidate_quest_handoff_npc(self, key):
        operation = self.quest_handoff_pending
        if operation is not None and operation['request']['npc_key'] == key:
            self._handoff_finish(operation, reason='npc_changed')
            self._handoff_recover(operation)

    def check_quest_handoff_continuity(self):
        operation = self.quest_handoff_pending
        if operation is not None:
            try:
                self._handoff_continuity(operation)
            except (ValueError, KeyError, TypeError):
                self._handoff_finish(operation, reason='preimage_changed')
                self._handoff_recover(operation)
        if self._handoff_current() and self._owner_pet_current():
            self.publish_quest_handoff()
