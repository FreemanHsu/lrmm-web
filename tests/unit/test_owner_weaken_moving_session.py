"""T1036: received monster revisions, actual Connection gates, no network."""
import _paths
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

from protocol import crypt
from skill_cast import owner_weaken_request
import test_owner_weaken_session as fixture
import test_owner_motion_commands_integration as motion_fixture


@asynccontextmanager
async def session():
    h = fixture.OwnerWeakenSessionTests()
    await h.asyncSetUp()
    try:
        yield h
    finally:
        await h.asyncTearDown()


def select_revision(h):
    h.obj['expected']['target_motion_revision'] = h.entity()['motion_revision']


async def move_target(h, *, cell=None, target=None):
    cell = h.cell if cell is None else cell
    target = [cell[0] + 1, cell[1]] if target is None else target
    await h.receive(struct.pack('<BHB4BI', 0x78, (4 << 13) | 27, 5, *cell, *target, 0))


async def revise(h, kind):
    if kind == 'aba':
        await move_target(h)
        await h.stop_monster()
    elif kind == 'same-value':
        await h.stop_monster()
    else:
        await h.receive(struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 0, *h.cell))


class OwnerWeakenMovingTests(unittest.IsolatedAsyncioTestCase):
    async def test_current_moving_report_writes_fixed9_and_later_motion_keeps_both_receipt_orders(self):
        for alarm_first in (False, True):
            for death in (False, True):
                with self.subTest(alarm_first=alarm_first, death=death):
                    async with session() as h:
                        await move_target(h)
                        select_revision(h)
                        original = deepcopy(h.obj)
                        self.assertEqual((await h.submit())['status'], 'pending')
                        frame = h.frames[0]
                        self.assertEqual(crypt(frame[3:], frame[2], h.b.client.zone.mix)[4:], owner_weaken_request(27))
                        await move_target(h, target=[h.cell[0] + 2, h.cell[1]])
                        if death:
                            await h.receive(struct.pack('<BHB2B5x', 0x6e, (4 << 13) | 27, 1, *h.cell))
                        if alarm_first:
                            await h.alarm()
                            await h.mp()
                        else:
                            await h.mp()
                            await h.alarm()
                        result = h.result()
                        self.assertEqual(result['status'], 'confirmed')
                        self.assertEqual(result['target'], original['target'])
                        self.assertEqual(result['expected'], {'mp': 100, 'cost': 40})
                        self.assertEqual(result['death_observed'], death)
                        self.assertNotIn('damage', result)
                        self.assertEqual(h.entity()['hp'], 0 if death else 100)
                        self.assertEqual(await h.submit(), result)
                        self.assertEqual(len(h.frames), 1)
                        self.assertFalse(h.aborted)

    async def test_new_moving6c_revision_zero_and_static6a_without_target_are_valid(self):
        for moving in (False, True):
            with self.subTest(moving=moving):
                async with session() as h:
                    packet = (struct.pack('<BHHB4BIH5xHHB', 0x6c, (4 << 13) | 27,
                              (89 << 5) | 5, 0, *h.cell, h.cell[0] + 1, h.cell[1], 0, 5, 100, 100, 0)
                              if moving else h.spawn_packet)
                    await h.receive(packet)
                    h.obj['target'] = {k: h.entity()[k] for k in ('key', 'resource', 'entry_generation')}
                    select_revision(h)
                    self.assertEqual(h.obj['expected']['target_motion_revision'], 0)
                    self.assertEqual((await h.submit())['status'], 'pending')
                    self.assertEqual(len(h.frames), 1)

    async def test_revision_request_and_current_entity_fail_closed(self):
        async with session() as h:
            original = deepcopy(h.obj['expected'])
            invalid = [original | {'target_motion_revision': v}
                       for v in (None, True, -1, 1.0, '1', 9007199254740992, original['target_motion_revision'] + 1)]
            invalid += [{k: v for k, v in original.items() if k != 'target_motion_revision'}, original | {'extra': 1}]
            for expected in invalid:
                with self.subTest(expected=expected), self.assertRaises(ValueError):
                    await h.submit(expected=expected)
            for revision in (None, True, -1, 9007199254740992):
                with patch.dict(h.entity(), motion_revision=revision), self.assertRaises(ValueError):
                    await h.submit()
            self.assertEqual(h.frames, [])
            with patch.dict(h.entity(), motion_revision=9007199254740991):
                self.assertEqual((await h.submit(expected=original | {'target_motion_revision': 9007199254740991}))['status'], 'pending')
            self.assertEqual(len(h.frames), 1)

    async def test_target_report_shapes_and_reported_distance(self):
        async with session() as h:
            before = deepcopy(h.entity())
            cases = [before | {field: value} for field, value in (
                ('cell', [True, 1]), ('cell', [256, 1]), ('cell', None),
                ('target', None), ('target', [256, 1]), ('target', [1.0, 1]))]
            cases.append({k: v for k, v in before.items() if k != 'target'} | {'deadline': 1})
            for entity in cases:
                with patch.dict(h.entity(), entity, clear=True), self.assertRaises(ValueError):
                    await h.submit()
            for distance in (9, 8):
                await move_target(h, cell=[h.cell[0] - distance, h.cell[1]], target=[h.cell[0] - distance + 1, h.cell[1]])
                select_revision(h)
                if distance == 9:
                    with self.assertRaises(ValueError):
                        await h.submit()
                    self.assertEqual(h.frames, [])
                else:
                    self.assertEqual((await h.submit())['status'], 'pending')
                    self.assertEqual(len(h.frames), 1)

    async def test_received_revision_revokes_request_queued_on_shared_lock(self):
        for kind in ('same-value', 'aba', 'state'):
            with self.subTest(kind=kind):
                async with session() as h:
                    await h.b.request_lock.acquire()
                    task = asyncio.create_task(h.submit())
                    try:
                        await asyncio.sleep(0)
                        self.assertIsNone(h.b.skill_intent)
                        await revise(h, kind)
                    finally:
                        h.b.request_lock.release()
                    with self.assertRaises(ValueError):
                        await task
                    self.assertEqual(h.frames, [])
                    self.assertIsNone(h.b.skill_intent)

    async def test_received_revision_revokes_actual_connection_write(self):
        for kind in ('same-value', 'aba', 'state'):
            with self.subTest(kind=kind):
                async with session() as h:
                    lock, task = await h.queued()
                    try:
                        await revise(h, kind)
                    finally:
                        lock.release()
                    self.assertEqual((await task)['status'], 'unconfirmed')
                    self.assertEqual(h.frames, [])
                    self.assertTrue(h.aborted)

    async def test_new_revision_same_request_id_never_reissues(self):
        async with session() as h:
            await move_target(h)
            select_revision(h)
            first = await h.submit()
            await move_target(h)
            self.assertEqual(await h.submit(), first)
            select_revision(h)
            with self.assertRaises(ValueError):
                await h.submit()
            self.assertEqual(len(h.frames), 1)

    async def test_moving_target_requires_stationary_owner_and_four_ten_remain_static(self):
        for skill in (4, 9, 10):
            for owner_moving in (False, True):
                with self.subTest(skill=skill, owner_moving=owner_moving):
                    async with motion_fixture.session(skill) as h:
                        if owner_moving:
                            await h.moving()
                        await move_target(h)
                        if skill == 9:
                            select_revision(h)
                        if skill == 9 and not owner_moving:
                            self.assertEqual((await h.submit())['status'], 'pending')
                            self.assertEqual(h.payloads(), [owner_weaken_request(27)])
                        else:
                            with self.assertRaises(ValueError):
                                await h.submit()
                            self.assertEqual(h.frames, [])

    async def test_new_owner_commands_revoke_moving_target_queued_write(self):
        for kind in ('move', 'stop', 'attack'):
            with self.subTest(kind=kind):
                async with motion_fixture.session(9) as h:
                    await move_target(h)
                    select_revision(h)
                    lock, cast = await h.queued()
                    generation = h.b.owner_motion_commands.sequence
                    obj = (h.move_obj([h.cell[0] + 3, h.cell[1]]) if kind == 'move'
                           else dict(epoch=h.b.epoch, target='4:27'))
                    if kind == 'attack':
                        obj['expected_target'] = {key: h.entity()[key]
                                                  for key in ('resource', 'entry_generation')}
                    command = asyncio.create_task(h.b.api_post('/api/' + kind, obj))
                    try:
                        for _ in range(30):
                            if h.b.owner_motion_commands.sequence > generation:
                                break
                            await asyncio.sleep(0)
                        self.assertGreater(h.b.owner_motion_commands.sequence, generation)
                    finally:
                        lock.release()
                    self.assertEqual((await cast)['status'], 'unconfirmed')
                    outcomes = await asyncio.gather(command, return_exceptions=True)
                    self.assertIsInstance(outcomes[0], ValueError)
                    self.assertEqual(h.frames, [])
                    self.assertTrue(h.aborted)

    async def test_written_moving_target_receipt_survives_rejected_owner_move(self):
        async with motion_fixture.session(9) as h:
            await move_target(h)
            select_revision(h)
            await h.submit()
            with self.assertRaises(ValueError):
                await h.b.api_post('/api/move', h.move_obj([h.cell[0] + 3, h.cell[1]]))
            await move_target(h, target=[h.cell[0] + 2, h.cell[1]])
            await h.mp(60)
            await h.alarm(skill=9)
            self.assertEqual(h.result()['status'], 'confirmed')
            self.assertEqual(h.payloads(), [owner_weaken_request(27)])
            self.assertFalse(h.aborted)

    async def test_four_ten_reject_nine_only_field(self):
        for skill in (4, 10):
            with self.subTest(skill=skill):
                async with motion_fixture.session(skill) as h:
                    select_revision(h)
                    with self.assertRaises(ValueError):
                        await h.submit()
                    self.assertEqual(h.frames, [])

    async def test_moving_target_rejection_and_unknown_results_are_not_retried(self):
        for raw in (0, 3, 14):
            with self.subTest(raw=raw):
                async with session() as h:
                    await move_target(h)
                    select_revision(h)
                    await h.submit()
                    await move_target(h)
                    await h.alarm(result=raw)
                    self.assertEqual(h.result()['status'], 'rejected' if raw == 3 else 'unconfirmed')
                    self.assertEqual(h.b.world['player']['stats'][11], 100)
                    self.assertEqual(h.aborted, raw != 3)
                    self.assertEqual(len(h.frames), 1)


if __name__ == '__main__':
    unittest.main()
