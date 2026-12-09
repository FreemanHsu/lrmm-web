"""T1079 real private sender and standalone self-target dispatch, offline only."""
import _paths
import asyncio
from copy import deepcopy
from types import MethodType
import unittest

from client import GameClient, Connection, ProtocolError
from protocol import crypt
from test_guarded_transport import MemoryWriter
from test_owner_pet_session import delta
import test_pet_positive_integration as owner_fixture
from test_pet_positive_session import alarm, effect


class PetPositiveSelfClientTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        c = GameClient(None, None, lambda *args: None)
        z = Connection(None, MemoryWriter(), 0, 'zone', c.trace)
        c.zone = c._self_heal_zone = z
        c._self_heal_identity = b'FAKE!'
        return c, z

    async def test_each_slot_is_its_own_target_under_the_real_lock(self):
        for slot in range(3):
            c, z = self.make()
            calls = []
            def started():
                self.assertTrue(z.lock.locked())
                self.assertFalse(z.writer.frames)
                calls.append(True)
            await z.lock.acquire()
            task = asyncio.create_task(c.send_pet_positive_self(
                22, slot, guard=lambda: True, on_write_started=started))
            await asyncio.sleep(0)
            self.assertFalse(calls)
            z.lock.release()
            await task
            self.assertEqual(calls, [True])
            wire, = z.writer.frames
            self.assertEqual(crypt(wire[3:], wire[2], z.mix)[4:],
                             bytes([0x98, slot, 18, slot, 22, 0]) + b'FAKE!')

    async def test_queued_identity_connection_or_policy_revocation_never_writes(self):
        for revoke in ('identity', 'zone', 'closed', 'policy'):
            c, z = self.make()
            calls, allowed = [], True
            await z.lock.acquire()
            task = asyncio.create_task(c.send_pet_positive_self(
                22, 0, guard=lambda: allowed, on_write_started=lambda: calls.append(True)))
            await asyncio.sleep(0)
            if revoke == 'identity':
                c._self_heal_identity = bytes(bytearray(b'FAKE!'))
            elif revoke == 'zone':
                c.zone = None
            elif revoke == 'closed':
                c._closed = True
            else:
                allowed = False
            z.lock.release()
            with self.assertRaises(ProtocolError):
                await task
            self.assertFalse(calls)
            self.assertFalse(z.writer.frames)
            self.assertIsNone(z.chain)

    async def test_callback_errors_hide_private_bytes_and_send_nothing(self):
        c, z = self.make()
        def fail():
            raise ValueError('FAKE!')
        with self.assertRaises(ProtocolError) as caught:
            await c.send_pet_positive_self(22, 0, guard=lambda: True, on_write_started=fail)
        self.assertEqual(str(caught.exception), 'Pet-positive-self send failed')
        self.assertIsNone(caught.exception.__context__)
        self.assertFalse(z.writer.frames)

    async def test_invalid_slot_or_owner_is_not_truncated(self):
        for entity, slot in ((1024, 0), (22, 3), (True, 0), (22, True)):
            c, z = self.make()
            calls = []
            with self.assertRaises(ValueError):
                await c.send_pet_positive_self(entity, slot, guard=lambda: True,
                                              on_write_started=lambda: calls.append(True))
            self.assertFalse(calls)
            self.assertFalse(z.writer.frames)


class PetPositiveSelfIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await owner_fixture.PetPositiveIntegrationTests.asyncSetUp(self)
        self.b.client.send_pet_positive_self = MethodType(GameClient.send_pet_positive_self, self.b.client)
        self.obj['target'].update(kind=0, generation=self.obj['caster']['generation'])
        self.obj['request_id'] = 'production-positive18-self'

    asyncTearDown = owner_fixture.PetPositiveIntegrationTests.asyncTearDown
    use = owner_fixture.PetPositiveIntegrationTests.use
    result = owner_fixture.PetPositiveIntegrationTests.result

    async def test_public_dispatch_two_proofs_no_invented_effect_and_no_replay(self):
        owner = deepcopy(self.b.world['player'])
        effects = deepcopy(self.b.world['skill_effects'])
        r = await self.use()
        self.assertEqual((r['kind'], r['status']), ('pet_positive_self', 'pending'))
        for gate in (self.b.check_skill_idle, self.b.check_shop_idle, self.b.check_storage_shared_idle):
            with self.assertRaises(ValueError):
                gate()
        await self.b.on_packet(alarm(owner=self.obj['target']['id'], kind=0), 120)
        self.assertEqual(self.result()['status'], 'pending')
        await self.b.on_packet(delta(active=0, index=11, value=self.mp - 16), 121)
        self.assertEqual(self.result()['status'], 'result_observed')
        self.assertFalse(self.result()['effect_observed'])
        self.assertEqual(self.b.world['player'], owner)
        self.assertEqual(self.b.world['skill_effects'], effects)
        self.assertEqual((await self.use())['status'], 'result_observed')
        self.assertEqual(len(self.frames), 1)
        wrong = deepcopy(self.obj)
        wrong['target'] = dict(kind=3, id=self.obj['target']['id'],
                               entry_generation=self.obj['target']['entry_generation'])
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/skill/pet-positive', wrong)
        self.assertEqual(len(self.frames), 1)

    async def test_owner_effect_does_not_gate_or_complete_a_self_target(self):
        await self.b.on_packet(effect(owner=self.obj['target']['id']), 120)
        await self.use()
        await self.b.on_packet(delta(active=0, index=11, value=self.mp - 16), 121)
        await self.b.on_packet(alarm(owner=self.obj['target']['id'], kind=3), 122)
        self.assertEqual(self.result()['status'], 'pending')
        await self.b.on_packet(alarm(owner=self.obj['target']['id'], kind=0), 123)
        self.assertEqual(self.result()['status'], 'result_observed')
        self.assertFalse(self.result()['effect_observed'])

    async def test_foreign_pet_or_generation_cannot_reach_private_sender(self):
        for key, value in (('kind', 1), ('generation', self.obj['caster']['generation'] + 1),
                           ('generation', True)):
            obj = deepcopy(self.obj)
            obj['target'][key] = value
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/skill/pet-positive', obj)
        self.assertFalse(self.frames)
