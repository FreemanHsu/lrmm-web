"""Real fixed25 client sender with synthetic private identity and fake transport."""
import _paths
import asyncio
from types import SimpleNamespace
import unittest
from client import GameClient,ProtocolError
from owner_cleanse_codec import owner_cleanse_request

class OwnerCleanseClientTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        frames=[];client=object.__new__(GameClient)
        async def send(payload,drain,*,guard):
            if not guard():raise RuntimeError('revoked')
            frames.append(bytes(payload))
        zone=SimpleNamespace(send=send)
        client.zone=client._self_heal_zone=zone
        client._closed=False;client._self_heal_identity=bytes.fromhex('7856341202')
        return client,frames

    async def test_all_four_owned_kinds_take_identity_only_from_current_socket(self):
        client,frames=self.make()
        for kind in range(4):
            await client.send_owner_cleanse_guarded(22,kind,lambda:True)
            self.assertEqual(frames[-1],owner_cleanse_request(kind,22,0x12345678,2))
        self.assertEqual(len(frames),4)

    async def test_invalid_kind_entity_or_private_identity_never_reaches_transport(self):
        client,frames=self.make()
        for entity,kind in ((True,3),(1024,3),(22,4),(22,True)):
            with self.assertRaises(ValueError):await client.send_owner_cleanse_guarded(entity,kind,lambda:True)
        for identity in (b'',bytes(4),bytes(6),bytearray(5),bytes.fromhex('7856341203')):
            client._self_heal_identity=identity
            with self.assertRaises(ValueError):await client.send_owner_cleanse_guarded(22,3,lambda:True)
        self.assertFalse(frames)

    async def test_queued_write_rechecks_current_identity_zone_and_owned_guard(self):
        for revoke in ('identity','zone','owned_guard','closed'):
            client,frames=self.make();entered=asyncio.Event();release=asyncio.Event();allowed=True
            async def send(payload,drain,*,guard):
                entered.set();await release.wait()
                if not guard():raise RuntimeError('revoked')
                frames.append(bytes(payload))
            client.zone.send=send
            job=asyncio.create_task(client.send_owner_cleanse_guarded(22,0,lambda:allowed));await entered.wait()
            if revoke=='identity':client._self_heal_identity=bytes(bytearray(client._self_heal_identity))
            elif revoke=='zone':client.zone=SimpleNamespace()
            elif revoke=='closed':client._closed=True
            else:allowed=False
            release.set()
            with self.assertRaises(ProtocolError):await job
            self.assertFalse(frames)

    async def test_transport_error_does_not_expose_payload_or_private_identity(self):
        client,frames=self.make()
        async def send(payload,drain,*,guard):raise RuntimeError(payload.hex())
        client.zone.send=send
        with self.assertRaises(ProtocolError)as caught:await client.send_owner_cleanse_guarded(22,3,lambda:True)
        self.assertEqual(str(caught.exception),'OwnerCleanse send failed')
        self.assertIsNone(caught.exception.__context__);self.assertFalse(frames)
