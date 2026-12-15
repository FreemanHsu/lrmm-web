"""Offline production routing and real Connection write-lock integration.

Synthetic non-auth packets only; no service, credentials, SQL or shared cache.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

from area_damage_session import AreaDamageSession
from area_damage_profiles import profile
from area_damage_codec import area_damage_request
from client import GameClient
import test_fireball_session as fixture


class AreaDamageSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.FireballSessionTests.asyncSetUp(self)
        self.assertIsInstance(self.b, AreaDamageSession)
        await self.learn(1)
        self.b.world['player']['stats'][11] = 200
        self.obj.update(request_id='area-damage', expected=dict(skill=13, level=1, mp=200))
        client = self.b.client
        client.send_area_damage_guarded = lambda *args: GameClient.send_area_damage_guarded(client, *args)
        self.frames.clear()

    asyncTearDown = fixture.FireballSessionTests.asyncTearDown
    entity = fixture.FireballSessionTests.entity
    stop_monster = fixture.FireballSessionTests.stop_monster
    result = fixture.FireballSessionTests.result
    queued = fixture.FireballSessionTests.queued

    async def learn(self, level):
        rows = ((1,1,4),(4,6,105),(6,5,70),(8,5,65),(11,1,20),(12,2,45),(13,level,45))
        await self.receive(b'\x4a' + bytes([len(rows)]) + b''.join(struct.pack('<BBH4x', *r) for r in rows))

    async def receive(self, body):
        await self.b.on_packet(body, 2167906507.630166 + self.b.skill_rx_seq)

    async def submit(self, **changes):
        return await self.b.api_post('/api/skill/area-damage', self.obj | changes)

    async def mp(self, value=130):
        await fixture.FireballSessionTests.mp(self, value)

    async def expire(self, timer=None):
        with patch('area_damage_session.REPLY_TIMEOUT', 0):
            await (self.timers.pop() if timer is None else timer)

    def area_packet(self, rows=((4,27,1,23),), source=None, center=27, result=1, level=1):
        if source is None:
            source = self.b.world['player']['entity_id']
        return (struct.pack('<BHBHBHBH', 0x95, (3 << 13) | source, 4, center, result, 13, level, len(rows))
                + b''.join(struct.pack('<BHHB', code, (kind << 13) | entity, value, code)
                           for kind, entity, code, value in rows))

    async def area(self, **kwargs):
        await self.receive(self.area_packet(**kwargs))

    async def alarm(self, code=0, **kwargs):
        await self.receive(fixture.FireballSessionTests.alarm_packet(self, result=code, skill=13, **kwargs))

    async def spawn(self, entity=28):
        body = bytearray(self.spawn_packet)
        struct.pack_into('<H', body, 1, (4 << 13) | (entity << 3))
        await self.receive(bytes(body))
        return self.b.world['entities'][f'4:{entity}']

    async def remove(self, entity=28):
        await self.receive(struct.pack('<BH', 0x6d, (4 << 13) | (entity << 3)))

    async def death(self, entity=27):
        await self.receive(struct.pack('<BHB2B5x', 0x6e, (4 << 13) | entity, 1, *self.cell))

    async def test_remote_area_cast_after_mp_cannot_change_hp_or_own_receipt(self):
        from test_remote_presence import introduction

        peer = (self.b.world['player']['entity_id'] + 1) % 1024
        await self.receive(introduction(owner=peer))
        await self.submit()
        await self.mp()
        hp = self.entity()['hp']
        self.b.events.clear()
        await self.area(source=peer, level=3)
        await self.area(source=peer, level=2, rows=((4,27,14,5),))
        await self.area(source=peer, level=2, rows=((4,27,14,0),(4,28,1,12)))
        self.assertEqual([e['type'] for e in self.b.events], ['skill_area_broadcast'])
        self.assertEqual(self.entity()['hp'], hp)
        self.assertEqual(self.result()['status'], 'pending')
        await self.area()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)
        await self.receive(struct.pack('<BH', 0x6d, (3<<13)|peer))
        await self.receive(introduction(owner=peer))
        self.b.events.clear()
        await self.area(source=peer)
        self.assertFalse(self.b.events)
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_wire_real_lock_mp_then95_non_target_assets(self):
        before = deepcopy(self.b.world)
        self.assertEqual(self.b.area_damage_capability_view(), profile(1))
        self.assertIsNone(AreaDamageSession._area_damage_profile(self.b))
        self.assertEqual((await self.submit())['status'], 'pending')
        from protocol import crypt
        frame = self.frames[0]
        self.assertEqual(crypt(frame[3:], frame[2], self.b.client.zone.mix)[4:], area_damage_request(27))
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.world['player'], before['player'])
        await self.mp(); await self.area()
        result = self.result()
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(result['results'], [dict(kind=4, id=27, raw_result=1, value=23,
            target=self.obj['target'], death_observed=False, damage_applied=True)])
        self.assertEqual(self.entity()['hp'], 77)
        for key in ('inventory','equipment','pets','skills','skill_points','quests'):
            self.assertEqual(self.b.world.get(key), before.get(key), key)
        expected = deepcopy(before['player']); expected['stats'][11] = 130
        self.assertEqual(self.b.world['player'], expected)
        self.assertEqual(await self.submit(), result)
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.skill_cooldown_until, result['started_ms'] + 6000)
        self.assertFalse(any(e['type'] in ('skill_damage','combat') for e in self.b.events))

    async def test_first95_projects_each_actual_value_once_before_mp(self):
        second = await self.spawn()
        third = await self.spawn(29)
        await self.submit()
        rows = ((4,27,1,23),(4,28,1,500),(4,29,14,0),(3,8191,1,300),(0,8191,14,0),(4,8000,1,42))
        before = len([e for e in self.b.events if e['type'] == 'entity'])
        await self.area(rows=rows)
        self.assertEqual(self.result()['status'], 'pending')
        self.assertEqual([self.entity()['hp'],second['hp'],third['hp']], [77,0,100])
        self.assertEqual(second['status'], 0, 'damage never invents death status')
        receipt = self.result()['results']
        self.assertEqual([r['value'] for r in receipt], [23,500,0,None,None,42])
        self.assertEqual([r['damage_applied'] for r in receipt], [True,True,False,False,False,False])
        self.assertEqual([r['target'] for r in receipt][3:], [None,None,None])
        self.assertEqual(len([e for e in self.b.events if e['type'] == 'entity']), before + 2)
        await self.area(rows=rows); await self.mp(); await self.area(rows=rows)
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual([self.entity()['hp'],second['hp'],third['hp']], [77,0,100])
        self.assertEqual(len([e for e in self.b.events if e['type'] == 'entity']), before + 2)

    async def test_empty_list_and_center_absent_are_valid(self):
        await self.submit(); await self.area(rows=()); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['results'], [])
        self.assertEqual(self.entity()['hp'], 100)

    async def test_center_not_required_in_list(self):
        second = await self.spawn(); await self.submit(); await self.area(rows=((4,28,1,41),)); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual((self.entity()['hp'], second['hp']), (100,59))

    async def test_death_before95_center_and_secondary_still_bind_zero(self):
        second = await self.spawn(); await self.submit(); await self.death(); await self.death(28)
        self.assertEqual(self.result()['status'], 'pending')
        await self.area(rows=((4,27,1,500),(4,28,1,600))); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual((self.entity()['hp'], second['hp']), (0,0))
        self.assertEqual([r['death_observed'] for r in self.result()['results']], [True,True])
        self.assertTrue(all(r['target'] and r['damage_applied'] for r in self.result()['results']))

    async def test_secondary_removal_replacement_and_arrival_do_not_inherit(self):
        await self.spawn(); await self.spawn(29); await self.submit()
        await self.remove(28); replacement = await self.spawn(29); new = await self.spawn(30)
        await self.area(rows=((4,27,1,23),(4,28,1,24),(4,29,1,25),(4,30,1,26))); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual([r['target'] for r in self.result()['results']][1:], [None,None,None])
        self.assertEqual((replacement['hp'], new['hp']), (100,100))

    async def test_secondary_resource_changed_does_not_inherit(self):
        second = await self.spawn(); await self.submit(); second['resource'] += 1
        await self.area(rows=((4,28,1,40),)); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertIsNone(self.result()['results'][0]['target'])
        self.assertEqual(second['hp'], 100)

    async def test_rows_remain_frozen_after_later_secondary_departure_or_death(self):
        await self.spawn(); await self.submit(); await self.area(rows=((4,27,1,23),(4,28,1,25)))
        original = self.result()['results']
        await self.remove(28); await self.death(); await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['results'], original)
        await self.spawn(); await self.area()
        self.assertEqual(self.result()['results'], original)

    async def test_center_replacement_closes_without_damaging_new_object(self):
        await self.submit(); await self.receive(self.spawn_packet); await self.area(); await self.mp()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.entity()['hp'], 100); self.assertTrue(self.aborted)

    async def test_center_removal_closes_but_preserves_first_projection(self):
        await self.submit(); await self.area(); original = self.result()['results']
        await self.remove(27)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.result()['results'], original); self.assertTrue(self.aborted)

    async def test_changed_second95_conflicts_preserving_first_value_and_flags(self):
        second = await self.spawn(); await self.submit(); await self.area(); original = self.result()['results']
        await self.area(rows=((4,27,1,24),(4,28,1,99)))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.result()['results'], original)
        self.assertEqual((self.entity()['hp'],second['hp']), (77,100)); self.assertTrue(self.aborted)

    async def test_failed_releases_reservation_without_recovery_but_keeps_cooldown(self):
        await self.submit(); await self.alarm(damage=65535)
        result = self.result()
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(result['failure_reason'], 'random_failure')
        self.assertEqual(result['results'], [])
        self.assertFalse(result['mp_observed']); self.assertFalse(result['area_observed'])
        self.assertNotIn('damage', result); self.assertEqual(self.entity()['hp'], 100)
        self.assertEqual(self.b.world['player']['stats'][11], 200)
        self.assertIsNone(self.b.skill_intent); self.b.check_skill_idle()
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.skill_cooldown_until, result['started_ms'] + 6000)
        self.assertEqual(await self.submit(), result)
        with self.assertRaises(ValueError): await self.submit(request_id='second')
        await self.area(); await self.mp(); await self.expire()
        self.assertEqual(self.result(), result); self.assertEqual(len(self.frames), 1)
        cooldown = self.b.skill_cooldown_until
        self.b.epoch += 1; self.b.world = deepcopy(self.b.world); self.b.reset_skill_entry()
        self.assertEqual(self.result()['status'], 'failed'); self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.b.skill_cooldown_until, cooldown)

    async def test95_then_failed_conflict_preserves_damage_evidence(self):
        await self.submit(); await self.area(); rows = self.result()['results']; await self.alarm()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.result()['area_observed']); self.assertEqual(self.result()['results'], rows)
        self.assertEqual(self.entity()['hp'], 77); self.assertTrue(self.aborted)

    async def test_mp_then_failed_is_conflict(self):
        await self.submit(); await self.mp(); await self.alarm()
        self.assertEqual(self.result()['status'], 'conflict'); self.assertTrue(self.aborted)
        self.assertEqual(self.entity()['hp'], 100)

    async def test_early_rejections_do_not_consume_cooldown(self):
        for code in range(2,9):
            await self.submit(request_id=f'no-{code}'); await self.alarm(code)
            self.assertEqual(self.result()['status'], 'rejected')
        self.assertFalse(self.aborted); self.assertEqual(self.b.skill_cooldown_until, 0)

    async def test_unknown_rows_and_nonzero_block_atomic_no_damage(self):
        await self.spawn(); await self.submit(); await self.area(rows=((4,27,1,23),(4,28,14,1)))
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.entity()['hp'], 100)
        self.assertEqual(self.b.world['entities']['4:28']['hp'], 100)
        self.assertFalse(any(r['damage_applied'] for r in self.result()['results']))

    async def test_duplicate_target_rows_atomic_no_damage(self):
        await self.submit(); await self.area(rows=((4,27,1,23),(4,27,1,23)))
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertEqual(self.entity()['hp'], 100)

    async def test_malformed95_closes_without_damage(self):
        await self.submit(); await self.receive(self.area_packet()[:-1])
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertEqual(self.entity()['hp'], 100)

    async def test_invalid_bound_hp_never_partially_projects(self):
        second = await self.spawn(); await self.submit(); await self.mp(); second['hp'] = True
        await self.area(rows=((4,27,1,23),(4,28,1,25)))
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertEqual(self.entity()['hp'], 100)
        self.assertFalse(any(r['damage_applied'] for r in self.result()['results']))

    async def test_source_center_level_and_rx_floor_isolation(self):
        await self.submit(); source = self.b.world['player']['entity_id']
        await self.area(source=(source+1)%8192); await self.area(center=28); await self.area(level=2)
        self.b.observe_area_damage_result(self.area_packet())
        self.assertFalse(self.result()['area_observed']); self.assertEqual(self.entity()['hp'], 100)
        await self.mp(); await self.area(); self.assertEqual(self.result()['status'], 'confirmed')

    async def test_write_lock_freezes_late_visible_target_and_prewrite95_not_proof(self):
        lock, task = await self.queued(); second = await self.spawn(); await self.area()
        floor = self.b.skill_rx_seq; self.entity()['received_ms'] += .375
        lock.release(); self.assertEqual((await task)['status'], 'pending')
        self.assertEqual(self.b._area_damage_operation['sequence'], floor)
        self.assertEqual(self.entity()['hp'], 100)
        await self.area(rows=((4,28,1,40),)); await self.mp()
        self.assertEqual(second['hp'], 60)
        self.assertEqual(self.result()['results'][0]['target']['entry_generation'], second['entry_generation'])

    async def test_queued_asset_change_prevents_write(self):
        lock, task = await self.queued(); self.b.world['player']['gold'] += 1
        lock.release(); self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, []); self.assertTrue(self.aborted)

    async def test_queued_profile_change_prevents_write(self):
        lock, task = await self.queued()
        with patch.object(self.b, '_area_damage_profile', return_value=None):
            lock.release(); result = await task
        self.assertEqual(result['status'], 'unconfirmed'); self.assertEqual(self.frames, [])

    async def test_partial_timeout_recovery_keeps_damage_and_never_replays(self):
        await self.submit(); await self.area(); original = self.result()['results']; await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)
        self.assertEqual(self.entity()['hp'], 77)
        self.b.epoch += 1; self.b.world = deepcopy(self.b.world); self.b.reset_skill_entry()
        await self.mp(); await self.area()
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.result()['results'], original); self.assertEqual(self.entity()['hp'], 77)
        self.assertEqual(len(self.frames), 1)

    async def test_old_timer_never_aborts_new_context(self):
        await self.submit(); timer = self.timers.pop()
        self.b.epoch += 1; self.b.world = deepcopy(self.b.world); self.b.reset_skill_entry()
        before = deepcopy(self.b.world), len(self.b.events)
        await self.expire(timer)
        self.assertEqual(before, (self.b.world,len(self.b.events))); self.assertFalse(self.aborted)

    async def test_new_character_hides_old_receipt(self):
        await self.submit(); self.b.epoch += 1; self.b.world = deepcopy(self.b.world)
        self.b.world['player']['name'] = self.b.client.character['name'] = 'other'
        self.b.reset_skill_entry(); await self.area()
        self.assertIsNone(self.result()); self.assertEqual(self.entity()['hp'],100)

    async def test_send_timeout_and_retry_do_not_send(self):
        with patch('area_damage_session.SEND_TIMEOUT',0):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertEqual(self.frames, []); self.assertTrue(self.aborted)
        self.assertEqual((await self.submit())['status'], 'unconfirmed')

    async def test_cancel_locked_send(self):
        lock, task = await self.queued(); task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        lock.release(); self.assertEqual(self.frames, [])
        self.assertEqual(self.result()['status'], 'unconfirmed'); self.assertTrue(self.aborted)

    async def test_confirmed_during_drain_late_error_cannot_undo(self):
        async def confirm():
            await self.mp(); await self.area(); raise OSError('old drain error')
        self.drain_hook = confirm
        self.assertEqual((await self.submit())['status'],'confirmed'); self.assertFalse(self.aborted)
        self.assertEqual(self.entity()['hp'],77)

    async def test_late_drain_error_cannot_abort_replacement(self):
        async def replace_entry():
            self.b.client.zone = object(); self.b.world = deepcopy(self.b.world); self.b.epoch += 1
            self.b.reset_skill_entry(); self.replacement = deepcopy(self.b.world),len(self.b.events)
            raise OSError('old drain error')
        self.drain_hook = replace_entry
        self.assertEqual((await self.submit())['status'],'unconfirmed')
        self.assertEqual((self.b.world,len(self.b.events)),self.replacement)
        self.assertFalse(self.aborted)

    async def test_shared_request_ids_old_families_cache_and_history(self):
        self.assertEqual(*(await asyncio.gather(self.submit(),self.submit())))
        with self.assertRaises(ValueError): await self.submit(expected=self.obj['expected'] | {'mp':199})
        names = ('cast_self_heal','cast_self_evasion','cast_self_effect','cast_pet_heal',
                 'cast_fireball','cast_monster_stun','cast_area_stun','cast_area_heal')
        for name in names:
            with self.subTest(name=name),self.assertRaises(ValueError): await getattr(self.b,name)(self.obj)
        await self.alarm()
        self.b.skill_requests.clear()
        for name in names:
            with self.subTest(history=name),self.assertRaises(ValueError): await getattr(self.b,name)(self.obj)
        self.assertEqual(len(self.frames),1)

    async def test_old_family_history_cache_and_shared_busy_block13(self):
        for name in ('_area_heal_history','_area_stun_history','_monster_stun_history','_fireball_history',
                     '_pet_heal_history','_evasion_history','last_skill_operation'):
            with patch.object(self.b,name,dict(request_id='area-damage')),self.assertRaises(ValueError):
                await self.submit()
        for kind in ('self_heal','self_evasion','self_effect','pet_heal','fireball','monster_stun','area_stun','area_heal'):
            with patch.dict(self.b.skill_requests,{'area-damage':dict(kind=kind)}),self.assertRaises(ValueError):
                await self.submit()
        for name in ('pending','inventory_intent','growth_pending'):
            with patch.object(self.b,name,object()),self.assertRaises(ValueError): await self.submit()
        self.b.skill_requests.update({f'old-{i}':dict(kind='self_heal') for i in range(256)})
        with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.frames,[])

    async def test_level2_exact_current_profile_and_cooldown(self):
        await self.learn(2)
        self.assertEqual(self.b.area_damage_capability_view(),profile(2))
        with self.assertRaises(ValueError): await self.submit()
        self.obj['expected']['level'] = 2
        await self.submit(); await self.mp(100); await self.area(level=2)
        self.assertEqual(self.result()['status'],'confirmed')
        self.assertEqual(self.b.skill_cooldown_until,self.result()['started_ms']+4500)

    async def test_complete_unique_skill_schema_and_position_gates(self):
        for changes in ({'epoch':True},{'request_id':'汉'},{'target':self.obj['target'] | {'key':'4:1024'}},
                        {'expected':self.obj['expected'] | {'level':0}},{'targets':[]}):
            with self.subTest(changes=changes),self.assertRaises(ValueError): await self.submit(**changes)
        for candidate in (None,profile(1) | {'mp_cost':1}):
            with patch.object(self.b,'_area_damage_profile',return_value=candidate),self.assertRaises(ValueError):
                await self.submit()
        for changes in ({'hp':0},{'status':1},{'target':[0,0]}):
            with patch.dict(self.entity(),changes),self.assertRaises(ValueError): await self.submit()
        for changes in ({'skills_snapshot_complete':False},
                        {'skills':self.b.world['skills'] + [dict(skill=13,level=1)]}):
            with patch.dict(self.b.world,changes),self.assertRaises(ValueError): await self.submit()
        far = [self.cell[0]-9,self.cell[1]-9]
        with patch.dict(self.entity(),{'cell':far,'target':far}),self.assertRaises(ValueError): await self.submit()
        edge = [self.cell[0]-8,self.cell[1]-8]
        with patch.dict(self.entity(),{'cell':edge,'target':edge}):
            self.assertEqual((await self.submit())['status'],'pending')

    async def test_old_stun_indicators_do_not_gate13(self):
        self.b._current_monster_observation(self.entity()).observe_success(6,self.b.skill_rx_seq)
        self.b._current_area_observation(self.entity()).observe_report(1,self.b.skill_rx_seq)
        self.assertEqual((await self.submit())['status'],'pending')
        await self.area(); await self.mp(); self.assertEqual(self.result()['status'],'confirmed')

    async def test_disconnect_keeps_first_damage_evidence_without_replay(self):
        await self.submit(); await self.area(); rows = self.result()['results']; self.b.set_phase('reconnecting')
        self.assertEqual(self.result()['status'],'unconfirmed')
        await self.mp(); await self.area()
        self.assertEqual(self.result()['results'],rows); self.assertEqual(self.entity()['hp'],77)
        self.assertEqual(len(self.frames),1)

    async def test_new_generation_does_not_abort_new_entry(self):
        await self.submit(); self.b.entry_generation += 1; self.b.check_area_damage_continuity()
        self.assertEqual(self.result()['status'],'unconfirmed'); self.assertFalse(self.aborted)

    async def test_owner_revocation_closes_only_owned_zone(self):
        await self.submit(); self.b.owner_pet_context = None; self.b.check_area_damage_continuity()
        self.assertEqual(self.result()['status'],'unconfirmed'); self.assertTrue(self.aborted)

    async def test_natural_mp_growth_requires_adjacent_cost(self):
        await self.submit(); await self.mp(201); await self.mp(130); await self.area()
        self.assertFalse(self.result()['mp_observed']); await self.expire()
        self.assertEqual(self.result()['status'],'unconfirmed'); self.assertEqual(self.entity()['hp'],77)

    async def test_known_cost_after_natural_growth_confirms(self):
        await self.submit(); await self.mp(201); await self.mp(131); await self.area()
        self.assertEqual(self.result()['status'],'confirmed')


if __name__ == '__main__':
    unittest.main()
