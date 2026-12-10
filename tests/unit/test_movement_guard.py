import _paths
import unittest
import copy
from bridge import now
from movement_guard import reported_near
import test_core_session


class Bounds(unittest.TestCase):
    def near(self, cell, target, destination=(10, 10), radius=1, flags=None):
        return reported_near({'cell':cell,'target':target,'deadline':0},destination,radius,
                             flags or bytes(400),20,20)

    def test_start_tick_never_proves_arrival(self):
        self.assertFalse(self.near([10,6],[10,9]))
        self.assertFalse(self.near([10,9],[10,6]))
        self.assertTrue(self.near([10,9],[10,10]))

    def test_only_inside_single_step_or_stationary(self):
        self.assertTrue(self.near([9,9],[10,10]))
        self.assertTrue(self.near([10,10],[10,10]))
        self.assertFalse(self.near([9,9],[11,11]))
        self.assertFalse(self.near([9,9],[19,19],radius=16))

    def test_bounds_types_and_dynamic_block_fail_closed(self):
        for cell in ([-1,10],[True,10],[10],[10,20],None):
            self.assertFalse(self.near(cell,[10,10]))
        flags=bytearray(400);flags[10*20+10]=1
        self.assertFalse(self.near([10,9],[10,10],flags=flags))

    def test_npc_long_segment_requires_whole_monotone_score_region_in_range(self):
        self.assertTrue(self.near([2,10],[10,10],radius=16))
        self.assertFalse(self.near([9,19],[19,19],radius=10))
        self.assertFalse(self.near([2,10],[10,10],radius=1))


class MotionProof(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_core_session.CoreSession.asyncSetUp(self)

    async def asyncTearDown(self):
        await test_core_session.CoreSession.asyncTearDown(self)

    async def test_attack_stop_and_old_same_target_ack_do_not_restore_proof(self):
        await self.b.api_post('/api/attack',dict(epoch=1,target='4:27',expected_target=dict(resource=1,entry_generation=1)))
        await self.b.api_post('/api/stop',dict(epoch=1))
        await self.b.authoritative_update(dict(slot=0,cell=[10,10],target=[10,10],budget=5,deadline=0),now())
        self.assertFalse(self.b.motion_proof)
        with self.assertRaises(ValueError):await self.b.api_post('/api/core/pickup',self.obj)
        self.assertFalse(any(p[0]==0x81 for p in self.sent))

    async def test_even_fresh_target_cannot_remove_attack_inflight_ambiguity(self):
        await self.b.api_post('/api/attack',dict(epoch=1,target='4:27',expected_target=dict(resource=1,entry_generation=1)))
        await self.b.api_post('/api/stop',dict(epoch=1))
        await self.b.send_move([[11,10],[10,10],[10,10],[10,10]],epoch=1)
        await self.b.authoritative_update(dict(slot=1,cell=[10,10],target=[11,10],budget=5,deadline=0),now())
        self.assertFalse(self.b.motion_proof,'Pet update cannot prove hero position')
        await self.b.authoritative_update(dict(slot=0,cell=[10,10],target=[11,10],budget=5,deadline=0),now())
        self.assertFalse(self.b.motion_proof)
        with self.assertRaises(ValueError):await self.b.api_post('/api/core/pickup',self.obj)
        self.assertFalse(any(p[0]==0x81 for p in self.sent))
        await self.b.api_post('/api/resync',dict(epoch=1))
        self.assertTrue(self.aborted)
        self.assertFalse(self.b.ready)

    async def test_queued_stop_cannot_bypass_pending_movement(self):
        await self.b.send_move([[12,10],[10,10],[10,10],[10,10]],epoch=1)
        with self.assertRaises(ValueError):await self.b.api_post('/api/stop',dict(epoch=1))
        self.assertEqual(len(self.sent),1)

    async def test_uncertain_movement_send_invalidates_proof_and_resyncs(self):
        async def fail(payload):
            self.sent.append(payload)
            raise OSError('uncertain drain')
        self.b.client.send=fail
        with self.assertRaises(ValueError):await self.b.send_move([[20,20]]*4,epoch=1)
        self.assertFalse(self.b.motion_proof)
        self.assertFalse(self.b.ready)
        self.assertTrue(self.aborted)
        with self.assertRaises(ValueError):await self.b.api_post('/api/core/pickup',self.obj)
        self.assertFalse(any(p[0]==0x81 for p in self.sent))

    async def test_old_motion_send_cannot_write_or_abort_new_world(self):
        for failure in (False,True):
            original=self.b.client
            async def replace(payload):
                self.b.epoch+=1;self.b.client=copy.copy(original)
                self.b.world=copy.deepcopy(self.b.world)
                self.b.world['combat']['target']='new-target'
                self.b.motion_proof=True
                if failure:raise OSError('old drain')
            original.send=replace
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/attack',dict(epoch=self.b.epoch,target='4:27',expected_target=dict(resource=1,entry_generation=1)))
            self.assertTrue(self.b.motion_proof)
            self.assertTrue(self.b.ready)
            self.assertFalse(self.aborted)
            self.assertEqual(self.b.world['combat']['target'],'new-target')
