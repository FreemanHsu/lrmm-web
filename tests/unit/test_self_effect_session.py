"""T694 synthetic offline family casts; no live config or skill-use claim."""
import _paths
import asyncio
from copy import deepcopy
import itertools
import json
import unittest
from unittest.mock import patch

import test_self_evasion_session as fixture
from self_evasion_intent import SelfEffect
from self_evasion_session import SelfEvasionSession
from skill_family_profiles import original_profile
from skill_cast import self_effect_request


class SelfEffectEvidenceTests(unittest.TestCase):
    def test_all_24_profiles_all_six_orders_and_adjacent_mp_growth(self):
        for skill in (1, 2, 3, 7):
            for level in range(1, 8):
                profile = original_profile(skill, level)
                if profile is None:
                    continue
                for order in itertools.permutations(('mp', 'alarm', 'effect')):
                    with self.subTest(skill=skill, level=level, order=order):
                        op = SelfEffect('cast', 7, 20, mp=90, max_mp=100,
                            skill=skill, level=level, cost=profile.mp_cost, effect=profile.effect)
                        op.observe_stats({11: 91}, 21)
                        self.assertFalse(op.mp_observed)
                        observations = dict(
                            mp=lambda seq: op.observe_stats({11: 91-profile.mp_cost}, seq),
                            alarm=lambda seq: op.observe_alarm(dict(caster_kind=3, target_kind=3,
                                target_id=7, skill=skill, raw_result=1), seq),
                            effect=lambda seq: op.observe_effect(dict(kind=3, entity=7, action=0,
                                effects=[dict(skill=skill, effect=profile.effect)]), seq))
                        for seq, name in enumerate(order, 22):
                            observations[name](seq)
                        self.assertEqual(op.status, 'confirmed')
                        self.assertEqual(op.public()['kind'], 'self_effect')
                        self.assertEqual((op.public()['skill'], op.public()['level']), (skill, level))
                        self.assertEqual(op.mp_evidence['before']-op.mp_evidence['after'], profile.mp_cost)


class SelfEffectSessionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUpBase = fixture.SelfEvasionSessionTests.asyncSetUp
    asyncTearDown = fixture.SelfEvasionSessionTests.asyncTearDown
    receive = fixture.SelfEvasionSessionTests.receive
    result = fixture.SelfEvasionSessionTests.result
    mp = fixture.SelfEvasionSessionTests.mp
    alarm = fixture.SelfEvasionSessionTests.alarm
    effect = fixture.SelfEvasionSessionTests.effect
    expire = fixture.SelfEvasionSessionTests.expire
    queued = fixture.SelfEvasionSessionTests.queued

    async def asyncSetUp(self):
        await self.asyncSetUpBase()
        self.b._self_effect_profile = lambda skill, level: (p.session_parameters() if (p:=original_profile(skill, level)) is not None else None)
        async def send(entity, skill, guard):
            def recorded():
                if not guard():
                    return False
                self.writes.append((entity, skill))
                return True
            await self.b.client.send_guarded(self_effect_request(entity, b'FAKE!', skill), recorded)
        self.b.client.send_self_effect_guarded = send
        self.select(7, 1)

    def select(self, skill, level):
        self.profile = original_profile(skill, level)
        self.b.world['skills'] = [dict(skill=skill, level=level, allocated_sp=999),
                                  dict(skill=6, level=5, allocated_sp=70)]
        self.obj = dict(epoch=self.b.epoch, request_id=f'effect-{skill}-{level}',
                        expected=dict(skill=skill, level=level, mp=self.b.world['player']['stats'][11]))

    async def submit(self, **changes):
        return await self.b.cast_self_effect(self.obj | changes)

    async def confirm(self):
        await self.mp(self.obj['expected']['mp']-self.profile.mp_cost)
        await self.alarm(skill=self.profile.skill)
        await self.effect(skill=self.profile.skill, effect=self.profile.effect)

    async def test_all_24_learned_profiles_use_correct_sender_cost_effect_cooldown(self):
        for skill in (1, 2, 3, 7):
            for level in range(1, 8):
                if original_profile(skill, level) is None:
                    continue
                self.b.world['player']['stats'][11] = 100
                self.b.skill_cooldown_until = 0
                self.select(skill, level)
                with self.subTest(skill=skill, level=level), patch('bridge.now', return_value=10000):
                    await self.submit()
                    await self.confirm()
                    result = self.result()
                    self.assertEqual(result['status'], 'confirmed')
                    self.assertEqual((result['skill'], result['level']), (skill, level))
                    self.assertEqual(result['expected']['cost'], self.profile.mp_cost)
                    self.assertEqual(self.b.skill_cooldown_until, 10000+self.profile.cooldown_ms)
                    self.assertEqual(self.writes[-1][1], skill)
                    self.assertEqual(await self.submit(), result)
                    await self.effect(action=1, skill=99, effect=self.profile.effect)
        self.assertEqual(len(self.writes), 24)
        self.assertFalse(self.aborted)
        self.assertFalse([e for e in self.b.events if e.get('type') == 'self_evasion_visual'])

    async def test_profile_availability_is_bounded_exact_copied_and_disabled_by_default(self):
        self.assertIsNone(SelfEvasionSession._self_effect_profile(self.b, 7, 1))
        self.assertEqual(len(self.b.self_effect_capability_view()['profiles']), 24)
        view = self.b.self_effect_capability_view()
        view['profiles'][0]['mp_cost'] = 0
        self.assertEqual(self.b.self_effect_capability_view()['profiles'][0]['mp_cost'], 7)
        base = self.profile.session_parameters()
        for key in base:
            invalid = base | {key: 'other' if type(base[key]) is str else base[key]+1}
            with patch.object(self.b, '_self_effect_profile', return_value=invalid):
                with self.assertRaises(ValueError):
                    await self.submit()
                self.assertNotIn(base, self.b.self_effect_capability_view()['profiles'])
        for invalid in (None, base | {'mp_cost': True}, base | {'permission': True}):
            with patch.object(self.b, '_self_effect_profile', return_value=invalid):
                self.assertEqual(self.b.self_effect_capability_view(), dict(profiles=[]))
                with self.assertRaises(ValueError):
                    await self.submit()
        self.assertEqual(self.frames, [])

    async def test_exact_schema_learned_level_and_no_client_permission(self):
        for change in ({'profile': self.profile.session_parameters()}, {'target': 'self'}, {'entity': 1},
                       {'epoch': True}, {'request_id': ''}, {'expected': {}},
                       {'expected': dict(skill=7, level=1, mp=True)},
                       {'expected': dict(skill=True, level=1, mp=100)},
                       {'expected': dict(skill=7, level=2, mp=100)},
                       {'expected': dict(skill=7, level=1, mp=99)},
                       {'expected': dict(skill=6, level=5, mp=100)},
                       {'expected': dict(skill=7, level=6, mp=100)}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.submit(**change)
        self.assertEqual(self.frames, [])

    async def test_same_slot_blocks_same_or_other_skill_until_authoritative_end(self):
        for skill in (7, 99):
            await self.effect(skill=skill, effect=5)
            with self.assertRaisesRegex(ValueError, '效果槽'):
                await self.submit()
            await self.effect(action=1, skill=99, effect=5)
        self.assertEqual(self.frames, [])
        await self.submit()
        await self.confirm()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_effect_occupancy_rechecked_in_actual_write_lock(self):
        lock, task = await self.queued()
        await self.effect(skill=99, effect=5)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_learned_level_rechecked_in_actual_write_lock(self):
        lock, task = await self.queued()
        self.b.world['skills'][0]['level'] = 2
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_trusted_profile_rechecked_in_actual_write_lock(self):
        lock, task = await self.queued()
        with patch.object(self.b, '_self_effect_profile', return_value=None):
            lock.release()
            self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_rx_floor_and_shared_cooldown_use_selected_profile(self):
        with patch('bridge.now', return_value=100) as clock:
            lock, task = await self.queued()
            await self.mp(100)
            await self.alarm(skill=7)
            floor = self.b.skill_rx_seq
            clock.return_value = 200
            lock.release()
            await task
            self.assertEqual(self.b.skill_intent.barrier, floor)
            self.assertFalse(self.result()['success_observed'])
            await self.confirm()
        self.assertEqual(self.b.skill_cooldown_until, 3200)
        with patch('bridge.now', return_value=3199), self.assertRaisesRegex(ValueError, '共享冷却'):
            await self.b.cast_self_heal(dict(epoch=self.b.epoch, request_id='heal', expected=dict(skill=6, level=5)))
        # Occupied duration3300ms can outlast cooldown3000ms. No local expiry.
        with patch('bridge.now', return_value=999999), self.assertRaisesRegex(ValueError, '效果槽'):
            await self.submit(request_id='next', expected=dict(skill=7, level=1, mp=90))

    async def test_wrong_skill_alarm_and_wrong_effect_id_cannot_complete(self):
        await self.submit()
        await self.mp(90)
        await self.alarm(skill=1)
        await self.effect(skill=7, effect=7)
        self.assertFalse(self.result()['success_observed'])
        self.assertFalse(self.result()['effect_observed'])
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_wrong_skill_in_target_effect_slot_is_conflict(self):
        await self.submit()
        await self.effect(skill=1, effect=5)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_growth_exact_debit_and_no_refund_after_unknown_reply(self):
        self.b.world['player']['stats'][11] = 90
        self.obj['expected']['mp'] = 90
        await self.submit()
        await self.mp(91)
        await self.mp(81)
        await self.mp(82)
        await self.alarm(value=4, skill=7)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.result()['mp_observed'])
        self.assertEqual(self.b.world['player']['stats'][11], 82)
        self.assertEqual(len(self.writes), 1)

    async def test_current_complete_effects_required_even_after_end(self):
        from skill_effects import reset_skill_effect_state
        self.b._skill_effect_state = reset_skill_effect_state(self.b.epoch, self.b.world['player']['entity_id'])
        self.b.world['skill_effects'] = self.b._skill_effect_state.public()
        await self.effect(action=1, skill=99, effect=5)
        with self.assertRaises(ValueError):
            await self.submit()
        self.assertEqual(self.frames, [])

    async def test_complete66_recovery_is_history_not_missing_ack(self):
        await self.submit()
        await self.mp(90)
        await self.alarm(skill=7)
        old_timer = self.timers.pop()
        # Real production66 dispatcher with historical entry + synthetic tail.
        entry_rows = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        entry = next(bytes.fromhex(row) for row in entry_rows['entry_packets'] if row.startswith('66'))
        self.assertEqual(entry[-1], 0)
        self.b.set_phase('entering')
        self.b.epoch += 1
        await self.receive(entry[:-1] + bytes([1, 7, 5]))
        self.assertTrue(self.b.world['skill_effects']['complete'])
        self.assertEqual(self.b.world['skill_effects']['effects'], [dict(skill=7, effect=5)])
        history = self.result()
        self.assertEqual(history['status'], 'unconfirmed')
        self.assertTrue(history['prior_session'])
        self.assertFalse(history['effect_observed'])
        before = deepcopy(self.b.world), len(self.b.events)
        await self.expire(old_timer)
        self.assertEqual((self.b.world, len(self.b.events)), before)
        self.assertEqual(len(self.writes), 1)
        with self.assertRaises(ValueError):
            await self.submit(epoch=self.b.epoch)
        self.b.client.character['name'] = 'Other'
        self.b.world['player']['name'] = 'Other'
        self.b.reset_skill_entry()
        self.assertIsNone(self.result())

    async def test_cached_request_cannot_change_kind_level_or_bypass_shared_lock(self):
        self.select(1, 1)
        lock, task = await self.queued()
        legacy = asyncio.create_task(self.b.cast_self_evasion(deepcopy(self.obj)))
        heal = asyncio.create_task(self.b.cast_self_heal(dict(epoch=self.b.epoch,
            request_id=self.obj['request_id'], expected=dict(skill=6, level=5))))
        lock.release()
        first = await task
        for competing in (legacy, heal):
            with self.assertRaises(ValueError):
                await competing
        self.assertEqual(await self.submit(), first)
        with self.assertRaises(ValueError):
            await self.submit(expected=dict(skill=1, level=2, mp=100))
        with self.assertRaises(ValueError):
            await self.submit(request_id='another')
        self.assertEqual(len(self.writes), 1)

    async def test_legacy_receipt_cannot_be_reused_in_new_entrypoint(self):
        self.select(1, 1)
        await self.b.cast_self_evasion(deepcopy(self.obj))
        with self.assertRaises(ValueError):
            await self.submit()
        self.assertEqual(len(self.writes), 1)

    async def test_late_drain_error_cannot_downgrade_confirmed_family(self):
        async def confirm_fail():
            await self.confirm()
            raise OSError('synthetic late drain failure')
        self.drain_hook = confirm_fail
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_old_entry_guard_cannot_write_or_abort_new_context(self):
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


if __name__ == '__main__':
    unittest.main()
