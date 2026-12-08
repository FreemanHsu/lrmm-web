"""T866 independent offline probes. No live sockets/config or shared cache writes.

Run: TMPDIR="$PWD/var/t866/tmp" PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B var/t866/probe_area_heal.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tests/unit'))
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch
import test_area_heal_session as fixture
from test_owner_pet_session import delta, packet


@asynccontextmanager
async def session():
    h = fixture.AreaHealSessionTests('test_owner_bc_hp_mp_same_sequence_is_atomic')
    await h.asyncSetUp()
    try:
        yield h
    finally:
        await h.asyncTearDown()


def area(h, *, source=None, rows=(3,), level=2):
    owner = h.obj['target']['id']
    return struct.pack('<BHBHBHBH', 0x95, (3 << 13) | (owner if source is None else source),
                       3, owner, 1, 12, level, len(rows)) + b''.join(
        struct.pack('<BHHB', 1, (kind << 13) | owner, 900, 1) for kind in rows)


class IndependentAreaHealProbes(unittest.IsolatedAsyncioTestCase):
    async def test_1_actual_multi_hp_changes_and_last_member_obligation(self):
        async with session() as h:
            for kind in (3, 0, 1, 2):
                await h.receive(delta(active=kind, index=10, value=1))
            before = deepcopy(h.b.world)
            await h.submit()
            await h.receive(delta(active=0, index=10, value=2))
            await h.mp()
            await h.area(kinds=(3, 0, 1, 2), foreign=True)
            for kind in (3, 1):
                await h.receive(delta(active=kind, index=10, value=2))
            self.assertEqual(h.result()['status'], 'pending')
            self.assertFalse(h.result()['results'][3]['hp_observed'])
            await h.receive(delta(active=2, index=10, value=2))
            self.assertEqual(h.result()['status'], 'confirmed')
            self.assertEqual([r['hp_observed'] for r in h.result()['results']], [True]*4+[None])
            self.assertEqual(h.b.world['player']['hp'], 2)
            self.assertEqual([h.b.world['pets'][f'0:{i}']['hp'] for i in range(3)], [2]*3)
            for key in ('inventory', 'equipment', 'skills', 'quests'):
                self.assertEqual(h.b.world.get(key), before.get(key))
            self.assertEqual(len(h.frames), 1)

    async def test_2_queued95_foreign95_and_same_bc_sequence(self):
        async with session() as h:
            lock, task = await h.queued()
            await h.area(kinds=(3,))
            self.assertFalse(h.result()['area_observed'])
            lock.release()
            self.assertEqual((await task)['status'], 'pending')
            p = h.b.world['player']; values = p['stats'][:]; values[11] = 100
            await h.receive(struct.pack('<BB14HHB', 0xbc, 3, *values, p['free_points'], p['budget']))
            self.assertTrue(h.result()['mp_observed'])
            await h.receive(area(h, source=h.obj['target']['id']+1))
            await h.receive(area(h, level=1))
            self.assertEqual(h.result()['status'], 'pending')
            self.assertFalse(h.result()['area_observed'])
            await h.area(kinds=(3,), foreign=True)
            self.assertEqual(h.result()['status'], 'confirmed')
            self.assertTrue(h.result()['results'][0]['hp_observed'])
            self.assertIsNone(h.result()['results'][1]['target'])
            self.assertEqual(len(h.frames), 1)

    async def test_3_noncenter_replacement_cannot_use_old_hp_or_late95(self):
        async with session() as h:
            await h.submit()
            await h.hp(1)
            await h.mp()
            await h.receive(packet(storage=0, slot=1, marker=2))
            terminal = h.result()
            self.assertIn(terminal['status'], ('unconfirmed', 'conflict'))
            await h.area(kinds=(1,))
            await h.hp(1)
            self.assertEqual(h.result(), terminal)
            self.assertTrue(h.aborted)
            self.assertEqual(len(h.frames), 1)

    async def test_4_prewrite_and_postwrite_errors_no_repeat_or_cross_skill_id(self):
        for after_write in (False, True):
            with self.subTest(after_write=after_write):
                async with session() as h:
                    if after_write:
                        async def failed_drain():
                            raise OSError('synthetic drain failure')
                        h.drain_hook = failed_drain
                        result = await h.submit()
                    else:
                        lock, task = await h.queued()
                        h.b.world['player']['stats'][11] -= 1
                        lock.release()
                        result = await task
                    self.assertEqual(result['status'], 'unconfirmed')
                    self.assertEqual(len(h.frames), int(after_write))
                    self.assertEqual(await h.submit(), result)
                    changed = deepcopy(h.obj)
                    changed['target']['kind'] = 0
                    changed['target'].update(generation=1, resource=1)
                    with self.assertRaises(ValueError):
                        await h.b.cast_area_heal(changed)
                    with self.assertRaises(ValueError):
                        await h.b.cast_self_heal(dict(epoch=h.b.epoch, request_id=h.obj['request_id'], expected=dict(skill=6, level=5)))
                    await h.hp(); await h.mp(); await h.area(kinds=(3,))
                    self.assertEqual(h.result(), result)
                    self.assertEqual(len(h.frames), int(after_write))
                    self.assertTrue(h.aborted)

    async def test_5_old_entry_timer_history_id_and_late_result(self):
        async with session() as h:
            await h.submit(); await h.mp()
            timer = h.timers.pop()
            h.b.epoch += 1
            h.b.world = deepcopy(h.b.world)
            h.b.reset_skill_entry()
            history = h.result()
            self.assertEqual(history['status'], 'unconfirmed')
            self.assertTrue(history['prior_session'])
            with patch('area_heal_session.REPLY_TIMEOUT', 0):
                await timer
            await h.area(kinds=(3,)); await h.hp()
            self.assertEqual(h.result(), history)
            self.assertFalse(h.aborted)
            with self.assertRaises(ValueError):
                await h.submit(epoch=h.b.epoch)
            with self.assertRaises(ValueError):
                await h.b.cast_self_heal(dict(epoch=h.b.epoch, request_id=h.obj['request_id'], expected=dict(skill=6, level=5)))
            self.assertEqual(len(h.frames), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
