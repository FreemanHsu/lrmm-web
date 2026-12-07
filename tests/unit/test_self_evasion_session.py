"""Offline fixed-evasion session; isolated RUNTIME and fake Connection writer.

Entry fixtures are historical; casts/stats/alarms/effects are synthetic. No
network, accounts, SQL, real journals, local effect expiry or save claims.
"""
import _paths
import asyncio
from copy import deepcopy
import itertools
import struct
import unittest
from unittest.mock import patch

import standalone
from self_evasion_session import SelfEvasionSession, PROFILE
import test_standalone
import test_pet_summon_session as fixture
import test_selfheal_session as heal_fixture

WIRED = issubclass(standalone.StandaloneBridge, SelfEvasionSession)
Base = (standalone.StandaloneBridge if WIRED else
        type('EvasionTestBase', (SelfEvasionSession, standalone.StandaloneBridge), {}))


class EvasionBridge(Base):
    def _evasion_profile(self):
        return deepcopy(PROFILE)

    def observe_skill_effect_state(self, body):
        event = super().observe_skill_effect_state(body)
        if not WIRED:
            self.observe_evasion_effect(event)
        return event

    async def on_packet(self, body, timestamp):
        await super().on_packet(body, timestamp)
        if not WIRED and self.world:
            self.check_evasion_continuity()


class SelfEvasionSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', EvasionBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        rows = b''.join(struct.pack('<BBH4x', *row) for row in ((1, 1, 4), (6, 5, 70)))
        await self.receive(b'\x4a\x02' + rows)
        player = self.b.world['player']
        player['stats'][10:14] = [100, 100, 100, 100]
        player.update(hp=100, max_hp=100, status=0)
        self.obj = dict(epoch=self.b.epoch, request_id='evasion', expected=dict(skill=1, level=1, mp=100))
        self.frames.clear()
        self.aborted = False
        self.writes = []

        async def send(entity, guard):
            def recorded():
                if not guard():
                    return False
                self.writes.append(entity)
                return True
            # Only a synthetic payload enters the real Connection lock.
            await self.b.client.send_guarded(b'\x98\x03\x01\x03\x00\x00FAKE!', recorded)
        self.b.client.send_self_evasion_guarded = send

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self, body):
        await self.b.on_packet(body, 200 + self.b.skill_rx_seq)

    async def submit(self, **changes):
        return await self.b.api_post('/api/skill/self-evasion', self.obj | changes)

    def result(self):
        return deepcopy(self.b.world['skill_operation'])

    async def mp(self, value=93):
        await self.receive(struct.pack('<BBBH', 0xbd, 3, 11, value))

    async def alarm(self, value=1, skill=1, target=None):
        entity = self.b.world['player']['entity_id'] if target is None else target
        await self.receive(struct.pack('<BHBHH', 0x99, (3 << 13) | (3 << 10) | entity, value, skill, 0xbeef))

    async def effect(self, action=0, skill=1, effect=1):
        await self.receive(struct.pack('<BBHBBBB', 0x45, 3, self.b.world['player']['entity_id'], action, 1, skill, effect))

    async def test_visual_diagnostic_only_matches_current_success_without_tail_value(self):
        await self.submit()
        await self.alarm(skill=6)
        self.assertFalse([e for e in self.b.events if e.get('type')=='self_evasion_visual'])
        await self.alarm()
        rows=[e for e in self.b.events if e.get('type')=='self_evasion_visual']
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]['zero_value'])
        self.assertNotIn('value',rows[0])
        self.assertEqual(self.result()['status'],'pending')

    async def confirm(self):
        await self.mp()
        await self.alarm()
        await self.effect()

    async def expire(self, timer=None):
        with patch('self_evasion_session.REPLY_TIMEOUT', 0):
            await (self.timers.pop() if timer is None else timer)

    async def queued(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(30):
            if self.b.skill_intent is not None:
                break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.skill_intent)
        return lock, task

    async def test_three_real_observations_without_hp_and_single_cached_send(self):
        before = deepcopy(self.b.world['player'])
        first = await self.submit()
        self.assertEqual(first['status'], 'pending')
        self.assertEqual(self.b.world['player'], before)
        await self.mp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'pending')
        await self.effect()
        result = self.result()
        self.assertEqual(result['status'], 'confirmed')
        self.assertTrue(all(result[k] for k in ('mp_observed', 'success_observed', 'effect_observed')))
        self.assertNotIn('hp_observed', result)
        self.assertEqual(result['expected'], dict(mp=100, cost=7, effect=1))
        self.assertEqual(await self.submit(), result)
        result['expected']['mp'] = 0
        self.assertEqual(self.result()['expected']['mp'], 100)
        self.assertEqual(len(self.writes), 1)
        self.assertFalse(self.aborted)
        self.b.check_skill_idle()

    async def test_all_six_evidence_orders_confirm(self):
        for order in itertools.permutations(('mp', 'alarm', 'effect')):
            await self.submit(request_id='order-' + '-'.join(order))
            for name in order:
                await getattr(self, name)()
            self.assertEqual(self.result()['status'], 'confirmed', order)
            await self.effect(action=1, skill=99)
            self.b.world['player']['stats'][11] = 100
            self.b.skill_cooldown_until = 0
        self.assertEqual(len(self.writes), 6)

    async def test_complete66_effect_restore_never_supplies_missing_ack(self):
        await self.submit()
        await self.mp()
        await self.effect()
        old_timer = self.timers.pop()
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.reset_skill_entry()
        self.b.reset_skill_effect_entry()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.b.world['skill_effects']['effects'], [dict(skill=1, effect=1)])
        before = deepcopy(self.b.world), len(self.b.events)
        await self.expire(old_timer)
        self.assertEqual((self.b.world, len(self.b.events)), before)
        with self.assertRaises(ValueError):
            await self.submit(epoch=self.b.epoch)
        self.assertEqual(len(self.writes), 1)

    async def test_unknown_refusal_not_copied_from_heal_rejection_profile(self):
        await self.submit()
        await self.alarm(2)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.result()['raw_result'], 2)
        self.assertTrue(self.aborted)
        self.assertEqual(await self.submit(), self.result())
        self.assertEqual(len(self.writes), 1)

    async def test_refusal_after_mp_is_conflict_no_refund(self):
        await self.submit()
        await self.mp()
        await self.alarm(14)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.b.world['player']['stats'][11], 93)
        self.assertTrue(self.aborted)

    async def test_other_alarm_does_not_start_cooldown_or_confirm(self):
        await self.submit()
        await self.alarm(skill=6)
        await self.alarm(target=1023)
        self.assertEqual(self.b.skill_cooldown_until, 0)
        self.assertFalse(self.result()['success_observed'])
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_shared_five_second_cooldown_blocks_both_skill_paths(self):
        with patch('bridge.now', return_value=10000):
            await self.submit()
            await self.confirm()
        self.assertEqual(self.b.skill_cooldown_until, 15000)
        with patch('bridge.now', return_value=14001):
            with self.assertRaisesRegex(ValueError, '共享冷却'):
                await self.submit(request_id='new', expected=dict(skill=1, level=1, mp=93))
            with self.assertRaisesRegex(ValueError, '共享冷却'):
                await self.b.cast_self_heal(dict(epoch=self.b.epoch, request_id='heal', expected=dict(skill=6, level=5)))
        self.assertEqual(len(self.writes), 1)
        with patch('bridge.now', return_value=15000):
            self.assertEqual((await self.submit(request_id='new', expected=dict(skill=1, level=1, mp=93)))['status'], 'pending')

    async def test_existing_heal_cooldown_blocks_evasion(self):
        self.b.skill_cooldown_until = 14000
        with patch('bridge.now', return_value=13999), self.assertRaisesRegex(ValueError, '共享冷却'):
            await self.submit()
        self.assertEqual(self.writes, [])

    async def test_schema_exact_types_and_no_profile_identity_target(self):
        for changes in ({'epoch': True}, {'epoch': 2**53}, {'request_id': ''}, {'request_id': '中文'},
                        {'target': 'self'}, {'profile': PROFILE}, {'entity': 1},
                        {'expected': {}}, {'expected': dict(skill=True, level=1, mp=100)},
                        {'expected': dict(skill=1, level=2, mp=100)},
                        {'expected': dict(skill=1, level=1, mp=True)},
                        {'expected': dict(skill=1, level=1, mp=99)},
                        {'expected': dict(skill=1, level=1, mp=100, cost=7)}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                await self.submit(**changes)
        self.assertEqual(self.frames, [])

    async def test_internal_profile_and_capability_copies_fail_closed(self):
        view = self.b.evasion_capability_view()
        self.assertEqual(view, dict(skill=1, level=1, target='self', mp_cost=7, cooldown_ms=5000))
        view['mp_cost'] = 1
        self.assertEqual(self.b.evasion_capability_view()['mp_cost'], 7)
        for profile in (None, PROFILE | {'mp_cost': True}, PROFILE | {'duration_ms': 4}):
            with patch.object(self.b, '_evasion_profile', return_value=profile):
                self.assertIsNone(self.b.evasion_capability_view())
                with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames, [])

    async def test_same_id_concurrent_cache_and_different_semantics(self):
        results = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(*results)
        with self.assertRaises(ValueError):
            await self.submit(expected=dict(skill=1, level=1, mp=99))
        with self.assertRaises(ValueError):
            await self.b.cast_self_heal(dict(epoch=self.b.epoch, request_id='evasion', expected=dict(skill=6, level=5)))
        with self.assertRaises(ValueError):
            await self.submit(request_id='different')
        self.assertEqual(len(self.writes), 1)

    async def test_heal_id_cannot_be_reused_for_evasion(self):
        self.b.skill_requests['evasion'] = dict(kind='self_heal', status='confirmed')
        with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.writes, [])

    async def test_shared_256_limit_preserves_existing_receipt(self):
        await self.submit()
        self.b.skill_requests.update({f'old-{i}': dict(kind='self_heal') for i in range(255)})
        self.assertEqual((await self.submit())['status'], 'pending')
        with self.assertRaisesRegex(ValueError, '上限'):
            await self.submit(request_id='overflow')
        self.assertEqual(len(self.b.skill_requests), 256)
        self.assertEqual(len(self.writes), 1)

    async def test_complete_assets_owner_and_shared_gates(self):
        for owner, field in ((self.b, 'growth_pending'), (self.b, 'equipment_pending'),
                             (self.b, 'skill_learning_pending'), (self.b, 'skill_allocation_pending'),
                             (self.b, 'shop_sale_pending'), (self.b, 'shop_purchase_intent'),
                             (self.b, 'pending'), (self.b, 'inventory_intent'),
                             (self.b, 'pet_revive_scroll_pending'),
                             (self.b.dialog_session, 'pending'), (self.b.shop_session, 'pending')):
            with self.subTest(field=field), patch.object(owner, field, object()), self.assertRaises(ValueError):
                await self.submit()
        for key in ('skills_snapshot_complete', 'pets_snapshot_complete'):
            with patch.dict(self.b.world, {key: False}), self.assertRaises(ValueError):
                await self.submit()
        with patch.object(self.b, 'owner_pet_context', None), self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames, [])

    async def test_life_mp_skill_and_character_mismatch_rejected(self):
        player = self.b.world['player']
        for change in ({'hp': 0}, {'status': 1}, {'name': 'other'}, {'type': 99}):
            with patch.dict(player, change), self.assertRaises(ValueError): await self.submit()
        for mp in (True, -1, 6, 101):
            stats = player['stats'][:]
            stats[11] = mp
            with patch.dict(player, {'stats': stats}), self.assertRaises(ValueError):
                await self.submit(expected=dict(skill=1, level=1, mp=mp))
        with patch.dict(self.b.world, {'skills': []}), self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.writes, [])

    async def test_actual_write_rechecks_full_unselected_skill_preimage(self):
        lock, task = await self.queued()
        self.b.world['skills'][1]['allocated_sp'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_actual_write_rechecks_profile_and_gold(self):
        lock, task = await self.queued()
        self.b.world['player']['gold'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_actual_write_floor_and_start_time_ignore_queued_observation(self):
        with patch('bridge.now', return_value=100) as clock:
            lock, task = await self.queued()
            await self.mp(100)
            await self.alarm()
            floor = self.b.skill_rx_seq
            clock.return_value = 200
            lock.release()
            self.assertEqual((await task)['started_ms'], 200)
        self.assertEqual(self.b.skill_intent.barrier, floor)
        self.assertEqual(self.b.skill_started_ms, 200)
        self.assertFalse(self.b.skill_intent.success_observed)
        await self.confirm()
        self.assertEqual(self.result()['started_ms'], 200)
        self.assertEqual(self.b.skill_cooldown_until, 5200)

    async def test_stats_change_without_hp_ack_and_same_value_bc_supported(self):
        await self.submit()
        stats = self.b.world['player']['stats'][:]
        stats[11] = 93
        player = self.b.world['player']
        await self.receive(struct.pack('<BB14HHB', 0xbc, 3, *stats, player['free_points'], player['budget']))
        await self.alarm()
        await self.effect()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_authoritative_growth_before_and_after_debit_keeps_three_proofs(self):
        self.b.world['player']['stats'][11]=90
        self.obj['expected']['mp']=90
        await self.submit()
        await self.mp(91)
        self.assertEqual(self.result()['status'],'pending')
        self.assertFalse(self.result()['mp_observed'])
        self.assertFalse(self.aborted)
        stats=self.b.world['player']['stats'][:];stats[11]=84
        player=self.b.world['player']
        await self.receive(struct.pack('<BB14HHB',0xbc,3,*stats,player['free_points'],player['budget']))
        await self.mp(85)
        self.assertTrue(self.result()['mp_observed'])
        await self.alarm();await self.effect()
        self.assertEqual(self.result()['status'],'confirmed')
        self.assertEqual(self.result()['expected']['mp'],90)
        self.assertEqual(len(self.writes),1)
        self.assertFalse(self.aborted)

    async def test_max_mp_change_cannot_create_debit_evidence(self):
        await self.submit()
        await self.receive(struct.pack('<BBBH',0xbd,3,13,101))
        self.assertEqual(self.result()['status'],'conflict')
        self.assertFalse(self.result()['mp_observed'])
        self.assertTrue(self.aborted)

    async def test_full_stats_max_change_plus_debit_conflicts(self):
        await self.submit()
        stats=self.b.world['player']['stats'][:];stats[11]=93;stats[13]=101
        player=self.b.world['player']
        await self.receive(struct.pack('<BB14HHB',0xbc,3,*stats,player['free_points'],player['budget']))
        self.assertEqual(self.result()['status'],'conflict')
        self.assertFalse(self.result()['mp_observed'])
        self.assertTrue(self.aborted)

    async def test_growth_without_exact_drop_does_not_confirm(self):
        self.b.world['player']['stats'][11]=90;self.obj['expected']['mp']=90
        await self.submit();await self.mp(91);await self.alarm();await self.effect()
        self.assertEqual(self.result()['status'],'pending')
        await self.expire()
        self.assertEqual(self.result()['status'],'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_growth_then_nonadjacent_net_cost_is_conflict(self):
        self.b.world['player']['stats'][11]=90;self.obj['expected']['mp']=90
        await self.submit();await self.mp(91);await self.mp(83)
        self.assertEqual(self.result()['status'],'conflict')
        self.assertFalse(self.result()['mp_observed'])

    async def test_mp_mismatch_conflicts_and_late_success_cannot_rewrite(self):
        await self.submit()
        await self.mp(92)
        result = self.result()
        self.assertEqual(result['status'], 'conflict')
        await self.alarm()
        self.assertEqual(self.result(), result)
        self.assertTrue(self.aborted)

    async def test_silent_asset_change_cannot_be_hidden_by_final_evidence(self):
        await self.submit()
        await self.mp()
        await self.alarm()
        self.b.world['player']['gold'] += 1
        await self.effect()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_continuity_detects_inventory_change_without_predicting_effect(self):
        await self.submit()
        self.b.world['inventory']['pocket']['0'] = {'bad': 1}
        self.b.check_evasion_continuity()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_missing_any_evidence_times_out_without_local_effect_end(self):
        await self.submit()
        await self.effect()
        await self.alarm()
        before = deepcopy(self.b.world['player']['effects'])
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.b.world['player']['effects'], before)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.writes), 1)

    async def test_authoritative_end_is_not_local_timer_and_ignores_old_skill(self):
        await self.submit()
        await self.confirm()
        await self.expire()
        self.assertEqual(self.b.world['skill_effects']['effects'], [dict(skill=1, effect=1)])
        await self.effect(action=1, skill=99)
        self.assertEqual(self.b.world['skill_effects']['effects'], [])
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_confirmed_before_drain_error_is_never_downgraded(self):
        async def confirm_fail():
            await self.confirm()
            raise OSError('synthetic late drain failure')
        self.drain_hook = confirm_fail
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.writes), 1)

    async def test_send_timeout_is_unknown_once(self):
        async def block(): await asyncio.Event().wait()
        self.drain_hook = block
        with patch('self_evasion_session.SEND_TIMEOUT', .01):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.writes), 1)

    async def test_send_cancel_is_unknown_once(self):
        entered = asyncio.Event()
        async def block():
            entered.set()
            await asyncio.Event().wait()
        self.drain_hook = block
        task = asyncio.create_task(self.submit())
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.writes), 1)

    async def test_owner_replacement_waiting_on_lock_has_zero_write_no_new_abort(self):
        lock, task = await self.queued()
        self.b.entry_generation += 1
        self.b.reset_skill_entry()
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        before = deepcopy(self.b.world), len(self.b.events)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertFalse(self.aborted)
        self.assertEqual((self.b.world, len(self.b.events)), before)

    async def test_changed_character_hides_prior_receipt_and_old_callbacks(self):
        await self.submit()
        old_timer = self.timers.pop()
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.world['player']['name'] = 'other-character'
        self.b.client.character['name'] = 'other-character'
        self.b.reset_skill_entry()
        self.assertIsNone(self.result())
        before = deepcopy(self.b.world), len(self.b.events)
        await self.expire(old_timer)
        self.assertEqual((self.b.world, len(self.b.events)), before)
        self.assertFalse(self.aborted)

    async def test_old_timer_cannot_touch_later_same_entry_cast(self):
        await self.submit()
        old_timer = self.timers.pop()
        await self.confirm()
        self.b.skill_cooldown_until = 0
        await self.submit(request_id='next', expected=dict(skill=1, level=1, mp=93))
        before = self.result()
        await self.expire(old_timer)
        self.assertEqual(self.result(), before)
        self.assertFalse(self.aborted)

    async def test_complete66_ordered_duplicates_are_valid_effect_preimage(self):
        self.b.world['player']['effects'] = [dict(kind=9, slot=3), dict(kind=8, slot=2), dict(kind=7, slot=3)]
        self.b.reset_skill_effect_entry()
        await self.submit()
        await self.confirm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['skill_effects']['effects'],
                         [dict(skill=1, effect=1), dict(skill=8, effect=2), dict(skill=7, effect=3)])

    async def test_effect_end_before_mp_and_alarm_keeps_actual_start_evidence(self):
        await self.submit()
        await self.effect()
        await self.effect(action=1, skill=99)
        await self.mp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['skill_effects']['effects'], [])
        self.assertFalse(self.aborted)

    async def test_mp_and_alarm_without_45_cannot_confirm(self):
        await self.submit()
        await self.mp()
        await self.alarm()
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.result()['effect_observed'])
        self.assertEqual(len(self.writes), 1)

    async def test_mp_and_45_without_alarm_cannot_confirm(self):
        await self.submit()
        await self.mp()
        await self.effect()
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.result()['success_observed'])
        self.assertEqual(len(self.writes), 1)

    async def test_profile_changed_under_write_lock_has_zero_bytes(self):
        lock, task = await self.queued()
        with patch.object(self.b, '_evasion_profile', return_value=None):
            lock.release()
            self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_changed_zone_drain_never_publishes_into_replacement(self):
        async def replace():
            self.b.client.zone = object()
            self.b.world = deepcopy(self.b.world)
            self.b.epoch += 1
            self.b.reset_skill_entry()
            self.after_replacement = deepcopy(self.b.world), len(self.b.events)
            raise OSError('late old write failure')
        self.drain_hook = replace
        self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertEqual((self.b.world, len(self.b.events)), self.after_replacement)
        self.assertFalse(self.aborted)

    async def test_heal_waiting_for_lock_cannot_take_competing_evasion_receipt(self):
        lock, evasion = await self.queued()
        heal = asyncio.create_task(self.b.cast_self_heal(dict(epoch=self.b.epoch,
            request_id='evasion', expected=dict(skill=6, level=5))))
        lock.release()
        self.assertEqual((await evasion)['status'], 'pending')
        with self.assertRaises(ValueError): await heal
        self.assertEqual(len(self.writes), 1)


class OriginalHealRegression(heal_fixture.SelfHealSessionTests):
    """Run the complete existing heal contract through the new subclass."""
    async def asyncSetUp(self):
        patched = patch.object(standalone, 'StandaloneBridge', EvasionBridge)
        patched.start()
        self.addCleanup(patched.stop)
        await super().asyncSetUp()


if __name__ == '__main__':
    unittest.main()
