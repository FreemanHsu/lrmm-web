"""Own-pet targets retain the existing private identity and locked sender."""
import _paths
import asyncio
import unittest
import client as transport
import test_client_selfheal as fixture
from pet_heal_intent import pet_heal_request

class PetHealClientTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.ClientSelfHealTests.asyncSetUp
    asyncTearDown=fixture.ClientSelfHealTests.asyncTearDown
    open=fixture.ClientSelfHealTests.open
    new_client=fixture.ClientSelfHealTests.new_client
    launch=fixture.ClientSelfHealTests.launch
    heals=fixture.ClientSelfHealTests.heals

    async def test_three_slots_keep_two_clients_private_identity_isolated(self):
        first,one,_,_=await self.launch(uid=b'ONE!',slot=2)
        second,two,_,_=await self.launch(uid=b'TWO!',slot=1)
        for slot in range(3):
            await first.send_pet_heal_guarded(22,slot,lambda:True)
            await second.send_pet_heal_guarded(23,slot,lambda:True)
        self.assertEqual(self.heals(one),[pet_heal_request(22,slot,b'ONE!\x02')for slot in range(3)])
        self.assertEqual(self.heals(two),[pet_heal_request(23,slot,b'TWO!\x01')for slot in range(3)])
        self.assertNotIn('ONE!',repr(self.trace));self.assertNotIn('TWO!',repr(self.trace))

    async def test_actual_write_lock_rechecks_target_guard(self):
        client,zone,_,_=await self.launch();frames=len(zone.writer.frames)
        await zone.lock.acquire();allowed=True
        sending=asyncio.create_task(client.send_pet_heal_guarded(22,1,lambda:allowed))
        await asyncio.wait_for(zone.heal_started.wait(),1);allowed=False;zone.lock.release()
        with self.assertRaises(transport.ProtocolError):await sending
        self.assertEqual(len(zone.writer.frames),frames)
        self.assertEqual(len(self.heals(zone)),1)  # Attempt recorded before the real connection lock; no frame written.

    async def test_unready_invalid_slot_and_closed_have_no_skill_write(self):
        client,zone,_,received=await self.launch(ready=False)
        with self.assertRaises(transport.ProtocolError):await client.send_pet_heal_guarded(22,0,lambda:True)
        zone.incoming.put_nowait(b'\x66');await asyncio.wait_for(received.get(),1)
        for slot in (True,-1,3,1.0,None):
            with self.assertRaises(ValueError):await client.send_pet_heal_guarded(22,slot,lambda:True)
        await client.close()
        with self.assertRaises(transport.ProtocolError):await client.send_pet_heal_guarded(22,0,lambda:True)
        self.assertEqual(self.heals(zone),[])

if __name__=='__main__':unittest.main()
