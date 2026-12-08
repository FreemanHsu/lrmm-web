"""Offline T712 session on production dispatcher and real Connection lock.

Synthetic packets/fake writer only; no identity, config, network or live assets.
The adapter supplies only the not-yet-integrated owner and packet-end hooks.
"""
import _paths
import asyncio
from copy import deepcopy
import itertools
import struct
import unittest
from unittest.mock import patch

import standalone
import test_standalone
import test_pet_summon_session as fixture
import test_self_evasion_session as evasion_fixture
import test_selfheal_session as heal_fixture
import test_self_effect_session as effect_fixture
from test_owner_pet_session import packet, delta
from pet_heal_session import PetHealSession, PROFILE
from self_evasion_session import PROFILE as EVASION_PROFILE
from skill_family_profiles import original_profile

WIRED = issubclass(standalone.StandaloneBridge, PetHealSession)
Base = (standalone.StandaloneBridge if WIRED else
        type('PetHealTestBase', (PetHealSession, standalone.StandaloneBridge), {}))


class PetHealBridge(Base):
    def _pet_heal_profile(self):
        return deepcopy(PROFILE)

    def _evasion_profile(self):
        return deepcopy(EVASION_PROFILE)

    def _self_effect_profile(self, skill, level):
        profile = original_profile(skill, level)
        return None if profile is None else profile.session_parameters()

    def observe_owner_pet(self, body, timestamp):
        before, context = self.owner_pets, self.owner_pet_context
        result = super().observe_owner_pet(body, timestamp)
        after = self.owner_pets
        if (not WIRED and after is not before and context is self.owner_pet_context
                and self._owner_pet_current() and after.snapshot()['last_sequence'] == self.skill_rx_seq):
            self.observe_pet_heal_owner(body, before, after)
        return result

    async def on_packet(self, body, timestamp):
        await super().on_packet(body, timestamp)
        if not WIRED and self.world:
            self.check_pet_heal_continuity()


class PetHealSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', PetHealBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        rows = b''.join(struct.pack('<BBH4x', *row) for row in ((1, 1, 4), (6, 5, 70)))
        await self.receive(b'\x4a\x02' + rows)
        player = self.b.world['player']
        player['stats'][10:14] = [100, 100, 100, 100]
        player.update(hp=100, max_hp=100, status=0)
        for slot in range(3):
            await self.receive(packet(storage=0, slot=slot))
        self.obj = self.intent(2)
        self.frames.clear()
        self.aborted = False
        self.writes = []

        async def send(entity, slot, guard):
            def recorded():
                if not guard():
                    return False
                self.writes.append((entity, slot))
                return True
            await self.b.client.send_guarded(b'\x98\x03\x06' + bytes([slot]) + b'\0\0FAKE!', recorded)
        self.b.client.send_pet_heal_guarded = send

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self, body):
        await self.b.on_packet(body, 200 + self.b.skill_rx_seq)

    def intent(self, slot, request_id='pet-heal'):
        pet = self.b.world['pets'][f'0:{slot}']
        return dict(epoch=self.b.epoch, request_id=request_id,
                    expected=dict(skill=6, level=5, mp=self.b.world['player']['stats'][11],
                                  hp=pet['hp'], max_hp=pet['max_hp']),
                    target=dict(slot=slot, generation=pet['generation'], resource=pet['resource']))

    async def submit(self, **changes):
        return await self.b.cast_pet_heal(self.obj | changes)

    def result(self):
        return deepcopy(self.b.world['skill_operation'])

    async def mp(self, value=30):
        await self.receive(delta(active=3, index=11, value=value))

    async def hp(self, value=None, slot=None):
        slot = self.obj['target']['slot'] if slot is None else slot
        value = self.b.world['pets'][f'0:{slot}']['hp'] if value is None else value
        await self.receive(delta(active=slot, value=value))

    async def alarm(self, result=1, slot=None, entity=None, skill=6, caster=3):
        slot = self.obj['target']['slot'] if slot is None else slot
        entity = self.b.world['player']['entity_id'] if entity is None else entity
        await self.receive(struct.pack('<BHBHH', 0x99, (caster << 13) | (slot << 10) | entity,
                                       result, skill, 0xbeef))

    async def confirm(self):
        await self.hp()
        await self.mp()
        await self.alarm()

    async def expire(self, timer=None):
        with patch('pet_heal_session.REPLY_TIMEOUT', 0):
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

    async def test_three_slots_full_and_injured_hp_authoritative_no_local_debit(self):
        for slot, full in itertools.product(range(3), (False, True)):
            await self.hp(slot=slot, value=112 if full else 110)
            self.b.world['player']['stats'][11] = 100
            self.b.skill_cooldown_until = 0
            self.obj = self.intent(slot, f'slot-{slot}-full-{full}')
            before = deepcopy(self.b.world['pets']), deepcopy(self.b.world['player'])
            result = await self.submit()
            self.assertEqual(result['status'], 'pending')
            self.assertEqual((self.b.world['pets'], self.b.world['player']), before)
            await self.confirm()
            self.assertEqual(self.result()['status'], 'confirmed')
            self.assertEqual(await self.submit(), self.result())
            self.b.check_skill_idle()
        self.assertEqual(len(self.writes), 6)
        self.assertFalse(self.aborted)

    async def test_all_six_evidence_orders(self):
        for order in itertools.permutations(('mp', 'hp', 'alarm')):
            self.b.world['player']['stats'][11] = 100
            self.b.skill_cooldown_until = 0
            self.obj = self.intent(2, '-'.join(order))
            await self.submit()
            for name in order:
                await getattr(self, name)()
            self.assertEqual(self.result()['status'], 'confirmed', order)
        self.assertEqual(len(self.writes), 6)

    async def test_wrong_target_owner_caster_skill_and_own_hp_are_not_pet_evidence(self):
        await self.submit()
        await self.alarm(slot=0)
        await self.alarm(entity=1023)
        await self.alarm(caster=0)
        await self.alarm(skill=1)
        await self.hp(slot=1)
        await self.receive(delta(active=3, value=99))
        await self.receive(delta(active=2, index=11, value=100))
        self.assertFalse(self.result()['hp_observed'])
        self.assertFalse(self.result()['success_observed'])
        self.assertFalse(self.result()['mp_observed'])
        await self.confirm()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_full_bc_proofs_and_hp_change_keep_identity(self):
        await self.submit()
        pet = self.b.world['pets']['0:2']
        values = pet['stats'][:]
        values[10] = 112
        await self.receive(struct.pack('<BB14HB', 0xbc, 2, *values, pet['synergy']))
        player = self.b.world['player']
        values = player['stats'][:]
        values[11] = 30
        await self.receive(struct.pack('<BB14HHB', 0xbc, 3, *values, player['free_points'], player['budget']))
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['pets']['0:2']['generation'], self.obj['target']['generation'])

    async def test_stale_and_duplicate_sequences_cannot_fill_other_channel(self):
        await self.submit()
        await self.mp()
        before = self.result()
        self.b.observe_skill_alarm(struct.pack('<BHBHH', 0x99,
            (3 << 13) | (2 << 10) | self.b.world['player']['entity_id'], 1, 6, 0))
        self.assertEqual(self.result(), before)
        self.b.skill_rx_seq -= 1
        self.b.observe_skill_stats({11: 30})
        self.assertEqual(self.result(), before)
        self.b.skill_rx_seq += 1
        await self.hp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_invalid_mp_above_maximum_conflicts(self):
        await self.submit()
        await self.mp(101)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_natural_mp_interleaving_never_invents_debit(self):
        self.b.world['player']['stats'][11] = 90
        self.obj = self.intent(2)
        await self.submit()
        await self.mp(91)
        await self.mp(21)
        await self.hp()
        await self.alarm()
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['mp_observed'])
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.writes), 1)
        with self.assertRaises(ValueError): self.b.check_skill_idle()

    async def test_safe_rejection_releases_lock_and_keeps_receipt(self):
        for result in (2, 4, 6):
            self.obj = self.intent(2, f'rejected-{result}')
            await self.submit()
            await self.alarm(result)
            self.assertEqual(self.result()['status'], 'rejected')
            self.assertEqual(await self.submit(), self.result())
            self.b.check_skill_idle()
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.writes), 3)

    async def test_unknown_rejection_latches_and_does_not_replay(self):
        await self.submit()
        await self.alarm(8)
        before = self.result()
        self.assertEqual(before['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(await self.submit(), before)
        await self.alarm()
        self.assertEqual(self.result(), before)
        with self.assertRaises(ValueError): await self.submit(request_id='another')
        self.assertEqual(len(self.writes), 1)

    async def test_success_then_rejection_is_conflict(self):
        await self.submit()
        await self.alarm()
        await self.alarm(4)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_full_request_deduplication_and_cross_kind(self):
        results = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(*results)
        for target in (self.obj['target'] | {'slot': 1}, self.obj['target'] | {'generation': 999},
                       self.obj['target'] | {'resource': 999}):
            with self.assertRaises(ValueError): await self.submit(target=target)
        for key, value in (('mp', 99), ('hp', 109), ('max_hp', 113)):
            with self.assertRaises(ValueError): await self.submit(expected=self.obj['expected'] | {key: value})
        with self.assertRaises(ValueError):
            await self.b.cast_self_heal(dict(epoch=self.b.epoch, request_id='pet-heal', expected=dict(skill=6, level=5)))
        with self.assertRaises(ValueError):
            await self.b.cast_self_evasion(dict(epoch=self.b.epoch, request_id='pet-heal', expected=dict(skill=1, level=1, mp=100)))
        with self.assertRaises(ValueError):
            await self.b.cast_self_effect(dict(epoch=self.b.epoch, request_id='pet-heal', expected=dict(skill=1, level=1, mp=100)))
        self.assertEqual(len(self.writes), 1)

    async def test_foreign_skill_id_and_256_shared_limit(self):
        self.b.skill_requests['foreign'] = dict(kind='self_heal')
        with self.assertRaises(ValueError): await self.submit(request_id='foreign')
        await self.submit()
        self.b.skill_requests.update({f'old-{i}': dict(kind='self_heal') for i in range(254)})
        self.assertEqual((await self.submit())['status'], 'pending')
        with self.assertRaisesRegex(ValueError, '上限'): await self.submit(request_id='overflow')
        self.assertEqual(len(self.b.skill_requests), 256)
        self.assertEqual(len(self.writes), 1)

    async def test_strict_schema_and_profile_capability_fail_closed(self):
        changes = ({'epoch': True}, {'epoch': 2**53}, {'owner': 1}, {'identity': 'private'},
                   {'request_id': '中文'}, {'target': self.obj['target'] | {'slot': True}},
                   {'target': self.obj['target'] | {'generation': 0}},
                   {'target': self.obj['target'] | {'resource': 0}},
                   {'expected': self.obj['expected'] | {'cost': 70}},
                   {'expected': self.obj['expected'] | {'mp': True}},
                   {'expected': self.obj['expected'] | {'skill': 1}},
                   {'expected': self.obj['expected'] | {'hp': 0}})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError): await self.submit(**change)
        for profile in (None, PROFILE | {'skill': True}, PROFILE | {'max_distance': 9}, PROFILE | {'extra': 1}):
            with patch.object(self.b, '_pet_heal_profile', return_value=profile):
                self.assertIsNone(self.b.pet_heal_capability_view())
                with self.assertRaises(ValueError): await self.submit()
        view = self.b.pet_heal_capability_view()
        view['mp_cost'] = 1
        self.assertEqual(self.b.pet_heal_capability_view(), PROFILE)
        self.assertEqual(self.writes, [])

    async def test_positions_generation_pollution_and_distance_gate(self):
        actor = self.b.latest[3]
        owner = self.b.latest[0]
        for change in ({'generation': actor['generation'] + 1}, {'position_valid': False},
                       {'target': [0, 0]}, {'cell': [True, 0]}):
            with patch.dict(actor, change), self.assertRaises(ValueError): await self.submit()
        with patch.object(self.b, 'motion_attack_tainted', True), self.assertRaises(ValueError): await self.submit()
        with patch.object(self.b, 'motion_proof', False), self.assertRaises(ValueError): await self.submit()
        with patch.dict(owner, {'position_valid': False}), self.assertRaises(ValueError): await self.submit()
        cell = [owner['cell'][0] + 9, owner['cell'][1]]
        with patch.dict(actor, {'cell': cell, 'target': cell}), self.assertRaises(ValueError): await self.submit()
        cell = [owner['cell'][0] + 8, owner['cell'][1] + 8]
        with patch.dict(actor, {'cell': cell, 'target': cell}):
            self.assertEqual((await self.submit())['status'], 'pending')
        self.assertEqual(len(self.writes), 1)

    async def test_complete_barriers_and_business_gates(self):
        for owner, key in ((self.b, 'growth_pending'), (self.b, 'equipment_pending'),
                           (self.b, 'skill_learning_pending'), (self.b, 'skill_allocation_pending'),
                           (self.b, 'shop_sale_pending'), (self.b, 'shop_purchase_intent'),
                           (self.b, 'pending'), (self.b, 'inventory_intent'),
                           (self.b, 'pet_revive_scroll_pending'),
                           (self.b.dialog_session, 'pending'), (self.b.shop_session, 'pending')):
            with self.subTest(key=key), patch.object(owner, key, object()), self.assertRaises(ValueError):
                await self.submit()
        with patch.object(self.b, 'pet_summon_pending', {'receipt': {'result': {'kind': 'pet_summon'}}}), self.assertRaises(ValueError):
            await self.submit()
        for key in ('skills_snapshot_complete', 'pets_snapshot_complete'):
            with patch.dict(self.b.world, {key: False}), self.assertRaises(ValueError): await self.submit()
        with patch.object(self.b, 'owner_pet_context', None), self.assertRaises(ValueError): await self.submit()
        with patch.dict(self.b.world, {'skills': []}), self.assertRaises(ValueError): await self.submit()
        with patch.dict(self.b.client.character, {'name': 'different'}), self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames, [])

    async def test_actual_write_rechecks_mp_zero_bytes(self):
        lock, task = await self.queued()
        self.b.world['player']['stats'][11] = 99
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_actual_write_rechecks_replaced_pet_zero_bytes(self):
        lock, task = await self.queued()
        await self.receive(packet(storage=0, slot=2))
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_write_floor_excludes_queued_alarm(self):
        with patch('bridge.now', return_value=100) as clock:
            lock, task = await self.queued()
            await self.alarm()
            floor = self.b.skill_rx_seq
            clock.return_value = 200
            lock.release()
            self.assertEqual((await task)['started_ms'], 200)
        self.assertEqual(self.b._pet_heal_operation['sequence'], floor)
        self.assertFalse(self.result()['success_observed'])
        await self.confirm()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.skill_cooldown_until, 4200)

    async def test_target_removed_latches_before_old_hp_or_alarm(self):
        await self.submit()
        await self.receive(b'\x53\x02')
        before = self.result()
        self.assertEqual(before['status'], 'conflict')
        self.assertTrue(self.aborted)
        await self.alarm()
        self.assertEqual(self.result(), before)
        self.assertFalse(before['hp_observed'])

    async def test_target_death_cannot_be_hp_evidence(self):
        await self.submit()
        await self.hp(0)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['hp_observed'])
        self.assertTrue(self.aborted)

    async def test_target_state_death_precedes_alarm(self):
        await self.submit()
        entity = (2 << 13) | self.b.world['player']['entity_id']
        await self.receive(struct.pack('<BHBB6x', 0x6e, entity, 1, 0))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['hp_observed'])
        self.assertTrue(self.aborted)

    async def test_target_maxhp_change_recovers_and_does_not_supply_hp_proof(self):
        await self.submit()
        await self.receive(delta(active=2, index=12, value=113))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['hp_observed'])
        self.assertTrue(self.aborted)

    async def test_unobserved_inventory_change_cannot_hide_behind_alarm(self):
        await self.submit()
        await self.hp()
        await self.mp()
        self.b.world['player']['gold'] += 1
        await self.alarm()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['success_observed'])
        self.assertTrue(self.aborted)

    async def test_context_revocation_recovers_only_bound_zone(self):
        await self.submit()
        self.b.owner_pet_context = None
        self.b.check_pet_heal_continuity()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_partial_reply_then_new_epoch_and_old_timer_zero_replay(self):
        await self.submit()
        await self.hp()
        timer = self.timers.pop()
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.reset_skill_entry()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.result()['prior_session'])
        before = deepcopy(self.b.world), len(self.b.events)
        await self.expire(timer)
        self.assertEqual((self.b.world, len(self.b.events)), before)
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.writes), 1)
        with self.assertRaises(ValueError): await self.submit(epoch=self.b.epoch)

    async def test_late_http_error_cannot_touch_new_client_world(self):
        async def replace():
            self.b.client.zone = object()
            self.b.world = deepcopy(self.b.world)
            self.b.epoch += 1
            self.b.reset_skill_entry()
            self.replacement = deepcopy(self.b.world), len(self.b.events)
            raise OSError('synthetic old drain failure')
        self.drain_hook = replace
        self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertEqual((self.b.world, len(self.b.events)), self.replacement)
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.writes), 1)

    async def test_changed_character_hides_history(self):
        await self.submit()
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.world['player']['name'] = 'other'
        self.b.client.character['name'] = 'other'
        self.b.reset_skill_entry()
        self.assertIsNone(self.result())
        self.assertFalse(self.aborted)

    async def test_confirm_before_late_drain_error_is_not_downgraded(self):
        async def confirm_fail():
            await self.confirm()
            raise OSError('synthetic late drain failure')
        self.drain_hook = confirm_fail
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.writes), 1)

    async def test_send_timeout_and_no_replay(self):
        async def block(): await asyncio.Event().wait()
        self.drain_hook = block
        with patch('pet_heal_session.SEND_TIMEOUT', .01):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.writes), 1)
        self.assertEqual((await self.submit())['status'], 'unconfirmed')

    async def test_reply_timeout_partial_proof_and_uncertainty_latch(self):
        await self.submit()
        await self.alarm()
        await self.mp()
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        with self.assertRaises(ValueError): self.b.check_skill_idle()
        self.assertEqual(len(self.writes), 1)

    async def test_shared_cooldown_blocks_pet_and_original_skill_paths(self):
        with patch('bridge.now', return_value=10000):
            await self.submit()
            await self.confirm()
        self.assertEqual(self.b.skill_cooldown_until, 14000)
        self.b.world['player']['stats'][11] = 100
        with patch('bridge.now', return_value=13999):
            with self.assertRaisesRegex(ValueError, '共享冷却'): await self.submit(request_id='next')
            with self.assertRaisesRegex(ValueError, '共享冷却'):
                await self.b.cast_self_heal(dict(epoch=self.b.epoch, request_id='heal', expected=dict(skill=6, level=5)))
            with self.assertRaisesRegex(ValueError, '共享冷却'):
                await self.b.cast_self_evasion(dict(epoch=self.b.epoch, request_id='effect', expected=dict(skill=1, level=1, mp=100)))
        self.assertEqual(len(self.writes), 1)

    async def test_queued_self_heal_cannot_return_pet_receipt(self):
        lock, task = await self.queued()
        heal = asyncio.create_task(self.b.cast_self_heal(dict(epoch=self.b.epoch,
            request_id='pet-heal', expected=dict(skill=6, level=5))))
        lock.release()
        self.assertEqual((await task)['status'], 'pending')
        with self.assertRaises(ValueError): await heal
        self.assertEqual(len(self.writes), 1)


    async def test_pending_pet_blocks_all_skill_paths(self):
        await self.submit()
        with self.assertRaises(ValueError): await self.submit(request_id='other')
        with self.assertRaises(ValueError):
            await self.b.cast_self_heal(dict(epoch=self.b.epoch, request_id='heal', expected=dict(skill=6, level=5)))
        with self.assertRaises(ValueError):
            await self.b.cast_self_effect(dict(epoch=self.b.epoch, request_id='effect', expected=dict(skill=1, level=1, mp=100)))
        self.assertEqual(len(self.writes), 1)

    async def test_existing_skill_reservation_blocks_pet(self):
        with patch.object(self.b, 'skill_intent', object()), self.assertRaises(ValueError):
            await self.submit()
        with patch.object(self.b, '_evasion_uncertain', True), self.assertRaises(ValueError):
            await self.submit()
        self.assertEqual(self.frames, [])

    async def test_pet_replacement_after_write_invalidates_even_same_resource(self):
        await self.submit()
        await self.receive(packet(storage=0, slot=2))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['hp_observed'])
        self.assertTrue(self.aborted)

    async def test_full_hp_same_entry67_is_never_an_ack(self):
        await self.submit()
        await self.mp()
        await self.alarm()
        await self.receive(packet(storage=0, slot=2))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['hp_observed'])

    async def test_actual_write_profile_revoked_zero_frames(self):
        lock, task = await self.queued()
        with patch.object(self.b, '_pet_heal_profile', return_value=None):
            lock.release()
            self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_queued_old_entry_zero_write_and_no_new_abort(self):
        lock, task = await self.queued()
        self.b.entry_generation += 1
        self.b.reset_skill_entry()
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        before = deepcopy(self.b.world), len(self.b.events)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual((self.b.world, len(self.b.events)), before)
        self.assertEqual(self.frames, [])
        self.assertFalse(self.aborted)

    async def test_send_cancellation_recovers_without_replay(self):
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

    async def test_old_timer_cannot_touch_later_same_entry_operation(self):
        await self.submit()
        timer = self.timers.pop()
        await self.confirm()
        self.b.skill_cooldown_until = 0
        self.b.world['player']['stats'][11] = 100
        self.obj = self.intent(1, 'next')
        await self.submit()
        before = self.result(), len(self.b.events)
        await self.expire(timer)
        self.assertEqual((self.result(), len(self.b.events)), before)
        self.assertFalse(self.aborted)

    async def test_owner_maxmp_drift_and_debit_cannot_confirm(self):
        await self.submit()
        player = self.b.world['player']
        values = player['stats'][:]
        values[11], values[13] = 30, 101
        await self.receive(struct.pack('<BB14HHB', 0xbc, 3, *values, player['free_points'], player['budget']))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['mp_observed'])
        self.assertTrue(self.aborted)

    async def test_target_movement_taint_after_write_is_continuity_conflict(self):
        await self.submit()
        self.b.latest[3]['position_valid'] = False
        self.b.check_pet_heal_continuity()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_capability_default_disabled(self):
        self.assertIsNone(PetHealSession._pet_heal_profile(self.b))



class OriginalHealRegression(heal_fixture.SelfHealSessionTests):
    async def asyncSetUp(self):
        patched = patch.object(standalone, 'StandaloneBridge', PetHealBridge)
        patched.start()
        self.addCleanup(patched.stop)
        await super().asyncSetUp()


class OriginalEvasionRegression(evasion_fixture.SelfEvasionSessionTests):
    async def asyncSetUp(self):
        patched = patch.object(evasion_fixture, 'EvasionBridge', PetHealBridge)
        patched.start()
        self.addCleanup(patched.stop)
        await super().asyncSetUp()


class OriginalSelfEffectRegression(effect_fixture.SelfEffectSessionTests):
    async def asyncSetUp(self):
        patched = patch.object(evasion_fixture, 'EvasionBridge', PetHealBridge)
        patched.start()
        self.addCleanup(patched.stop)
        await super().asyncSetUp()


if __name__ == '__main__':
    unittest.main()
