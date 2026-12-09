"""A written movement superseded while draining cannot strand pending online."""
import _paths
import asyncio
import unittest
from test_owner_motion_commands_integration import session

class MotionSendSupersessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_new_intent_during_written_movement_drain_recovers_without_98(self):
        async with session() as h:
            entered,release=asyncio.Event(),asyncio.Event()
            async def drain():
                entered.set();await release.wait()
            h.drain_hook=drain
            moving=asyncio.create_task(h.b.api_post('/api/move',h.move_obj([h.cell[0]+2,h.cell[1]])))
            try:
                await asyncio.wait_for(entered.wait(),1)
                self.assertIsNotNone(h.b.pending)
                h.b.reserve_owner_motion('move')
            finally:
                release.set();results=await asyncio.gather(moving,return_exceptions=True);h.drain_hook=None
            self.assertIsInstance(results[0],ValueError)
            self.assertEqual([p[0]for p in h.payloads()],[0x72])
            self.assertEqual(h.b.phase,'reconnecting')
            self.assertFalse(h.b.ready)
            self.assertTrue(h.aborted)
            self.assertFalse((h.b.owner_motion_state()or{}).get('confirmed',False))
