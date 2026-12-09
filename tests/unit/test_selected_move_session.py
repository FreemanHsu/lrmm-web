"""Finite actual dispatcher/guard checks with synthetic records; no network."""
import _paths
import asyncio
import copy
import struct
import unittest
import test_owner_move_session as fixture
from client import ProtocolError
from test_owner_pet_session import packet


class SelectedMoveSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.OwnerMoveSessionTests.asyncSetUp(self)
        self.b.world['player'].update(entity_id=17,hp=100,status=0)
    asyncTearDown = fixture.OwnerMoveSessionTests.asyncTearDown

    def intent(self, slot=0, target=None):
        return dict(epoch=self.b.epoch, actor=dict(slot=slot,
            generation=self.b.latest[slot]['generation'], target=target or [14,14]))

    async def move(self, slot=0, **kw):
        return await self.b.api_post('/api/move-actor',self.intent(slot,**kw))

    async def test_owner73_does_not_send_or_wait_for_pet_movements(self):
        old=copy.deepcopy(self.b.latest)
        await self.move()
        self.assertEqual(self.sent,[bytes.fromhex('73 0e 0e')])
        self.assertEqual(self.b.pending['slots'],[0])
        for slot in (1,3):self.assertEqual(self.b.latest[slot],old[slot])
        await self.b.authoritative_update(dict(slot=0,cell=[10,10],target=[14,14],budget=None,deadline=100),100)
        self.assertIsNone(self.b.pending)
        self.assertEqual(self.b.owner_motion_commands.command['kind'],'move')
        event=next(e for e in reversed(self.b.events)if e['type']=='attack_stopped')
        self.assertEqual(event['actor'],3)

    async def test_sparse_pet74_uses_real_slot_and_only76_can_clear_pending(self):
        before=copy.deepcopy(self.b.latest[0]);self.b.world['combat']['target']='4:27'
        await self.move(3)
        self.assertEqual(self.sent,[bytes.fromhex('74 02 0e 0e')])
        self.assertEqual(self.b.pending['slots'],[3])
        self.assertEqual(self.b.latest[0],before)
        self.assertEqual(self.b.world['combat']['target'],'4:27')
        self.assertEqual(self.b.owner_motion_commands.command['kind'],'pet_move')
        self.assertIsNone(self.b.owner_motion_commands.command['target'])
        event=next(e for e in reversed(self.b.events)if e['type']=='attack_stopped')
        self.assertEqual(event['actor'],2)
        await self.b.authoritative_update(dict(slot=1,cell=[10,10],target=[14,14],budget=5,deadline=100),100)
        self.assertEqual(self.b.pending['slots'],[3])
        await self.b.authoritative_update(dict(slot=3,cell=[10,10],target=[14,14],budget=5,deadline=101),101)
        self.assertIsNone(self.b.pending)
        self.assertIsNone(self.b.owner_motion_commands.command['revision'])

    async def test_unchanged_target_never_waits_for_nonexistent_start_ack(self):
        await self.move(3,target=[10,10])
        self.assertEqual(self.sent,[bytes.fromhex('74 02 0a 0a')])
        self.assertIsNone(self.b.pending)

    async def test_exact_route_rejects_extra_fields_bad_epoch_or_missing_actor(self):
        original=self.intent()
        for obj in (original|dict(targets=[]),original|dict(epoch=True),original|dict(epoch=0),dict(epoch=1),original|dict(actor=None)):
            with self.subTest(obj=obj), self.assertRaises(ValueError):await self.b.api_post('/api/move-actor',obj)
        self.assertEqual(self.sent,[]);self.assertIsNone(self.b.pending)

    async def test_current_generation_required_for_owner_and_pet(self):
        for slot in (0,3):
            obj=self.intent(slot);obj['actor']['generation']+=1
            with self.assertRaises(ValueError):await self.b.api_post('/api/move-actor',obj)
        self.assertEqual(self.sent,[])

    async def test_legacy72_still_rejects_partial_actor_list(self):
        with self.assertRaises(ValueError):await self.b.api_post('/api/move',dict(epoch=1,actors=[self.intent(3)['actor']]))
        self.assertEqual(self.sent,[])

    async def test_pending_previous_move_blocks_another_member(self):
        await self.move(3)
        with self.assertRaises(ValueError):await self.move(0)
        self.assertEqual(len(self.sent),1)

    async def test_pet_removed_while_waiting_for_write_is_never_sent(self):
        async def guarded(payload,guard):
            await self.b.on_packet(bytes.fromhex('53 02'),20)
            if not guard():raise ProtocolError('synthetic stale selected pet')
            self.sent.append(payload)
        self.b.client.send_guarded=guarded
        with self.assertRaises(ValueError):await self.move(3)
        self.assertEqual(self.sent,[]);self.assertTrue(self.aborted)

    async def test_epoch_changed_at_write_is_never_sent(self):
        async def guarded(payload,guard):
            self.b.epoch+=1
            if not guard():raise ProtocolError('synthetic old epoch')
            self.sent.append(payload)
        self.b.client.send_guarded=guarded
        with self.assertRaises(ValueError):await self.move()
        self.assertEqual(self.sent,[])

    async def test_new_intent_supersedes_selected_move_before_write(self):
        async def guarded(payload,guard):
            self.b.reserve_owner_motion('stop')
            if not guard():raise ProtocolError('synthetic superseded move')
            self.sent.append(payload)
        self.b.client.send_guarded=guarded
        with self.assertRaises(ValueError):await self.move(3)
        self.assertEqual(self.sent,[])

    async def test_write_then_context_change_enters_recovery(self):
        async def guarded(payload,guard):
            self.assertTrue(guard());self.sent.append(payload)
            await self.b.on_packet(bytes.fromhex('53 02'),20)
        self.b.client.send_guarded=guarded
        with self.assertRaises(ValueError):await self.move(3)
        self.assertEqual(self.sent,[bytes.fromhex('74 02 0e 0e')]);self.assertTrue(self.aborted)
        self.assertEqual(self.b.phase,'reconnecting')

    async def test_return_to_reported_current_while_moving_is_refused(self):
        for slot in (0,3):
            self.b.latest[slot].update(cell=[10,10],target=[12,12])
            with self.assertRaises(ValueError):await self.move(slot,target=[10,10])
        self.assertEqual(self.sent,[]);self.assertIsNone(self.b.pending)

    async def test_dead_owner_or_selected_pet_is_refused(self):
        for slot in (0,3):
            self.b.world['player'].update(hp=0,status=1)
            with self.assertRaises(ValueError):await self.move(slot)
        self.b.world['player'].update(hp=100,status=0)
        self.b.world['pets']['0:2']['hp']=0
        with self.assertRaises(ValueError):await self.move(3)
        self.assertEqual(self.sent,[]);self.assertIsNone(self.b.pending)

    async def test_owner_death_at_actual_write_refuses_selected_movement(self):
        async def guarded(payload,guard):
            await self.b.on_packet(struct.pack('<BHB2BIx',0x6e,3<<13|17,1,10,10,0),20)
            if not guard():raise ProtocolError('authoritative death before write')
            self.sent.append(payload)
        self.b.client.send_guarded=guarded
        with self.assertRaises(ValueError):await self.move(0)
        self.assertEqual(self.sent,[])

    async def test_target_becomes_ambiguous_while_queued_is_refused(self):
        async def guarded(payload,guard):
            self.b.latest[3].update(cell=[14,14],target=[15,15])
            if not guard():raise ProtocolError('ambiguous current point before write')
            self.sent.append(payload)
        self.b.client.send_guarded=guarded
        with self.assertRaises(ValueError):await self.move(3)
        self.assertEqual(self.sent,[])

    async def test_selected_pet_uses_pet_collision_channel(self):
        flags=bytearray(self.b.flags);flags[14*self.b.height+14]=2;self.b.flags=bytes(flags)
        with self.assertRaises(ValueError):await self.move(3)
        self.assertEqual(self.sent,[])
        await self.move(0)
        self.assertEqual(self.sent,[bytes.fromhex('73 0e 0e')])

if __name__=='__main__':unittest.main()
