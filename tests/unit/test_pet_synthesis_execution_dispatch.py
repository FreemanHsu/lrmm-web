"""Production dispatch with explicitly synthetic synthesis assets and transport."""
import _paths
import asyncio
import struct
from copy import deepcopy
import unittest
from unittest.mock import patch
import test_pet_synthesis_dispatch as query_fixture
from test_pet_synthesis_execution import pet, be, a3
from client import ProtocolError


class SynthesisExecutionDispatchTests(unittest.IsolatedAsyncioTestCase):
    asyncTearDown = query_fixture.SynthesisDispatchTests.asyncTearDown
    open = query_fixture.SynthesisDispatchTests.open
    query = query_fixture.SynthesisDispatchTests.query

    async def asyncSetUp(self):
        await query_fixture.SynthesisDispatchTests.asyncSetUp(self)
        b = self.b
        await b.on_packet(pet(0, level=20), 112)
        await b.on_packet(pet(1, level=20, sex=1), 113)
        await b.on_packet(b'\x43\0\0', 114)
        await b.on_packet(be(10000), 115)
        await b.on_packet(bytes((0x44, 10)) + struct.pack('<10H', 0, 13, *([0] * 8)), 116)
        self.profile = dict(profile_id='synthetic-only', result_resource=300,
                            main_base_level=10, sub_base_level=10)
        b._pet_synthesis_profile = lambda main, sub, result: deepcopy(self.profile)
        await self.open()
        await b.api_post('/api/pets/synthesis/query', self.query())
        await b.on_packet(bytes.fromhex('c23202320304'), 121)

    def execute_intent(self, request_id='execute'):
        b = self.b
        return dict(epoch=b.epoch, request_id=request_id, expected_service=deepcopy(b.pet_synthesis_flow.service),
            expected_query=deepcopy(b.pet_synthesis_flow.result), main_slot=0, sub_slot=1,
            expected_main=deepcopy(b.world['pets']['1:0']), expected_sub=deepcopy(b.world['pets']['1:1']),
            expected_fee=4000, expected_gold=10000, expected_profile='synthetic-only')

    async def execute(self, obj=None):
        return await self.b.api_post('/api/pets/synthesis/execute', obj or self.execute_intent())

    async def success_assets(self):
        for packet in (b'\x91\0', b'\x91\1', pet(0, resource=300, level=25), be(6000)):
            await self.b.on_packet(packet, 125)

    async def test_success_only_after_all_real_dispatch_evidence_and_single_write(self):
        b = self.b; obj = self.execute_intent()
        self.assertEqual(b.state()['pet_synthesis_service']['candidate']['fee'], 4000)
        self.assertEqual((await self.execute(obj))['status'], 'pending')
        self.assertEqual(self.sent[-1], bytes.fromhex('a0076400015050'))
        with self.assertRaises(ValueError): b.check_shop_idle()
        await self.success_assets()
        self.assertEqual(b.pet_synthesis_operation_view()['status'], 'pending')
        await b.on_packet(a3(), 126)
        op = b.pet_synthesis_operation_view()
        self.assertEqual((op['status'], op['outcome']), ('confirmed', 'success'))
        self.assertEqual(op['evidence']['result']['skill_experience'], 15)
        self.assertEqual(b.world['synthesis_techniques'][1], 15)
        self.assertTrue(op['technique_growth_verified'])
        self.assertEqual(op['synthesis_techniques_before'][1], 13)
        self.assertEqual(op['synthesis_techniques_after'][1], 15)
        self.assertEqual((await self.execute(obj))['status'], 'confirmed')
        self.assertEqual(sum(p[0] == 0xa0 for p in self.sent), 1)
        self.assertIsNone(b.pet_synthesis_flow.result)
        self.assertIsNone(b.pet_synthesis_service_view()['candidate'])
        self.assertFalse(self.aborted)

    async def test_actual_random_failure_is_paid_and_distinct_from_tax_refusal(self):
        await self.execute()
        for packet in (pet(0, level=17, dead=True), pet(1, level=17, sex=1, dead=True), be(6000), a3(0, experience=14)):
            await self.b.on_packet(packet, 125)
        op = self.b.pet_synthesis_operation_view()
        self.assertEqual((op['status'], op['outcome']), ('confirmed', 'failure'))
        self.assertEqual(self.b.world['player']['gold'], 6000)
        self.assertEqual(self.b.world['pets']['1:1']['variant'], 1)
        self.assertEqual(self.b.world['synthesis_techniques'][1], 14)

    async def test_new_pet_open_empty_slot_does_not_trigger_conflict_recovery(self):
        await self.execute()
        for packet in (b'\x91\0',b'\x91\1',pet(0,resource=300,level=25,equipment=1),be(6000),a3()):
            await self.b.on_packet(packet,125)
        op=self.b.pet_synthesis_operation_view()
        self.assertEqual((op['status'],op['outcome']),('confirmed','success'))
        self.assertEqual(self.b.world['pets']['1:0']['equipment_slots'],1)
        self.assertEqual(self.b.world['pets']['1:0']['equipment_items'],[0,0,0])
        self.assertTrue(op['technique_growth_verified']);self.assertFalse(self.aborted)
        self.assertEqual(sum(p[0]==0xa0 for p in self.sent),1)

    async def test_query_accepts_open_capacity_with_all_item_slots_empty(self):
        await self.b.on_packet(pet(0,level=20,equipment=3),125)
        result=await self.b.api_post('/api/pets/synthesis/query',self.query('open-capacity-query'))
        self.assertEqual(result['status'],'pending')
        self.assertEqual(self.sent[-1][0],0xc1)
        self.assertFalse(self.aborted)

    async def test_short_tax_reply_rejected_without_assets(self):
        await self.execute()
        await self.b.on_packet(bytes.fromhex('a30000'), 125)
        op = self.b.pet_synthesis_operation_view()
        self.assertEqual((op['status'], op['outcome']), ('rejected', 'tax_rejected'))
        self.assertEqual(self.b.world['player']['gold'], 10000)
        self.assertFalse(self.aborted)

    async def test_current_query_profile_and_gold_are_all_required(self):
        for key, value in (('expected_fee', 1), ('expected_gold', 9999),
                           ('expected_profile', 'untrusted'), ('main_slot', True)):
            obj = self.execute_intent(); obj[key] = value
            with self.assertRaises(ValueError): await self.execute(obj)
        obj = self.execute_intent();obj['expected_query']['effective_rate'] = 99
        with self.assertRaises(ValueError): await self.execute(obj)
        self.b._pet_synthesis_profile = lambda *args: None
        with self.assertRaises(ValueError): await self.execute()
        self.assertFalse(any(p[0] == 0xa0 for p in self.sent))

    async def test_waiting_write_source_change_sends_nothing_and_never_confirms(self):
        async def send(body, guard):
            await self.b.on_packet(pet(0, level=21), 123)
            if not guard(): raise ProtocolError('guard declined')
            self.sent.append(body)
        self.b.client.send_guarded = send
        result = await self.execute()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertFalse(any(p[0] == 0xa0 for p in self.sent))
        self.assertTrue(self.aborted)

    async def test_same_profile_id_with_changed_recipe_is_refused_before_write(self):
        async def send(body, guard):
            self.profile['result_resource'] = 301
            if not guard(): raise ProtocolError('guard declined')
            self.sent.append(body)
        self.b.client.send_guarded = send
        result = await self.execute()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertFalse(any(p[0] == 0xa0 for p in self.sent))
        self.assertTrue(self.aborted)

    async def test_packets_inside_drain_confirm_even_if_drain_then_errors(self):
        async def send(body, guard):
            if not guard(): raise ProtocolError('guard declined')
            self.sent.append(body)
            await self.success_assets();await self.b.on_packet(a3(), 126)
            raise ProtocolError('late drain error')
        self.b.client.send_guarded = send
        self.assertEqual((await self.execute())['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_full_inventory_is_not_an_ack_and_late_a3_cannot_repair(self):
        await self.execute()
        await self.b.on_packet(b'\x68\0\0', 124)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'unconfirmed')
        await self.b.on_packet(a3(), 127)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_close_pending_keeps_shared_lock_then_can_accept_current_reply(self):
        await self.execute()
        await self.b.api_post('/api/pets/synthesis/close', dict(epoch=self.b.epoch, request_id='synthesis-open'))
        with self.assertRaises(ValueError): self.b.check_shop_idle()
        await self.success_assets();await self.b.on_packet(a3(), 126)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'confirmed')
        self.assertIsNone(self.b.pet_synthesis_flow.service)

    async def test_unrelated_assets_or_wrong_skill_never_confirm(self):
        await self.execute(); await self.success_assets()
        await self.b.on_packet(a3(skill=3), 126)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_wrong_technique_experience_never_confirms_even_with_pet_and_gold(self):
        await self.execute();await self.success_assets()
        await self.b.on_packet(a3(experience=9999), 126)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'conflict')
        self.assertFalse(self.b.world['synthesis_techniques_complete'])
        self.assertTrue(self.aborted)

    async def test_technique_snapshot_while_pending_cannot_backfill_confirmation(self):
        await self.execute();await self.success_assets()
        await self.b.on_packet(bytes((0x44, 10)) + struct.pack('<10H', 0, 15, *([0] * 8)), 126)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        await self.b.on_packet(a3(), 127)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'unconfirmed')

    async def test_new_technique_snapshot_invalidates_old_query_permission(self):
        obj = self.execute_intent()
        await self.b.on_packet(bytes((0x44, 10)) + struct.pack('<10H', 0, 14, *([0] * 8)), 122)
        self.assertIsNone(self.b.pet_synthesis_flow.result)
        with self.assertRaises(ValueError):await self.execute(obj)
        self.assertFalse(any(p[0] == 0xa0 for p in self.sent))

    async def test_malformed_44_cannot_count_toward_entry_or_modify_state(self):
        before = deepcopy(self.b.world['synthesis_techniques'])
        self.b.seen.discard(0x44)
        with self.assertRaises(ValueError):await self.b.on_packet(b'\x44\x0a\0', 122)
        self.assertNotIn(0x44, self.b.seen)
        self.assertEqual(self.b.world['synthesis_techniques'], before)

    async def test_unowned_current_a3_is_absolute_state_but_not_an_intent_ack(self):
        await self.b.on_packet(a3(experience=20), 122)
        self.assertEqual(self.b.world['synthesis_techniques'][1], 20)
        self.assertIsNone(self.b.pet_synthesis_operation_view())
        self.assertIsNone(self.b.pet_synthesis_flow.result)

    async def test_role_change_invalidates_before_later_result(self):
        await self.execute()
        self.b.world['player']['free_points'] += 1
        await self.b.on_packet(b'\x91\0', 125)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_fresh_entry_keeps_old_unconfirmed_history_and_no_resend(self):
        await self.execute();await self.b.on_packet(b'\x91\0', 125)
        self.b.set_phase('reconnecting')
        before = list(self.sent)
        await self.b.on_packet(self.packets[0], 130)
        op = self.b.pet_synthesis_operation_view()
        self.assertEqual(op['status'], 'unconfirmed')
        self.assertTrue(op['prior_session'])
        self.assertIsNone(self.b.pet_synthesis_execution_pending)
        self.assertEqual(self.sent, before)


