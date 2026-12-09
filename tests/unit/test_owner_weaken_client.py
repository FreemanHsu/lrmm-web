"""Fixed skill9 codec and actual GameClient write guard; synthetic local transport."""
import _paths
import asyncio
import unittest
import client as transport
from skill_cast import owner_weaken_request
import test_client_selfheal as fixture


class OwnerWeakenClientTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixture.ClientSelfHealTests.asyncSetUp
    asyncTearDown = fixture.ClientSelfHealTests.asyncTearDown
    open = fixture.ClientSelfHealTests.open
    new_client = fixture.ClientSelfHealTests.new_client
    launch = fixture.ClientSelfHealTests.launch
    heals = fixture.ClientSelfHealTests.heals

    async def test_fixed_boundary_payloads_and_no_private_tail(self):
        first, one, _, _ = await self.launch(uid=b'ONE!', slot=2)
        second, two, _, _ = await self.launch(uid=b'TWO!', slot=1)
        await first.send_owner_weaken_guarded(0, lambda: True)
        await second.send_owner_weaken_guarded(1023, lambda: True)
        self.assertEqual(self.heals(one), [bytes.fromhex('9803090400000000000000')])
        self.assertEqual(self.heals(two), [bytes.fromhex('98030904ff030000000000')])
        self.assertNotIn('ONE!', repr(self.trace)); self.assertNotIn('TWO!', repr(self.trace))
        for value in (True, -1, 1024, 1.0, None, '27'):
            with self.assertRaises(ValueError): owner_weaken_request(value)

    async def test_write_lock_rechecks_guard_without_write(self):
        client, zone, _, _ = await self.launch()
        frames = len(zone.writer.frames)
        await zone.lock.acquire(); allowed = True
        sending = asyncio.create_task(client.send_owner_weaken_guarded(27, lambda: allowed))
        await asyncio.wait_for(zone.heal_started.wait(), 1)
        allowed = False; zone.lock.release()
        with self.assertRaises(transport.ProtocolError): await sending
        self.assertEqual(len(zone.writer.frames), frames)

    async def test_unready_and_closed_never_send(self):
        client, zone, _, received = await self.launch(ready=False)
        with self.assertRaises(transport.ProtocolError):
            await client.send_owner_weaken_guarded(27, lambda: True)
        zone.incoming.put_nowait(b'\x66'); await asyncio.wait_for(received.get(), 1)
        for value in (True, -1, 1024):
            with self.assertRaises(ValueError): await client.send_owner_weaken_guarded(value, lambda: True)
        await client.close()
        with self.assertRaises(transport.ProtocolError):
            await client.send_owner_weaken_guarded(27, lambda: True)
        self.assertEqual(self.heals(zone), [])


if __name__ == '__main__': unittest.main()
