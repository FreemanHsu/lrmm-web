"""Fixed monster send reuses zone/write guards without exposing identity."""
import _paths
import asyncio
import unittest
import client as transport
import test_client_selfheal as fixture
from skill_cast import monster_stun_request

class MonsterStunClientTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.ClientSelfHealTests.asyncSetUp
    asyncTearDown=fixture.ClientSelfHealTests.asyncTearDown
    open=fixture.ClientSelfHealTests.open
    new_client=fixture.ClientSelfHealTests.new_client
    launch=fixture.ClientSelfHealTests.launch
    heals=fixture.ClientSelfHealTests.heals

    async def test_zero_target_identity_for_two_private_clients(self):
        first,one,_,_=await self.launch(uid=b'ONE!',slot=2)
        second,two,_,_=await self.launch(uid=b'TWO!',slot=1)
        await first.send_monster_stun_guarded(0,lambda:True)
        await second.send_monster_stun_guarded(1023,lambda:True)
        self.assertEqual(self.heals(one),[monster_stun_request(0)])
        self.assertEqual(self.heals(two),[monster_stun_request(1023)])
        self.assertEqual(self.heals(one)[0][-5:],bytes(5))
        self.assertNotIn('ONE!',repr(self.trace));self.assertNotIn('TWO!',repr(self.trace))

    async def test_real_write_lock_rechecks_guard(self):
        client,zone,_,_=await self.launch();frames=len(zone.writer.frames)
        await zone.lock.acquire();allowed=True
        sending=asyncio.create_task(client.send_monster_stun_guarded(22,lambda:allowed))
        await asyncio.wait_for(zone.heal_started.wait(),1);allowed=False;zone.lock.release()
        with self.assertRaises(transport.ProtocolError):await sending
        self.assertEqual(len(zone.writer.frames),frames)

    async def test_unready_bad_target_and_closed_never_write(self):
        client,zone,_,received=await self.launch(ready=False)
        with self.assertRaises(transport.ProtocolError):await client.send_monster_stun_guarded(22,lambda:True)
        zone.incoming.put_nowait(b'\x66');await asyncio.wait_for(received.get(),1)
        for target in (True,-1,1024,1.0,None):
            with self.assertRaises(ValueError):await client.send_monster_stun_guarded(target,lambda:True)
        await client.close()
        with self.assertRaises(transport.ProtocolError):await client.send_monster_stun_guarded(22,lambda:True)
        self.assertEqual(self.heals(zone),[])
if __name__=='__main__':unittest.main()