class ExpansionRecipeDispatchTests(unittest.IsolatedAsyncioTestCase):
    """Real profile provider, synthetic inventory, transport and results."""
    asyncTearDown = query_fixture.SynthesisDispatchTests.asyncTearDown
    open = query_fixture.SynthesisDispatchTests.open
    query = query_fixture.SynthesisDispatchTests.query
    execute = SynthesisExecutionDispatchTests.execute

    async def asyncSetUp(self):
        await query_fixture.SynthesisDispatchTests.asyncSetUp(self)
        await self.b.on_packet(b'\x43\0\0', 112)
        await self.b.on_packet(be(10000), 113)
        await self.b.on_packet(bytes((0x44, 10)) + struct.pack('<10H', 0, 13, *([0] * 8)), 114)
        await self.open()

    async def select(self, main=121, sub=216, level=7, sex=1, rate=50, request='pair'):
        await self.b.on_packet(pet(0, resource=main, level=level), 121)
        await self.b.on_packet(pet(1, resource=sub, level=13, sex=sex), 122)
        await self.b.api_post('/api/pets/synthesis/query', self.query(request))
        self.assertIsNone(self.b.pet_synthesis_service_view()['candidate'])
        await self.b.on_packet(bytes((0xc2, rate, 2, 50, 3, 4)), 123)
        return self.b.pet_synthesis_service_view()['candidate']

    def execute_intent(self):
        return dict(SynthesisExecutionDispatchTests.execute_intent(self),
                    expected_profile='t1802-type2-121-216-227-v1', expected_fee=2000)

    async def test_direction_and_level_sex_and_current_query_still_required(self):
        for i, change in enumerate((dict(main=216, sub=121, level=13), dict(level=6), dict(sex=0), dict(rate=0))):
            self.assertIsNone(await self.select(request=f'bad-{i}', **change))
        self.assertFalse(any(row[0] == 0xa0 for row in self.sent))

    async def test_t1802_success_needs_new_pet_debit_and_a3_and_does_not_resend(self):
        selected = await self.select()
        self.assertEqual((selected['profile_id'], selected['fee']), ('t1802-type2-121-216-227-v1', 2000))
        request = self.execute_intent()
        for patch in (dict(expected_profile='t655-type2-121-216-227-v1'), dict(expected_fee=1999)):
            with self.assertRaises(ValueError):
                await self.execute(dict(request, **patch))
        self.assertEqual((await self.execute(request))['status'], 'pending')
        for packet in (b'\x91\0', b'\x91\1', pet(0, resource=227, level=25), be(8000)):
            await self.b.on_packet(packet, 125)
            self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'pending')
        await self.b.on_packet(a3(227), 126)
        receipt = await self.execute(request)
        self.assertEqual((receipt['status'], receipt['outcome']), ('confirmed', 'success'))
        self.assertEqual(self.b.world['synthesis_techniques'][1], 15)
        self.assertEqual(sum(p[0] == 0xa0 for p in self.sent), 1)

    async def test_base_level_losses_only_confirm_after_actual_payment_and_failure(self):
        await self.select()
        await self.execute()
        for packet in (b'\x91\0', b'\x91\1', be(8000), a3(0, experience=14)):
            await self.b.on_packet(packet, 125)
        receipt = self.b.pet_synthesis_operation_view()
        self.assertEqual((receipt['status'], receipt['outcome']), ('confirmed', 'failure'))
        self.assertEqual(self.b.world['synthesis_techniques'][1], 14)
        self.assertEqual(self.b.world['player']['gold'], 8000)


if __name__ == '__main__': unittest.main()
