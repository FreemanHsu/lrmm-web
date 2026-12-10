"""T972 finite offline command provenance + real Connection write-lock checks.

Only the writer, generated collision assets and skill configuration providers
are synthetic. Movement, 75 parsing, skill selection and final framing are real.
"""
import _paths
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import struct
import unittest

from client import Connection, GameClient
from owner_motion_commands import OwnerMotionCommands
from protocol import crypt
from owner_weaken_profiles import profile as weaken_profile
from owner_bind_profiles import profile as bind_profile
from skill_cast import monster_stun_request, owner_weaken_request, owner_bind_request
import test_monster_stun_session as fixture
from test_map_collision_session import resource


class MotionHarness(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixture.MonsterStunSessionTests.asyncSetUp
    asyncTearDown = fixture.MonsterStunSessionTests.asyncTearDown
    receive = fixture.MonsterStunSessionTests.receive
    entity = fixture.MonsterStunSessionTests.entity
    stop_monster = fixture.MonsterStunSessionTests.stop_monster
    result = fixture.MonsterStunSessionTests.result
    queued = fixture.MonsterStunSessionTests.queued
    mp = fixture.MonsterStunSessionTests.mp
    alarm = fixture.MonsterStunSessionTests.alarm
    alarm_packet = fixture.MonsterStunSessionTests.alarm_packet

    async def select(self, skill):
        self.skill = skill
        rows = ((1, 1, 4), (4, 6, 105), (6, 5, 70), (8, 5, 65), (9, 1, 5), (10, 1, 5))
        await self.receive(bytes((0x4a, len(rows))) + b''.join(struct.pack('<BBH4x', *r) for r in rows))
        self.b._owner_weaken_profile = lambda: weaken_profile(1)
        self.b._owner_bind_profile = lambda: bind_profile(1)
        client = self.b.client
        client.send_owner_weaken_guarded = lambda *a: GameClient.send_owner_weaken_guarded(client, *a)
        client.send_owner_bind_guarded = lambda *a: GameClient.send_owner_bind_guarded(client, *a)
        self.obj.update(expected=dict(skill=skill, level=6 if skill == 4 else 1, mp=100))
        if skill == 9:
            self.obj['expected']['target_motion_revision'] = self.entity()['motion_revision']

    async def submit(self, **changes):
        path = {4: 'monster-stun', 9: 'owner-weaken', 10: 'owner-bind'}[self.skill]
        return await self.b.api_post('/api/skill/' + path, self.obj | changes)

    def payloads(self):
        return [crypt(frame[3:], frame[2], self.b.client.zone.mix)[4:] for frame in self.frames]

    def move_obj(self, target):
        actors = self.b.owner_move_plan().public()['actors']
        actors[0]['target'] = list(target)
        return dict(epoch=self.b.epoch, actors=actors)

    async def report(self, cell, target):
        await self.receive(bytes((0x75, *cell, *target)) + struct.pack('<I', 12345))

    async def moving(self, cell=None, target=None):
        cell = self.cell if cell is None else cell
        target = [cell[0] + 2, cell[1]] if target is None else target
        await self.b.api_post('/api/move', self.move_obj(target))
        self.assertEqual([p[0] for p in self.payloads()], [0x72])
        await self.report(cell, target)
        self.assertIsNone(self.b.pending)
        self.assertTrue(self.b.owner_motion_state()['confirmed'])
        self.assertNotEqual(self.b.latest[0]['cell'], self.b.latest[0]['target'])
        self.frames.clear()


@asynccontextmanager
async def session(skill=4):
    h = MotionHarness()
    await h.asyncSetUp()
    try:
        h.assertIsInstance(h.b.client.zone, Connection)
        h.b.reset_map_collision(resource(h.b.world['map']))
        await h.select(skill)
        h.frames.clear()
        yield h
    finally:
        await h.asyncTearDown()


class OwnerMotionIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_movement_drain_controls_postwrite75_qualification(self):
        for failed in (False, True):
            with self.subTest(drain_fails=failed):
                async with session() as h:
                    entered, release = asyncio.Event(), asyncio.Event()

                    async def drain():
                        entered.set()
                        await release.wait()
                        if failed:
                            raise OSError('synthetic movement drain failure')

                    h.drain_hook = drain
                    target = [h.cell[0] + 2, h.cell[1]]
                    moving = asyncio.create_task(h.b.api_post('/api/move', h.move_obj(target)))
                    try:
                        await asyncio.wait_for(entered.wait(), 1)
                        self.assertEqual([p[0] for p in h.payloads()], [0x72])
                        self.assertTrue(h.b.client.zone.lock.locked())
                        await h.report(h.cell, target)
                        self.assertFalse(moving.done())
                        self.assertIsNone(h.b.pending)
                        self.assertFalse(h.b.owner_motion_state()['confirmed'])
                        with self.assertRaises(ValueError):
                            h.b._monster_stun_selection(h.obj)
                    finally:
                        release.set()
                        outcomes = await asyncio.gather(moving, return_exceptions=True)
                        h.drain_hook = None
                    if failed:
                        self.assertIsInstance(outcomes[0], ValueError)
                        self.assertFalse((h.b.owner_motion_state() or {}).get('confirmed', False))
                        self.assertFalse(h.b.owner_motion_commands.view(h.b.latest.get(0))['confirmed'])
                        self.assertEqual(h.b.phase, 'reconnecting')
                        self.assertTrue(h.aborted)
                        with self.assertRaises(ValueError):
                            await h.submit()
                        self.assertEqual([p[0] for p in h.payloads()], [0x72])
                    else:
                        self.assertIsInstance(outcomes[0], dict)
                        self.assertTrue(h.b.owner_motion_state()['confirmed'])
                        h.frames.clear()
                        self.assertEqual((await h.submit())['status'], 'pending')
                        self.assertEqual(h.payloads(), [monster_stun_request(27)])

    async def test_remaining_envelope_each_profile_writes_once_and_confirms(self):
        for skill in (4, 9, 10):
            with self.subTest(skill=skill):
                async with session(skill) as h:
                    await h.moving()
                    wire_motion = deepcopy(h.b.latest[0])
                    selected = h.b._monster_stun_selection(h.obj)
                    self.assertEqual(selected['owner_motion']['mode'], 'reported_motion_envelope')
                    self.assertEqual(selected['positions'][0], wire_motion['cell'])
                    self.assertEqual((await h.submit())['status'], 'pending')
                    encode = {4: monster_stun_request, 9: owner_weaken_request, 10: owner_bind_request}[skill]
                    self.assertEqual(h.payloads(), [encode(27)])
                    await h.mp(10 if skill == 4 else 60)
                    await h.alarm(skill=skill)
                    self.assertEqual(h.result()['status'], 'confirmed')
                    self.assertEqual(await h.submit(), h.result())
                    self.assertEqual(len(h.frames), 1)
                    self.assertEqual(h.b.latest[0], wire_motion)

    async def test_far_current_moving_monster_and_exit_metadata_reject(self):
        for case in ('far-current', 'moving-monster', 'exit-in-alternate-envelope'):
            with self.subTest(case=case):
                async with session() as h:
                    if case == 'far-current':
                        c = [h.cell[0] - 9, h.cell[1]]
                        await h.moving(c, [h.cell[0] - 1, h.cell[1]])
                    else:
                        await h.moving()
                    if case == 'moving-monster':
                        await h.receive(struct.pack('<BHB4BI', 0x78, (4 << 13) | 27, 5,
                                                    *h.cell, h.cell[0] + 1, h.cell[1], 0))
                    if case == 'exit-in-alternate-envelope':
                        attrs = list(h.b.attrs)
                        t = h.b.latest[0]['target']
                        attrs[(t[0] + 2) * h.b.height + t[1] + 2] = 100
                        h.b.attrs = tuple(attrs)
                    with self.assertRaises(ValueError):
                        await h.submit()
                    self.assertEqual(h.frames, [])

    async def test_queued_public_motion_intents_revoke_final_98(self):
        for kind in ('move', 'stop', 'attack'):
            with self.subTest(kind=kind):
                async with session() as h:
                    await h.moving()
                    lock, cast = await h.queued()
                    generation = h.b.owner_motion_commands.sequence
                    obj = (h.move_obj([h.cell[0] + 3, h.cell[1]]) if kind == 'move'
                           else dict(epoch=h.b.epoch, target='4:27'))
                    if kind == 'attack':
                        obj['expected_target'] = {key: h.entity()[key]
                                                  for key in ('resource', 'entry_generation')}
                    motion = asyncio.create_task(h.b.api_post('/api/' + kind, obj))
                    try:
                        for _ in range(30):
                            if h.b.owner_motion_commands.sequence > generation:
                                break
                            await asyncio.sleep(0)
                        self.assertEqual(h.b.owner_motion_state()['kind'], kind)
                        self.assertFalse(h.b.owner_motion_state()['confirmed'])
                    finally:
                        lock.release()
                    self.assertEqual((await cast)['status'], 'unconfirmed')
                    outcomes = await asyncio.gather(motion, return_exceptions=True)
                    self.assertIsInstance(outcomes[0], ValueError)
                    self.assertEqual(h.frames, [])

    async def test_written_98_receipt_survives_later_rejected_movement(self):
        async with session() as h:
            await h.moving()
            self.assertEqual((await h.submit())['status'], 'pending')
            with self.assertRaises(ValueError):
                await h.b.api_post('/api/move', h.move_obj([h.cell[0] + 3, h.cell[1]]))
            self.assertFalse(h.b.owner_motion_state()['confirmed'])
            await h.mp()
            await h.alarm()
            self.assertEqual(h.result()['status'], 'confirmed')
            self.assertEqual([p[0] for p in h.payloads()], [0x98])
            self.assertFalse(h.aborted)

    async def test_final_write_rechecks_context_command_revision_collision_and_target(self):
        for case in ('epoch', 'command', 'revision', 'collision', 'target'):
            with self.subTest(case=case):
                async with session() as h:
                    await h.moving()
                    lock, cast = await h.queued()
                    try:
                        if case == 'epoch':
                            h.b.epoch += 1
                        elif case == 'command':
                            h.b.reserve_owner_motion('move')
                        elif case == 'revision':
                            await h.report(h.b.latest[0]['cell'], h.b.latest[0]['target'])
                            self.assertTrue(h.b.owner_motion_state()['confirmed'])
                        elif case == 'collision':
                            # Real reset creates an identical grid with a new collision token.
                            h.b.reset_map_collision(resource(h.b.world['map']))
                        else:
                            h.entity()['hp'] -= 1
                    finally:
                        lock.release()
                    self.assertEqual((await cast)['status'], 'unconfirmed')
                    self.assertEqual(h.frames, [])


class OwnerMotionCommandTests(unittest.TestCase):
    def setUp(self):
        self.commands = OwnerMotionCommands()
        self.commands.reset(1, 1, [20, 20])

    def prepare(self, target):
        ticket = self.commands.reserve('move')
        self.assertTrue(self.commands.prepare(ticket, target))
        return ticket

    def confirmed(self, target, revision):
        return self.commands.view(dict(target=target, motion_revision=revision))['confirmed']

    def complete(self, target, revision):
        ticket = self.prepare(target)
        self.assertTrue(self.commands.gate(ticket))
        self.commands.observe(target, revision)
        self.assertTrue(self.commands.sent(ticket))
        return ticket

    def test_prewrite75_cannot_acknowledge_later_write(self):
        ticket = self.prepare([22, 20])
        self.commands.observe([22, 20], 1)
        self.commands.gate(ticket)
        self.commands.sent(ticket)
        self.commands.observe([22, 20], 2)
        self.assertFalse(self.confirmed([22, 20], 2))

    def test_postwrite75_waits_for_send_return_and_rejects_failed_send(self):
        ticket = self.prepare([22, 20])
        self.commands.gate(ticket)
        self.commands.observe([22, 20], 1)
        self.assertFalse(self.confirmed([22, 20], 1))
        self.commands.sent(ticket)
        self.assertTrue(self.confirmed([22, 20], 1))
        self.commands.fail(ticket)
        self.assertFalse(self.confirmed([22, 20], 1))

    def test_aba_repeat_issued_and_seen_targets_never_reauthorize(self):
        self.complete([22, 20], 1)
        self.assertTrue(self.confirmed([22, 20], 1))
        self.complete([23, 20], 2)
        self.complete([22, 20], 3)
        self.assertFalse(self.confirmed([22, 20], 3))
        ticket = self.prepare([24, 20])  # Even a never-written issued target is retained.
        self.commands.fail(ticket)
        self.complete([24, 20], 4)
        self.assertFalse(self.confirmed([24, 20], 4))
        self.commands.observe([25, 20], 5)
        self.complete([25, 20], 6)
        self.assertFalse(self.confirmed([25, 20], 6))

    def test_unknown_fallback_latches_for_entry_and_fresh_reset_clears_it(self):
        self.commands.reserve('other')
        self.complete([22, 20], 1)
        self.assertFalse(self.confirmed([22, 20], 1))
        self.commands.reserve('stop')
        self.complete([23, 20], 2)
        self.assertFalse(self.confirmed([23, 20], 2))
        generation = self.commands.sequence
        self.commands.reset(2, 2, [30, 30])
        self.assertGreater(self.commands.sequence, generation)
        self.complete([32, 30], 1)
        self.assertTrue(self.confirmed([32, 30], 1))


if __name__ == '__main__':
    unittest.main()
