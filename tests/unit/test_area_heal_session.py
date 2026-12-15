"""Actual production12 dispatch/Connection lock with synthetic, offline packets."""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch
from client import GameClient
from protocol import crypt
from area_heal_codec import area_heal_request
from area_heal_session import AreaHealSession
import test_fireball_session as fixture
from test_owner_pet_session import packet, delta


class AreaHealSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.FireballSessionTests.asyncSetUp(self)
        await self.receive(b'\x4a\x02' + struct.pack('<BBH4xBBH4x', 6, 5, 70, 12, 2, 45))
        self.b.world['player']['stats'][11] = 200
        self.b.world['player']['stats'][13] = 300
        for slot in range(3):
            await self.receive(packet(storage=0, slot=slot))
        self.obj = dict(epoch=self.b.epoch, request_id='area-heal', expected=dict(skill=12, level=2, mp=200),
                        target=dict(kind=3, id=self.b.world['player']['entity_id'], generation=0, resource=0))
        c = self.b.client; c._self_heal_identity = b'FAKE!'
        c.send_area_heal_guarded = lambda *args: GameClient.send_area_heal_guarded(c, *args)
        self.frames.clear()
    asyncTearDown = fixture.FireballSessionTests.asyncTearDown
    entity = fixture.FireballSessionTests.entity
    stop_monster = fixture.FireballSessionTests.stop_monster
    result = fixture.FireballSessionTests.result
    queued = fixture.FireballSessionTests.queued
    receive = fixture.FireballSessionTests.receive

    async def submit(self, **changes):
        return await self.b.api_post('/api/skill/area-heal', self.obj | changes)

    async def mp(self, value=100):
        await self.receive(delta(active=3, index=11, value=value))

    async def hp(self, kind=3):
        p = self.b.world['player'] if kind == 3 else self.b.world['pets'][f'0:{kind}']
        await self.receive(delta(active=kind, index=10, value=p['hp']))

    async def area(self, kinds=(3, 0, 1), foreign=False):
        owner = self.obj['target']['id']; rows=[(k, owner) for k in kinds]
        if foreign: rows.append((0, owner+1))
        await self.receive(struct.pack('<BHBHBHBH', 0x95, (3<<13)|owner,
                          self.obj['target']['kind'], owner, 1, 12, self.obj['expected']['level'], len(rows))
                          + b''.join(struct.pack('<BHHB', 1, (k<<13)|i, 900, 1) for k,i in rows))

    async def test_other_area_heal_before_own_hp_does_not_consume_or_break_pending(self):
        from test_remote_presence import introduction

        peer = (self.obj['target']['id'] + 1) % 1024
        await self.receive(introduction(owner=peer))
        await self.receive(introduction(owner=peer, kind=1))
        await self.submit()
        self.b.events.clear()
        for level in (3, 2):
            await self.receive(struct.pack('<BHBHBHBHBHHB', 0x95, (3<<13)|peer, 1, peer,
                                           1, 12, level, 1, 1, (1<<13)|peer, 900, 1))
        self.assertEqual([e['type'] for e in self.b.events], ['skill_area_broadcast'])
        self.assertEqual(self.b.events[-1]['target'], f'1:{peer}')
        self.assertNotIn('results', self.b.events[-1])
        self.assertEqual(self.result()['status'], 'pending')
        await self.hp()
        await self.area(kinds=(3,))
        await self.mp()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_current_profile_real_private_write_three_owned_hp_before95_and_foreign_report(self):
        before = deepcopy(self.b.world)
        self.assertIsNone(AreaHealSession._area_heal_profile(self.b))
        self.assertEqual(self.b.area_heal_capability_view()['mp_cost'], 100)
        self.assertEqual((await self.submit())['status'], 'pending')
        frame=self.frames[0]
        self.assertEqual(crypt(frame[3:], frame[2], self.b.client.zone.mix)[4:], area_heal_request(self.obj['target']['id'],3,b'FAKE!'))
        for k in (3,0,1):await self.hp(k)
        await self.mp();await self.area(foreign=True)
        r=self.result();self.assertEqual(r['status'],'confirmed')
        self.assertEqual([x['hp_observed'] for x in r['results']], [True,True,True,None])
        self.assertEqual(r['results'][-1]['target'],None)
        self.assertEqual(r['results'][0]['value'],900)
        for key in ('inventory','equipment','skills','quests'):self.assertEqual(self.b.world.get(key),before.get(key))
        for key,pet in before['pets'].items():
            after=self.b.world['pets'][key]
            for field in ('resource','generation','hp','max_hp','stats','storage','slot'):
                self.assertEqual(after.get(field),pet.get(field))
        self.assertEqual(await self.submit(),r);self.assertEqual(len(self.frames),1)

    async def test_other_known_area_skill_does_not_steal_pending_context(self):
        await self.submit()
        await self.receive(struct.pack('<BHBHBHBH',0x95,(3<<13)|31,4,27,1,11,1,0))
        self.assertEqual(self.result()['status'],'pending')
        await self.hp();await self.mp();await self.area(kinds=(3,))
        self.assertEqual(self.result()['status'],'confirmed')

    async def test_missing_one_hp_never_confirmed_and_timeout_no_resend(self):
        await self.submit();await self.mp();await self.hp(3);await self.area(kinds=(3,0))
        self.assertEqual(self.result()['status'],'pending')
        with patch('area_heal_session.REPLY_TIMEOUT',0):await self.timers.pop()
        self.assertEqual(self.result()['status'],'unconfirmed');self.assertEqual(len(self.frames),1)
        await self.hp(0);self.assertEqual(self.result()['status'],'unconfirmed')

    async def test_owner_bc_hp_mp_same_sequence_is_atomic(self):
        await self.submit()
        p=self.b.world['player']; stats=p['stats'][:];stats[11]=100
        # BC03 has free points and speed; pet BC has a different tail.
        await self.receive(struct.pack('<BB14HHB',0xbc,3,*stats,p['free_points'],p['budget']))
        await self.area(kinds=(3,))
        self.assertEqual(self.result()['status'],'confirmed')

    async def test_natural_mp_growth_then_exact_adjacent_cost(self):
        await self.submit();await self.mp(201);await self.hp();await self.mp(101);await self.area(kinds=(3,))
        self.assertEqual(self.result()['status'],'confirmed')

    async def test_level_one_uses_same_codec_and_seventy_cost(self):
        await self.receive(b'\x4a\x01'+struct.pack('<BBH4x',12,1,15));self.obj['expected']['level']=1
        await self.submit();await self.hp();await self.mp(130);await self.area(kinds=(3,))
        self.assertEqual(self.result()['status'],'confirmed');self.assertEqual(self.result()['expected']['cost'],70)

    async def test_pet_center_checks_current_generation_and_receives95_before_stats(self):
        p=self.b.world['pets']['0:0'];self.obj['target'].update(kind=0,generation=p['generation'],resource=p['resource'])
        owner=self.b.latest[0];a=self.b.latest[1];a.update(cell=owner['cell'][:],target=owner['cell'][:],position_valid=True)
        await self.submit();await self.area(kinds=(0,));await self.hp(0);await self.mp()
        self.assertEqual(self.result()['status'],'confirmed')

    async def test_frozen_non_center_pet_replaced_cannot_drop_hp_obligation(self):
        await self.submit();await self.receive(packet(storage=0,slot=1,marker=2))
        self.assertIn(self.result()['status'],('unconfirmed','conflict'))
        self.assertEqual(len(self.frames),1)

    async def test_queued_source_change_writes_nothing(self):
        lock,task=await self.queued();self.b.world['player']['stats'][11]-=1;lock.release();await task
        self.assertEqual(len(self.frames),0);self.assertEqual(self.result()['status'],'unconfirmed')

    async def test_rejection_and_cross_skill_request_id_no_second_send(self):
        await self.submit();owner=self.obj['target']['id']
        await self.receive(struct.pack('<BHBHH',0x99,(3<<13)|(3<<10)|owner,2,12,0))
        self.assertEqual(self.result()['status'],'rejected')
        with self.assertRaises(ValueError):await self.b.cast_self_heal(dict(epoch=self.b.epoch,request_id='area-heal',expected=dict(skill=6,level=5)))
        self.assertEqual(len(self.frames),1)

    async def test_unknown_own_success_row_requires_resync_not_foreign_exemption(self):
        await self.submit();await self.mp();await self.area(kinds=(4,))
        self.assertEqual(self.result()['status'],'unconfirmed')

if __name__ == '__main__':unittest.main()
