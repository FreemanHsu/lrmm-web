"""Single ordinary synthesis write, attributed to current query and full assets.

Profile provider defaults to unavailable. It must be populated from confirmed
server configuration; HTTP cannot provide a recipe, base levels, or a fee rule.
"""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from owner_pet_session import _rows
from pet_revive_payment_session import PetRevivePaymentSession
from pet_summon_session import strict_equal, SAFE_INTEGER
from pet_synthesis_session import PetSynthesisSession
from pet_synthesis_price import quote
from pet_synthesis_journal import owner
from pet_synthesis_execution import PetSynthesisIntent, parse_synthesis_execution_result
from pet_synthesis_technique import parse_synthesis_techniques, validate_synthesis_technique_growth

SEND_TIMEOUT = REPLY_TIMEOUT = 3


class PetSynthesisExecutionSession(PetSynthesisSession):
    def init_pet_synthesis_session(self):
        self.pet_synthesis_execution_pending = None
        self.pet_synthesis_execution_requests = {}
        self.pet_synthesis_operation = None
        self.last_pet_synthesis_operation = None
        self._last_pet_synthesis_character = None
        super().init_pet_synthesis_session()

    def reset_pet_synthesis_entry(self):
        self.invalidate_pet_synthesis_execution()
        self.pet_synthesis_execution_requests = {}
        previous = self.last_pet_synthesis_operation
        self.pet_synthesis_operation = None
        try:
            selected = owner(self)
        except (AttributeError, KeyError, TypeError, ValueError):
            selected = None
        if selected:
            row = self.synthesis_journal.slots.get(str(selected[0]))
            if previous and strict_equal(selected, self._last_pet_synthesis_character):
                self.pet_synthesis_operation = {**deepcopy(previous), 'prior_session': True}
            elif (row and strict_equal(selected, row['owner'])
                  and row['receipt']['status'] in ('confirmed', 'rejected')):
                self.pet_synthesis_operation = {**deepcopy(row['receipt']), 'prior_session': True}
        self.world.update(synthesis_techniques=None, synthesis_techniques_complete=False)
        super().reset_pet_synthesis_entry()

    def observe_synthesis_technique_snapshot(self, body):
        values = parse_synthesis_techniques(body)
        if not self._pet_synthesis_current(self._pet_synthesis_context):
            return False
        if self.pet_synthesis_execution_pending is not None:
            self.abort_pet_synthesis_execution()
            return False  # Full state cannot supply an ACK for an old operation.
        if self.pet_synthesis_flow.pending is not None:
            self._recover_pet_synthesis(self._pet_synthesis_context,
                                        self.pet_synthesis_flow.pending['request_id'])
            return False
        self._invalidate_synthesis_query_for_technique()
        self.world.update(synthesis_techniques=values, synthesis_techniques_complete=True)
        self.emit('synthesis_techniques', values=deepcopy(values), complete=True)
        return True

    def _invalidate_synthesis_query_for_technique(self):
        if self.pet_synthesis_flow.result is not None:
            self.pet_synthesis_flow.result = None
            self.pet_synthesis_flow.revision += 1
            self._pet_synthesis_operation = None
            self._publish_pet_synthesis()

    def observe_synthesis_technique_result(self, body):
        result = parse_synthesis_execution_result(body)
        if result['outcome'] == 'tax_rejected':
            return
        if (not self._pet_synthesis_current(self._pet_synthesis_context)
                or self.world.get('synthesis_techniques_complete') is not True):
            return
        if self.pet_synthesis_flow.pending is not None:
            self._recover_pet_synthesis(self._pet_synthesis_context,
                                        self.pet_synthesis_flow.pending['request_id'])
            return
        self._invalidate_synthesis_query_for_technique()
        # Current complete A3 is an absolute server value, even without a local
        # pending request. Attribution/growth confirmation belongs to the intent.
        skill, value = result['skill'], result['skill_experience']
        if not 1 <= skill <= 10 or value > 9999:
            self.world['synthesis_techniques_complete'] = False
            self.emit('synthesis_techniques', values=None, complete=False)
            return
        values = list(self.world['synthesis_techniques'])
        values[skill - 1] = value
        self.world['synthesis_techniques'] = values
        self.emit('synthesis_techniques', values=deepcopy(values), complete=True)

    def _pet_synthesis_profile(self, main, sub, result):
        """Verified {profile_id,result_resource,main_base_level,sub_base_level} or None.

        Provider checks ordinary species, directional recipe/mixnum eligibility.
        C2's actual loss range remains bound separately to the current query.
        """
        return None

    def _pet_synthesis_gold(self):
        return PetRevivePaymentSession._pet_revive_gold(self)

    def _pet_synthesis_assets(self):
        # Whole ordinary inventory and all role/quest/skill fields are protected.
        # Synthesis technique result is a separate A3 receipt, not player skill1.
        return deepcopy(dict(
            player={k: v for k, v in self.world['player'].items() if k != 'gold'},
            inventory=self.world['inventory'],
            skills=self.world.get('skills'), skill_points=self.world.get('skill_points'),
            skills_snapshot_complete=self.world.get('skills_snapshot_complete'),
            quests=self.world.get('quests'), quests_snapshot_complete=self.world.get('quests_snapshot_complete'),
            synthesis_techniques=self.world.get('synthesis_techniques'),
            synthesis_techniques_complete=self.world.get('synthesis_techniques_complete')))

    def _pet_synthesis_candidate(self):
        self.synthesis_journal.check_idle(self)
        self._pet_synthesis_ready()
        flow, opened = self.pet_synthesis_flow, self._pet_synthesis_operation
        if (not self._pet_synthesis_current(self._pet_synthesis_context)
                or flow.pending is not None or flow.uncertain or flow.service is None
                or flow.result is None or opened is None or opened['kind'] != 'query'
                or not opened['write_started']):
            raise ValueError('请先查询当前组合')
        self._pet_synthesis_validate_operation(opened)
        result = flow.result
        if not (1 <= result['effective_rate'] <= 100 and result['loss_span'] > 0
                and 1 <= result['skill_level'] <= 10
                and self.world.get('synthesis_techniques_complete') is True):
            raise ValueError('当前组合不满足可执行条件')
        techniques = self.world.get('synthesis_techniques')
        if (type(techniques) is not list or len(techniques) != 10
                or any(type(value) is not int or not 0 <= value <= 65535 for value in techniques)
                or techniques[result['skill_level'] - 1] > 9999):
            raise ValueError('请同步当前合成技巧经验')
        sources = self._pet_synthesis_sources(opened['intent'], opened['sources'])
        main = sources['main']['projection']['view']
        sub = sources['sub']['projection']['view']
        if main['sex'] == sub['sex']:
            raise ValueError('普通无材料合成需要异性宠物')
        profile = self._pet_synthesis_profile(main, sub, result)
        fields = {'profile_id', 'result_resource', 'main_base_level', 'sub_base_level'}
        if (type(profile) is not dict or set(profile) != fields
                or type(profile['profile_id']) is not str or not profile['profile_id']
                or any(type(profile[k]) is not int or not 1 <= profile[k] <= 65535
                       for k in fields - {'profile_id'})
                or main['level'] < profile['main_base_level']
                or sub['level'] < profile['sub_base_level']):
            raise ValueError('此组合尚无可核验的普通合成配方')
        price = quote(main['level'], sub['level'], flow.service['tax_ratio_raw'])
        if price is None:
            raise ValueError('当前服务费率尚未支持')
        gold = self._pet_synthesis_gold()
        candidate = dict(query_request_id=result['request_id'],
            **{k: result[k] for k in ('main_slot', 'sub_slot', 'main_generation', 'sub_generation')},
            **price, profile_id=profile['profile_id'], gold=gold, affordable=price['fee'] <= gold)
        return candidate, sources, deepcopy(profile), opened

    def pet_synthesis_service_view(self):
        view = super().pet_synthesis_service_view()
        view['candidate'] = None
        recovery = self.synthesis_journal.recovery(self)
        if recovery:
            view['recovery'] = recovery
            return view
        if self.pet_synthesis_execution_pending is None:
            try:
                view['candidate'] = self._pet_synthesis_candidate()[0]
            except (ValueError, TypeError, KeyError, AttributeError):
                pass
        return view

    def pet_synthesis_operation_view(self):
        result = self.pet_synthesis_operation
        return deepcopy(result) if result and (result['epoch'] == self.epoch or result.get('prior_session') is True) else None

    def pet_synthesis_operations_view(self):
        return [deepcopy(r['result']) for r in self.pet_synthesis_execution_requests.values()
                if r['result']['epoch'] == self.epoch]

    def check_pet_synthesis_idle(self):
        self.synthesis_journal.check_idle(self)
        if self.pet_synthesis_execution_pending is not None:
            raise ValueError('请等待合成结果同步，不要重复提交')
        super().check_pet_synthesis_idle()

    def _pet_synthesis_execution_current(self, operation):
        return (operation is not None and self._pet_synthesis_current(operation['context'])
                and self.owner_pet_context is operation['owner_context'] and self._owner_pet_current())

    def _publish_pet_synthesis_execution(self, operation):
        if self._pet_synthesis_execution_current(operation):
            self.pet_synthesis_operation = deepcopy(operation['receipt']['result'])
            if self.pet_synthesis_operation['status'] != 'pending':
                self.last_pet_synthesis_operation = deepcopy(self.pet_synthesis_operation)
                self._last_pet_synthesis_character = operation['owner']
            self.emit('pet_synthesis_operation', operation=deepcopy(self.pet_synthesis_operation))

    def finish_pet_synthesis_execution(self, operation, status='unconfirmed'):
        receipt = operation['receipt']
        if receipt['result']['status'] != 'pending':
            return
        if status == 'unconfirmed':
            status = operation['pure'].finish_unconfirmed()
        evidence = operation['pure'].evidence()
        result = evidence['result']
        receipt['result'].update(operation['pure'].public(), status=status,
            evidence=deepcopy(evidence))
        if result is not None:
            receipt['result']['outcome'] = ('failure' if result['outcome'] == 'random_failure'
                                            else result['outcome'])
        try:
            self.synthesis_journal.finish(operation)
        except ValueError:
            # The server outcome and durable settlement are distinct. Keep
            # the original evidence and stop all further asset operations.
            receipt['result'].update(status='unconfirmed', storage_error=True)
        self._publish_pet_synthesis_execution(operation)
        if self.pet_synthesis_execution_pending is operation:
            self.pet_synthesis_execution_pending = None
        # An executed/uncertain pair can never reuse its old C2 permission.
        self.pet_synthesis_flow.result = None
        self.pet_synthesis_flow.revision += 1
        self._pet_synthesis_operation = None
        self._publish_pet_synthesis()

    def invalidate_pet_synthesis_execution(self):
        if self.pet_synthesis_execution_pending is not None:
            self.finish_pet_synthesis_execution(self.pet_synthesis_execution_pending)

    def invalidate_pet_synthesis_phase(self):
        self.invalidate_pet_synthesis_execution()
        if self.world is not None:
            self.world['synthesis_techniques_complete'] = False
        super().invalidate_pet_synthesis_phase()

    def _recover_pet_synthesis_execution(self, operation):
        if not self._pet_synthesis_execution_current(operation):
            return
        context = operation['context']
        self.set_phase('reconnecting', reason='Pet synthesis requires authoritative resync')
        if self._pet_synthesis_owned(context):
            context[4].writer.transport.abort()

    def abort_pet_synthesis_execution(self):
        operation = self.pet_synthesis_execution_pending
        if operation is not None:
            self.finish_pet_synthesis_execution(operation)
            self._recover_pet_synthesis_execution(operation)

    def invalidate_pet_synthesis_npc(self, key):
        operation = self.pet_synthesis_execution_pending
        if operation is not None and key == operation['key']:
            self.abort_pet_synthesis_execution()
        super().invalidate_pet_synthesis_npc(key)

    def _pet_synthesis_execution_continuity(self, operation):
        service = operation['receipt']['intent']['expected_service']
        flow = self.pet_synthesis_flow
        if (flow.pending is not None or flow.uncertain
                or flow.service is not None and not strict_equal(flow.service, service)
                or not strict_equal(self._pet_synthesis_assets(), operation['assets'])):
            raise ValueError('Synthesis service or protected assets changed')
        self._pet_synthesis_entity(operation['key'], service['npc'], service['resource'], operation)
        if not strict_equal(_rows(self.owner_pets.snapshot()['records']), self.world['pets']):
            raise ValueError('Synthesis owner projection changed')

    def check_pet_synthesis_continuity(self):
        operation = self.pet_synthesis_execution_pending
        if operation is None:
            return super().check_pet_synthesis_continuity()
        if not self._pet_synthesis_execution_current(operation):
            return
        try:
            self._pet_synthesis_execution_continuity(operation)
            if (self._pet_synthesis_gold() != operation['observed_gold']
                    or not strict_equal(self.owner_pets.snapshot(), operation['observed_snapshot'])):
                raise ValueError('Unobserved synthesis asset transition')
        except (ValueError, TypeError, KeyError):
            self.abort_pet_synthesis_execution()

    def observe_pet_synthesis_execution(self, body, before, after, gold_before, gold_after):
        operation = self.pet_synthesis_execution_pending
        if not self._pet_synthesis_execution_current(operation):
            return
        # Evidence before the actual write is never an ACK for this request.
        if not operation['write_started']:
            return
        try:
            self._pet_synthesis_execution_continuity(operation)
            status = operation['pure'].observe(body, before, after, self.epoch, self.skill_rx_seq,
                                               gold_before=gold_before, gold_after=gold_after)
        except (ValueError, TypeError, KeyError):
            self.abort_pet_synthesis_execution()
            return
        operation['observed_gold'] = gold_after
        operation['observed_snapshot'] = after.snapshot()
        if status:
            result = operation['pure'].evidence()['result']
            if status == 'confirmed' and result is not None:
                try:
                    actual_techniques = validate_synthesis_technique_growth(operation['assets']['synthesis_techniques'], body,
                        expected_skill=operation['receipt']['intent']['expected_query']['skill_level'])
                    operation['receipt']['result'].update(synthesis_techniques_after=actual_techniques,
                                                         technique_growth_verified=True)
                except ValueError:
                    status = 'conflict'
            self.finish_pet_synthesis_execution(operation, status)
            if status in ('conflict', 'unconfirmed'):
                self._recover_pet_synthesis_execution(operation)

    def _pet_synthesis_execution_selection(self, obj, frozen=None):
        candidate, sources, profile, opened = self._pet_synthesis_candidate()
        snapshot = self.owner_pets.snapshot()
        query = self.pet_synthesis_flow.result
        if (not candidate['affordable']
                or not strict_equal(obj['expected_service'], self.pet_synthesis_flow.service)
                or not strict_equal(obj['expected_query'], query)
                or any(obj[k] != candidate[k] for k in ('main_slot', 'sub_slot'))
                or obj['expected_fee'] != candidate['fee'] or obj['expected_gold'] != candidate['gold']
                or obj['expected_profile'] != candidate['profile_id']
                or any(not strict_equal(obj['expected_' + role], self.world['pets'].get(f"1:{obj[role + '_slot']}"))
                       for role in ('main', 'sub'))
                or frozen is not None and (not strict_equal(snapshot, frozen['snapshot'])
                    or not strict_equal(candidate, frozen['candidate'])
                    or not strict_equal(profile, frozen['profile'])
                    or not strict_equal(self._pet_synthesis_assets(), frozen['assets']))):
            raise ValueError('合成组合、费用、金币或查询已变化，请重新查询')
        return candidate, sources, profile, opened, snapshot

    async def execute_pet_synthesis(self, obj):
        async with self.request_lock:
            fields = {'epoch', 'request_id', 'expected_service', 'expected_query', 'main_slot',
                      'sub_slot', 'expected_main', 'expected_sub', 'expected_fee', 'expected_gold', 'expected_profile'}
            if (type(obj) is not dict or set(obj) != fields or not strict_equal(obj, obj)
                    or type(obj['epoch']) is not int or obj['epoch'] != self.epoch
                    or not self._owner_pet_current() or type(obj['request_id']) is not str
                    or re.fullmatch(r'[A-Za-z0-9_-]{1,80}', obj['request_id']) is None
                    or any(type(obj[k]) is not int or not 0 <= obj[k] <= 19 for k in ('main_slot', 'sub_slot'))
                    or any(type(obj[k]) is not int or not 0 <= obj[k] <= 0xffffffff for k in ('expected_fee', 'expected_gold'))):
                raise ValueError('无效或过期的合成确认')
            cached = self.pet_synthesis_execution_requests.get(obj['request_id'])
            if cached is not None:
                if not strict_equal(cached['intent'], obj):
                    raise ValueError('合成编号已用于不同请求')
                return deepcopy(cached['result'])
            if obj['request_id'] in self.pet_synthesis_flow.requests or len(self.pet_synthesis_execution_requests) >= 256:
                raise ValueError('合成请求编号已使用或数量已达上限')
            self.check_shop_idle()
            self._pet_synthesis_other_idle()
            selected = owner(self)
            obj = deepcopy(obj)
            candidate, sources, profile, opened, snapshot = self._pet_synthesis_execution_selection(obj)
            model_profile = {k: v for k, v in profile.items() if k != 'profile_id'}
            model_profile.update({k: obj['expected_query'][k] for k in ('min_loss', 'loss_span')})
            def prepare():
                return PetSynthesisIntent(obj['request_id'], obj['main_slot'], obj['sub_slot'], self.owner_pets,
                    expected_main=sources['main'], expected_sub=sources['sub'],
                    service=self.pet_synthesis_flow.service, expected_service=obj['expected_service'],
                    fee=candidate['fee'], gold=obj['expected_gold'], sequence=self.skill_rx_seq,
                    profile=model_profile)
            pure = prepare()
            receipt = dict(intent=deepcopy(obj), result={**pure.public(), 'status': 'pending',
                'synthesis_techniques_before': deepcopy(self.world['synthesis_techniques']),
                'technique_growth_verified': False})
            operation = dict(pure=pure, receipt=receipt, write_started=False,
                context=self._pet_synthesis_context, owner_context=self.owner_pet_context,
                snapshot=snapshot, observed_snapshot=deepcopy(snapshot), candidate=candidate, profile=deepcopy(profile),
                assets=self._pet_synthesis_assets(), observed_gold=obj['expected_gold'],
                owner=selected, key=opened['key'],
                entity=opened['entity'], cell=opened['cell'])
            self.pet_synthesis_execution_requests[obj['request_id']] = receipt
            self.pet_synthesis_execution_pending = operation
            self._publish_pet_synthesis_execution(operation)
            self._publish_pet_synthesis()
            def guard():
                if (operation['write_started'] or not self._pet_synthesis_execution_current(operation)
                        or self.pet_synthesis_execution_pending is not operation):
                    return False
                try:
                    self._pet_synthesis_other_idle()
                    self._pet_synthesis_execution_selection(receipt['intent'], operation)
                    operation['pure'] = prepare()
                    self.synthesis_journal.reserve(self, operation)
                except (ValueError, TypeError, KeyError, AttributeError):
                    return False
                operation['write_started'] = True
                return True
            try:
                await asyncio.wait_for(operation['context'][1].send_guarded(pure.payload, guard), SEND_TIMEOUT)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError, ValueError) as error:
                if receipt['result']['status'] == 'pending':
                    self.finish_pet_synthesis_execution(operation)
                    self._recover_pet_synthesis_execution(operation)
                if isinstance(error, asyncio.CancelledError):
                    raise
            if not self._pet_synthesis_execution_current(operation):
                self.finish_pet_synthesis_execution(operation)
            if self.pet_synthesis_execution_pending is operation:
                async def expire():
                    await asyncio.sleep(REPLY_TIMEOUT)
                    if receipt['result']['status'] == 'pending':
                        self.finish_pet_synthesis_execution(operation)
                        self._recover_pet_synthesis_execution(operation)
                self.task(expire())
            return deepcopy(receipt['result'])
