"""T989 finite synthetic dispatcher probes; read-only source, no sockets/config."""
import sys
sys.path.insert(0,'/Users/jun/Repos/lrmm-web/tests/unit')
import _paths
import unittest,struct,asyncio,copy
from unittest.mock import patch
import test_selected_move_session as selected
from client import ProtocolError

class Probes(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=selected.SelectedMoveSessionTests.asyncSetUp
    asyncTearDown=selected.SelectedMoveSessionTests.asyncTearDown
    intent=selected.SelectedMoveSessionTests.intent
    move=selected.SelectedMoveSessionTests.move

    async def test_current_cell_during_motion_creates_wait_for_no_start_ack(self):
        self.b.latest[3].update(cell=[10,10],target=[12,12])
        await self.move(3,target=[10,10])
        self.assertEqual(self.sent,[bytes.fromhex('74 02 0a 0a')])
        self.assertEqual(self.b.pending['slots'],[3])
        self.assertEqual(self.b.pending['targets'],[[10,10]])

    async def test_authoritative_dead_owner_still_sends73(self):
        self.b.world['player']['entity_id']=17
        await self.b.on_packet(struct.pack('<BHB2BIx',0x6e,3<<13|17,1,10,10,0),20)
        self.assertEqual(self.b.world['player']['status'],1)
        self.assertEqual(self.b.world['player']['hp'],0)
        await self.move(0)
        self.assertEqual(self.sent,[bytes.fromhex('73 0e 0e')])

    async def test_owner_death_at_final_guard_still_sends73(self):
        self.b.world['player']['entity_id']=17
        async def guarded(payload,guard):
            await self.b.on_packet(struct.pack('<BHB2BIx',0x6e,3<<13|17,1,10,10,0),20)
            self.assertTrue(guard())
            self.sent.append(payload)
        self.b.client.send_guarded=guarded
        await self.move(0)
        self.assertEqual(self.sent,[bytes.fromhex('73 0e 0e')])

    async def test_unselected_roster_removal_blocks_selected_owner_final_write(self):
        async def guarded(payload,guard):
            await self.b.on_packet(b'\x53\x02',20)
            if not guard():raise ProtocolError('stale full roster')
            self.sent.append(payload)
        self.b.client.send_guarded=guarded
        with self.assertRaises(ValueError):await self.move(0)
        self.assertEqual(self.sent,[])

    async def test_pet76_never_grants_owner_proof(self):
        self.b.motion_proof=False
        self.b.motion_refresh={'target':(14,14),'sent_ms':0}
        await self.move(3)
        await self.b.authoritative_update(dict(slot=3,cell=[14,14],target=[14,14],budget=5,deadline=10),100)
        self.assertFalse(self.b.motion_proof)
        self.assertFalse((self.b.owner_motion_state() or {}).get('confirmed',False))
        self.assertIsNone(self.b.pending)

    async def test_no_reply_timeout_aborts_once_never_retransmits(self):
        queued=[];self.b.task=queued.append
        try:
            await self.move(3)
            async def fast_sleep(seconds):self.assertEqual(seconds,5)
            with patch('standalone.asyncio.sleep',fast_sleep):await queued[-1]
            self.assertTrue(self.aborted)
            self.assertEqual(self.b.phase,'reconnecting')
            self.assertEqual(self.sent,[bytes.fromhex('74 02 0e 0e')])
        finally:
            for coro in queued:coro.close()

if __name__=='__main__':unittest.main(verbosity=2)
