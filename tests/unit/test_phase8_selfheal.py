"""Synthetic self-heal queue with the production writer lock, no socket."""
import _paths
import asyncio
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from client import Connection, GameClient
from skill_session import SkillSession


class Writer:
    def __init__(self):
        self.frames = []

    def write(self, frame):
        self.frames.append(frame)

    async def drain(self):
        pass


class Client(GameClient):
    def __init__(self):
        self._closed = False
        self._self_heal_identity = bytes(5)
        self._self_heal_zone = self.zone = Connection(None, Writer(), 0, 'zone', lambda *a: None)
        self.queued = asyncio.Event()

    async def send_self_heal_guarded(self, entity, guard):
        self.queued.set()
        await super().send_self_heal_guarded(entity, guard)


class Host(SkillSession):
    def __init__(self):
        self.init_skill_session()
        self.client = Client()
        self.epoch, self.entry_generation = 7, 3
        self.request_lock = asyncio.Lock()
        self.phase, self.ready = 'online', True
        self.pending = self.inventory_intent = None
        self.dialog_session = SimpleNamespace(pending=False, uncertain=False)
        self.world = dict(map='057', skills_snapshot_complete=True,
                          skills=[dict(skill=6, level=5, allocated_sp=70)],
                          player=dict(entity_id=11, name='Owner', hp=80, max_hp=100, status=0,
                                      stats=[0]*10 + [80, 70, 100, 100]),
                          combat=dict(target=None), pickup_pending={})
        self.events = []

    def check_shop_idle(self):
        pass

    def emit(self, kind, **data):
        if kind == 'skill_operation':
            self.events.append(data['operation'])

    def task(self, timer):
        timer.close()

    def cast(self):
        return self.cast_self_heal(dict(epoch=7, request_id='h', expected=dict(skill=6, level=5)))

    def alarm(self):
        self.skill_rx_seq += 1
        self.observe_skill_alarm(struct.pack('<BHBHH', 0x99, 3 << 13 | 3 << 10 | 11, 1, 6, 0))

    def stats(self):
        self.skill_rx_seq += 1
        self.observe_skill_stats({10: 80, 11: 70})


class SelfHealQueue(unittest.IsolatedAsyncioTestCase):
    async def enqueue(self, host):
        send = asyncio.create_task(host.cast())
        await asyncio.wait_for(host.client.queued.wait(), 1)
        return send

    async def test_prewrite_reports_cannot_ack_or_begin_cooldown(self):
        h = Host()
        with patch('bridge.now', return_value=1000) as clock:
            async with h.client.zone.lock:
                send = await self.enqueue(h)
                with self.assertRaises(ValueError):
                    h.check_skill_idle()
                h.alarm()
                h.stats()
                self.assertFalse(h.events)
                self.assertEqual(h.skill_cooldown_until, 0)
                clock.return_value = 2500
            result = await send
            self.assertEqual((result['started_ms'], result['status']), (2500, 'pending'))
            self.assertFalse(any(result[k] for k in ('hp_observed', 'mp_observed', 'success_observed')))
            h.alarm()
            self.assertEqual(h.events[-1]['status'], 'pending')
            self.assertEqual(h.skill_cooldown_until, 6500)
            h.stats()
            self.assertEqual((await h.cast())['status'], 'confirmed')
            self.assertEqual(len(h.client.zone.writer.frames), 1)

    async def test_lock_rechecks_health_mp_identity_entry_and_other_actions(self):
        for change in ('mp', 'death', 'entity', 'entry', 'skill', 'combat', 'dialog', 'cooldown', 'phase', 'invalidated'):
            with self.subTest(change=change):
                h = Host()
                p = h.world['player']
                async with h.client.zone.lock:
                    send = await self.enqueue(h)
                    if change == 'mp':
                        p['stats'][11] = 69
                    elif change == 'death':
                        p['status'] = 1
                    elif change == 'entity':
                        p['entity_id'] += 1
                    elif change == 'entry':
                        h.entry_generation += 1
                    elif change == 'skill':
                        h.world['skills'][0]['level'] = 4
                    elif change == 'combat':
                        h.world['combat']['target'] = '4:1'
                    elif change == 'dialog':
                        h.dialog_session.pending = True
                    elif change == 'cooldown':
                        h.skill_cooldown_until = float('inf')
                    elif change == 'invalidated':
                        h.invalidate_skill()
                    else:
                        h.phase = 'reconnecting'
                with self.assertRaises(ValueError):
                    await send
                # Even if eligibility returns, the rejected ID cannot send.
                p['stats'][11] = 70
                with self.assertRaises(ValueError):
                    await h.cast()
                self.assertFalse(h.client.zone.writer.frames)
                self.assertIsNone(h.client.zone.chain)
                self.assertIsNone(h.skill_intent)
                h.check_skill_idle()
                self.assertFalse(h.events)
                self.assertTrue(h.ready)

    async def test_cancel_before_writer_releases_only_reservation(self):
        h = Host()
        async with h.client.zone.lock:
            send = await self.enqueue(h)
            send.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await send
        h.check_skill_idle()
        with self.assertRaises(ValueError):
            await h.cast()
        self.assertFalse(h.client.zone.writer.frames)
        self.assertFalse(h.events)
        self.assertEqual(h.skill_cooldown_until, 0)
