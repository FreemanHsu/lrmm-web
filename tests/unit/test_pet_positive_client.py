"""Fixed pet18 sender at the real Connection lock; synthetic identity only."""
import _paths
import asyncio
import unittest
from client import GameClient,Connection,ProtocolError
from protocol import crypt
from test_guarded_transport import MemoryWriter
from pet_positive_skill import pet_positive_request

class PetPositiveClientTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        c=GameClient(None,None,lambda *a:None)
        z=Connection(None,MemoryWriter(),0,'zone',c.trace)
        c.zone=c._self_heal_zone=z;c._self_heal_identity=b'FAKE!'
        return c,z

    async def test_fixed_payload_and_callback_are_under_real_write_lock(self):
        c,z=self.make();calls=[]
        def started():
            self.assertTrue(z.lock.locked());self.assertFalse(z.writer.frames);calls.append('write')
        await z.lock.acquire()
        t=asyncio.create_task(c.send_pet_positive(22,1,guard=lambda:True,on_write_started=started))
        await asyncio.sleep(0);self.assertFalse(calls);self.assertFalse(z.writer.frames)
        z.lock.release();await t
        self.assertEqual(calls,['write']);self.assertEqual(len(z.writer.frames),1)
        wire=z.writer.frames[0]
        self.assertEqual(crypt(wire[3:],wire[2],z.mix)[4:],pet_positive_request(1,22,b'FAKE!'))

    async def test_queued_revocation_never_calls_write_callback(self):
        for revoke in ('identity','zone','closed','policy'):
            c,z=self.make();calls=[];allowed=True
            await z.lock.acquire()
            t=asyncio.create_task(c.send_pet_positive(22,0,guard=lambda:allowed,on_write_started=lambda:calls.append(True)))
            await asyncio.sleep(0)
            if revoke=='identity':c._self_heal_identity=bytes(bytearray(b'FAKE!'))
            elif revoke=='zone':c.zone=None
            elif revoke=='closed':c._closed=True
            else:allowed=False
            z.lock.release()
            with self.assertRaises(ProtocolError):await t
            self.assertFalse(calls);self.assertFalse(z.writer.frames);self.assertIsNone(z.chain)

    async def test_callback_failure_is_private_and_does_not_frame_or_write(self):
        c,z=self.make()
        def fail():raise ValueError('FAKE!')
        with self.assertRaises(ProtocolError) as caught:
            await c.send_pet_positive(22,0,guard=lambda:True,on_write_started=fail)
        self.assertEqual(str(caught.exception),'Pet-positive send failed');self.assertIsNone(caught.exception.__context__)
        self.assertFalse(z.writer.frames);self.assertIsNone(z.chain)

    async def test_invalid_fixed_identity_never_calls_callback(self):
        for entity,slot in ((1024,0),(22,3),(True,0),(22,True)):
            c,z=self.make();calls=[]
            with self.assertRaises(ValueError):await c.send_pet_positive(entity,slot,guard=lambda:True,on_write_started=lambda:calls.append(True))
            self.assertFalse(calls);self.assertFalse(z.writer.frames)
