"""Offline production StandaloneBridge area dispatch, real write lock.

No test-only 95 or continuity adapter replaces production routing.
No account, network, API, current configuration or shared cache is accessed.
"""
import _paths
import asyncio
from copy import deepcopy
from dataclasses import replace
import struct
import unittest
from unittest.mock import patch

from area_stun_session import AreaStunSession, PROFILE
from area_skill import area_stun_request
from client import GameClient
import test_fireball_session as fixture


class AreaBridge(fixture.FireballBridge):
    pass  # Use the production learned-skill capability and dispatcher.

class AreaStunSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(fixture, 'FireballBridge', AreaBridge):
            await fixture.FireballSessionTests.asyncSetUp(self)
        rows = b''.join(struct.pack('<BBH4x', *r) for r in
            ((1, 1, 4), (4, 6, 105), (6, 5, 70), (8, 5, 65), (11, 1, 20)))
        await self.receive(b'\x4a\x05' + rows)
        self.b.world['player']['stats'][11] = 200
        self.obj.update(request_id='area', expected=dict(skill=11, level=1, mp=200))
        client = self.b.client
        client.send_area_stun_guarded = lambda *args: GameClient.send_area_stun_guarded(client, *args)
        self.frames.clear()

    asyncTearDown = fixture.FireballSessionTests.asyncTearDown
    entity = fixture.FireballSessionTests.entity
    stop_monster = fixture.FireballSessionTests.stop_monster
    result = fixture.FireballSessionTests.result
    queued = fixture.FireballSessionTests.queued

    async def receive(self, body):
        await self.b.on_packet(body, 2167906507.630166 + self.b.skill_rx_seq)

    async def submit(self, **changes):
        return await self.b.api_post('/api/skill/area-stun', self.obj | changes)

    async def mp(self, value=90):
        await fixture.FireballSessionTests.mp(self, value)

    async def expire(self, timer=None):
        with patch('area_stun_session.REPLY_TIMEOUT', 0):
            await (self.timers.pop() if timer is None else timer)

    def area_packet(self, rows=((4, 27, 1),), source=None, center=27, result=1):
        if source is None:
            source = self.b.world['player']['entity_id']
        return (struct.pack('<BHBHBHBH', 0x95, (3 << 13) | source, 4, center, result, 11, 1, len(rows))
                + b''.join(struct.pack('<BHHB', code, (kind << 13) | entity, 65535, code)
                           for kind, entity, code in rows))

    async def area(self, **kwargs):
        await self.receive(self.area_packet(**kwargs))

    async def alarm(self, result=2, **kwargs):
        await self.receive(fixture.FireballSessionTests.alarm_packet(self, result=result, skill=11, **kwargs))

    async def end(self, skill=11, effect=4, target=27):
        await self.receive(struct.pack('<BBHBBBB', 0x45, 4, target, 1, 1, skill, effect))

    def observation(self, key='4:27'):
        return deepcopy(self.b.world['entities'][key]['area_skill_observations'])

    async def spawn(self, entity=28):
        body = bytearray(self.spawn_packet)
        struct.pack_into('<H', body, 1, (4 << 13) | (entity << 3))
        await self.receive(bytes(body))
        return self.b.world['entities'][f'4:{entity}']

    async def test_other_area_broadcast_neither_finishes_nor_breaks_own_cast(self):
        from test_remote_presence import introduction

        peer = (self.b.world['player']['entity_id'] + 1) % 1024
        await self.receive(introduction(owner=peer))
        await self.submit()
        before = deepcopy(self.result())
        self.b.events.clear()
        packet = self.area_packet(source=peer)
        await self.receive(packet[:9] + b'\x02' + packet[10:])  # unsupported remote level
        await self.receive(packet[:7] + b'\xff\x00' + packet[9:])  # unknown skill
        await self.receive(self.area_packet(source=peer, rows=((4,27,1),(4,27,14))))
        self.assertFalse(self.b.events)
        await self.receive(packet)
        self.assertEqual(self.result(), before)
        self.assertEqual([e['type'] for e in self.b.events], ['skill_area_broadcast'])
        event = self.b.events[-1]
        self.assertEqual((event['source'], event['target'], event['skill']), (f'3:{peer}', '4:27', 11))
        self.assertEqual(event['entry_generation'], self.b.entry_generation)
        self.assertEqual(event['target_entry_generation'], self.entity()['entry_generation'])
        self.assertTrue({'results','value','hp','operation','request_id'}.isdisjoint(event))
        await self.mp()
        self.assertEqual(self.result()['status'], 'pending')
        await self.area()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_untrusted_source_or_malformed_rows_do_not_bypass_owner_guard(self):
        await self.submit()
        peer = (self.b.world['player']['entity_id'] + 1) % 1024
        packet = self.area_packet(source=peer)
        await self.receive(packet[:-1] + b'\x0e')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_moving_wide_secondary_is_receive_only_and_generation_bound(self):
        async def moving(entity):
            await self.receive(struct.pack('<BHHB4BIH5xHHB', 0x6c, (4 << 13) | entity,
                                           (89 << 5) | 5, 0, *self.cell, *self.cell, 100, 5, 100, 100, 0))
            return self.b.world['entities'][f'4:{entity}']
        for entity in (1024, 2048, 8191):
            monster = await moving(entity)
            self.assertNotIn('skill_observations', monster)
        await self.submit()
        await moving(2048)  # ID reused while waiting for the list.
        await moving(2049)  # Not present when the outgoing center was frozen.
        await self.area(rows=((4,1024,1), (4,8191,14), (4,2048,1), (4,2049,14)))
        await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        targets = [row['target'] for row in self.result()['results']]
        self.assertEqual([t and t['key'] for t in targets], ['4:1024','4:8191',None,None])
        self.assertTrue(self.observation('4:1024')['reported_success'])
        for entity in (2048, 2049, 8191):
            self.assertFalse(self.observation(f'4:{entity}')['reported_success'])
        await self.end(target=1024)
        self.assertTrue(self.observation('4:1024')['end_observed'])
        self.assertFalse(self.observation('4:8191')['end_observed'])
        self.assertEqual(len(self.frames), 1)

    async def test_actual_write_lock_wire_mp_then95_and_non_target_assets(self):
        before = deepcopy(self.b.world)
        self.assertEqual(self.b.area_stun_capability_view(), PROFILE)
        self.assertIsNone(AreaStunSession._area_stun_profile(self.b))
        self.assertEqual((await self.submit())['status'], 'pending')
        from protocol import crypt
        frame = self.frames[0]
        self.assertEqual(crypt(frame[3:], frame[2], self.b.client.zone.mix)[4:], area_stun_request(27))
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.world['player'], before['player'])
        await self.mp(); await self.area()
        result = self.result()
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(result['results'], [dict(kind=4, id=27, raw_result=1, target=self.obj['target'])])
        self.assertTrue(self.observation()['reported_success'])
        self.assertEqual(self.entity()['skill_observations']['active_skills'], [])
        self.assertEqual(self.entity()['hp'], 100)
        self.assertNotIn('damage', result); self.assertNotIn('value', result)
        for key in ('inventory', 'equipment', 'pets', 'skills', 'skill_points', 'quests'):
            self.assertEqual(self.b.world.get(key), before.get(key), key)
        expected_player = deepcopy(before['player']); expected_player['stats'][11] = 90
        self.assertEqual(self.b.world['player'], expected_player)
        self.assertEqual(await self.submit(), result)
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.skill_cooldown_until, result['started_ms'] + 6000)
        self.assertFalse(any(e['type'] in ('skill_damage', 'combat') for e in self.b.events))

    async def test95_first_mixed_rows_unknown_entities_and_end_before_mp(self):
        second = await self.spawn()
        await self.submit()
        await self.area(rows=((4,27,1), (4,28,14), (3,8191,1), (4,8000,1)))
        self.assertEqual(self.result()['status'], 'pending')
        self.assertTrue(self.observation()['reported_success'])
        self.assertFalse(self.observation('4:28')['reported_success'])
        targets = [r['target'] for r in self.result()['results']]
        self.assertEqual(targets[1], {k: second[k] for k in ('key','resource','entry_generation')})
        self.assertEqual(targets[2:], [None, None])
        self.assertNotIn('4:8000', self.b.world['entities'])
        await self.end(skill=4)
        self.assertTrue(self.observation()['reported_success'])
        await self.end(effect=99)
        self.assertFalse(self.observation()['reported_success'])
        self.assertTrue(self.observation()['end_observed'])
        await self.area(rows=((4,27,1), (4,28,14), (3,8191,1), (4,8000,1)))
        self.assertFalse(self.observation()['reported_success'])
        await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len(self.timers), 1, 'receipt timeout only, never an effect timer')

    async def test_empty_list_confirms_cast_without_inventing_objects(self):
        await self.submit(); await self.area(rows=()); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['results'], [])
        self.assertFalse(self.observation()['reported_success'])

    async def test_center_not_required_in_result_list(self):
        await self.spawn(); await self.submit(); await self.mp(); await self.area(rows=((4,28,1),))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertTrue(self.observation('4:28')['reported_success'])
        self.assertFalse(self.observation()['reported_success'])

    async def test_secondary_replacement_and_new_arrival_never_inherit(self):
        await self.spawn(); await self.submit()
        await self.spawn(); await self.spawn(29)
        await self.mp(); await self.area(rows=((4,27,1),(4,28,1),(4,29,1)))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual([r['target'] for r in self.result()['results']][1:], [None,None])
        self.assertFalse(self.observation('4:28')['reported_success'])
        self.assertFalse(self.observation('4:29')['reported_success'])

    async def test_freeze_is_inside_write_lock(self):
        lock, task = await self.queued()
        second = await self.spawn()
        lock.release(); await task
        await self.area(rows=((4,28,1),)); await self.mp()
        self.assertEqual(self.result()['results'][0]['target']['entry_generation'], second['entry_generation'])

    async def test_center_replacement_closes_without_projection(self):
        await self.submit(); await self.mp(); await self.receive(self.spawn_packet); await self.area()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.observation()['reported_success'])
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_source_center_and_receive_floor_isolation(self):
        await self.submit()
        source = self.b.world['player']['entity_id']
        await self.area(source=(source+1)%8192); await self.area(center=28)
        self.b.observe_area_stun_result(self.area_packet())
        self.assertFalse(self.result()['area_observed'])
        self.assertFalse(self.observation()['reported_success'])
        await self.mp(); await self.area()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_source_id_13bit_is_not_monster_id_limit(self):
        # Adjust all synthetic self-identity projections consistently.
        self.b.world['player']['entity_id'] = 8191
        self.b._skill_effect_state = replace(self.b._skill_effect_state, entity=8191)
        self.b.world['skill_effects']['entity'] = 8191
        await self.submit(); await self.area(); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_early_rejections_no_effect_no_cooldown(self):
        for code in range(2,9):
            await self.submit(request_id=f'no-{code}'); await self.alarm(code)
            self.assertEqual(self.result()['status'], 'rejected')
            self.assertFalse(self.observation()['reported_success'])
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.skill_cooldown_until, 0)

    async def test_mp_then_rejection_conflicts(self):
        await self.submit(); await self.mp(); await self.alarm(3)
        self.assertEqual(self.result()['status'], 'conflict'); self.assertTrue(self.aborted)

    async def test99_success_never_substitutes95(self):
        await self.submit(); await self.mp(); await self.alarm(1)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.result()['area_observed'])
        self.assertFalse(self.observation()['reported_success']); self.assertTrue(self.aborted)

    async def test_unknown_or_duplicate_rows_never_project(self):
        await self.submit(); await self.mp(); await self.area(rows=((4,27,1),(4,27,1)))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.observation()['reported_success']); self.assertTrue(self.aborted)

    async def test_unknown_row_after_success_row_is_atomic(self):
        await self.spawn(); await self.submit(); await self.area(rows=((4,27,1),(4,28,0)))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.observation()['reported_success'])
        self.assertFalse(self.observation('4:28')['reported_success'])

    async def test_malformed95_closes_without_partial_projection(self):
        await self.submit(); await self.mp(); await self.receive(self.area_packet()[:-1])
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.observation()['reported_success']); self.assertTrue(self.aborted)

    async def test_queued_prewrite_result_not_proof_and_metadata_not_asset(self):
        lock, task = await self.queued()
        await self.area(); await self.end(skill=4)
        floor = self.b.skill_rx_seq
        self.entity()['received_ms'] += .375
        lock.release(); self.assertEqual((await task)['status'], 'pending')
        self.assertEqual(self.b._area_stun_operation['sequence'], floor)
        self.assertFalse(self.observation()['reported_success'])
        await self.mp(); self.assertEqual(self.result()['status'], 'pending')
        await self.area(); self.assertEqual(self.result()['status'], 'confirmed')

    async def test_queued_asset_change_zero_frames(self):
        lock, task = await self.queued()
        self.b.world['player']['gold'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, []); self.assertTrue(self.aborted)

    async def test_queued_profile_change_zero_frames(self):
        lock, task = await self.queued()
        with patch.object(self.b, '_area_stun_profile', return_value=None):
            lock.release(); result = await task
        self.assertEqual(result['status'], 'unconfirmed'); self.assertEqual(self.frames, [])

    async def test_partial_timeout_late_result_and_new_epoch_do_not_ack(self):
        await self.submit(); await self.area(); await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)
        self.b.epoch += 1; self.b.world = deepcopy(self.b.world); self.b.reset_skill_entry()
        await self.mp(); await self.area()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.result()['prior_session'])
        self.assertFalse(self.observation()['reported_success'])
        self.assertEqual(len(self.frames), 1)

    async def test_old_timer_never_aborts_new_entry(self):
        await self.submit(); timer = self.timers.pop()
        self.b.epoch += 1; self.b.world = deepcopy(self.b.world); self.b.reset_skill_entry()
        before = deepcopy(self.b.world), len(self.b.events)
        await self.expire(timer)
        self.assertEqual(before, (self.b.world, len(self.b.events)))
        self.assertFalse(self.aborted)

    async def test_new_character_hides_old_receipt_and_late95(self):
        await self.submit(); self.b.epoch += 1; self.b.world = deepcopy(self.b.world)
        self.b.world['player']['name'] = self.b.client.character['name'] = 'other'
        self.b.reset_skill_entry(); await self.area()
        self.assertIsNone(self.result()); self.assertFalse(self.observation()['reported_success'])
        self.assertFalse(self.aborted)

    async def test_send_timeout_no_retry(self):
        with patch('area_stun_session.SEND_TIMEOUT', 0):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertEqual(self.frames, []); self.assertTrue(self.aborted)
        self.assertEqual((await self.submit())['status'], 'unconfirmed')

    async def test_cancel_locked_send(self):
        lock, task = await self.queued(); task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        lock.release(); self.assertEqual(self.frames, [])
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)

    async def test_confirm_during_drain_late_error_stays_confirmed(self):
        async def confirm():
            await self.mp(); await self.area(); raise OSError('old drain error')
        self.drain_hook = confirm
        self.assertEqual((await self.submit())['status'], 'confirmed'); self.assertFalse(self.aborted)
        self.assertTrue(self.observation()['reported_success'])

    async def test_dedup_schema_and_cross_skill_ids(self):
        self.assertEqual(*(await asyncio.gather(self.submit(), self.submit())))
        with self.assertRaises(ValueError): await self.submit(expected=self.obj['expected'] | {'mp':199})
        for name in ('cast_self_heal','cast_self_evasion','cast_self_effect','cast_pet_heal','cast_fireball','cast_monster_stun'):
            with self.subTest(name=name), self.assertRaises(ValueError): await getattr(self.b,name)(self.obj)
        self.assertEqual(len(self.frames), 1)

    async def test_foreign_history_limit_and_shared_busy(self):
        for name in ('_monster_stun_history', '_fireball_history', '_pet_heal_history', '_evasion_history', 'last_skill_operation'):
            with patch.object(self.b, name, dict(request_id='area')), self.assertRaises(ValueError): await self.submit()
        for name in ('pending','inventory_intent','growth_pending'):
            with patch.object(self.b, name, object()), self.assertRaises(ValueError): await self.submit()
        self.b.skill_requests.update({f'old-{i}': dict(kind='self_heal') for i in range(256)})
        with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames, [])

    async def test_profile_schema_position_guard(self):
        for changes in ({'epoch':True}, {'request_id':'汉'}, {'target':self.obj['target'] | {'key':'4:1024'}},
                        {'expected':self.obj['expected'] | {'level':2}}, {'targets':[]}):
            with self.subTest(changes=changes), self.assertRaises(ValueError): await self.submit(**changes)
        for profile in (None, PROFILE | {'mp_cost':1}):
            with patch.object(self.b, '_area_stun_profile', return_value=profile), self.assertRaises(ValueError): await self.submit()
        for changes in ({'hp':0}, {'status':1}, {'target':[0,0]}):
            with patch.dict(self.entity(), changes), self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames, [])

    async def test_known_same_effect_blocks_unknown_is_not_absent(self):
        observation = self.b._current_monster_observation(self.entity())
        observation.observe_success(6, self.b.skill_rx_seq)
        with self.assertRaises(ValueError): await self.submit()
        observation.invalidate()
        area = self.b._current_area_observation(self.entity())
        area.observe_report(1, self.b.skill_rx_seq)
        with self.assertRaises(ValueError): await self.submit()
        area.invalidate()
        self.assertFalse(self.observation()['complete'])
        self.assertEqual((await self.submit())['status'], 'pending')

    async def test_disconnect_invalidates_and_never_replays(self):
        await self.submit(); await self.area(); self.b.set_phase('reconnecting')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.observation()['reported_success'])
        await self.mp(); await self.area()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertEqual(len(self.frames), 1)

    async def test_new_generation_does_not_abort_new_entry(self):
        await self.submit(); self.b.entry_generation += 1
        self.b.check_area_stun_continuity()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.aborted)

    async def test_owner_revocation_closes_only_owned_zone(self):
        await self.submit(); self.b.owner_pet_context = None
        self.b.check_area_stun_continuity()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)

    async def test_late_drain_error_never_aborts_replacement_context(self):
        async def replace_entry():
            self.b.client.zone = object()
            self.b.world = deepcopy(self.b.world); self.b.epoch += 1
            self.b.reset_skill_entry()
            self.replacement = deepcopy(self.b.world), len(self.b.events)
            raise OSError('old drain failed')
        self.drain_hook = replace_entry
        self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertEqual((self.b.world, len(self.b.events)), self.replacement)
        self.assertFalse(self.aborted); self.assertEqual(len(self.frames), 1)

    async def test_center_removal_closes_but_secondary_removal_does_not(self):
        await self.spawn(); await self.submit()
        await self.receive(struct.pack('<BH', 0x6d, (4 << 13) | (28 << 3)))
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(struct.pack('<BH', 0x6d, (4 << 13) | (27 << 3)))
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)

    async def test_natural_mp_growth_requires_adjacent_cost_and_timeout_single_proof(self):
        await self.submit(); await self.mp(201); await self.mp(90); await self.area()
        self.assertFalse(self.result()['mp_observed'])
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertEqual(len(self.frames), 1)

    async def test_known_cost_after_natural_growth_confirms(self):
        await self.submit(); await self.mp(201); await self.mp(91); await self.area()
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_death_clears_success_reports_without_inventing_damage(self):
        await self.submit(); await self.area()
        await self.receive(struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 1, *self.cell))
        self.assertFalse(self.observation()['reported_success'])
        await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual((self.entity()['hp'], self.entity()['status']), (0,1))

    async def test_unknown_total_and_no_result_never_confirm(self):
        await self.submit(); await self.mp(); await self.area(result=14)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.observation()['reported_success'])

    async def test_changed_second95_cannot_add_success_reports(self):
        await self.spawn(); await self.submit(); await self.area()
        await self.area(rows=((4,27,1),(4,28,1)))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.observation('4:28')['reported_success'])

    async def test_distance_four_and_current_known_skill_only(self):
        far = [self.cell[0]-5, self.cell[1]-5]
        with patch.dict(self.entity(), {'cell':far,'target':far}), self.assertRaises(ValueError):
            await self.submit()
        with patch.dict(self.b.world, {'skills_snapshot_complete':False}), self.assertRaises(ValueError):
            await self.submit()
        edge = [self.cell[0]-4, self.cell[1]-4]
        with patch.dict(self.entity(), {'cell':edge,'target':edge}):
            self.assertEqual((await self.submit())['status'], 'pending')



if __name__ == '__main__':
    unittest.main()
