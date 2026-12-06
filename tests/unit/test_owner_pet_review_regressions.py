"""T139 independent reproductions. Offline synthetic transport; no sockets."""
import _paths
import struct
import unittest

import test_owner_move_session
import test_owner_pet_dispatch


class OwnerPetReviewRegressions(unittest.IsolatedAsyncioTestCase):
    async def test_roster_change_after_write_does_not_leave_unbounded_pending(self):
        fixture = test_owner_move_session.OwnerMoveSessionTests()
        await fixture.asyncSetUp()
        try:
            bridge = fixture.b

            async def write_then_remove(payload, guard):
                self.assertTrue(guard())
                fixture.sent.append(payload)
                # Model a successful write followed by a roster update while
                # drain is awaited; this is not a pre-write guard rejection.
                await bridge.on_packet(b'\x53\x02', 20)

            bridge.client.send_guarded = write_then_remove
            with self.assertRaises(ValueError):
                await fixture.move()
            self.assertEqual(len(fixture.sent), 1)
            self.assertTrue(fixture.aborted, 'same-context written/unknown move must recover')
            self.assertFalse(bridge.ready, 'cannot keep an unbounded pending move online')
            self.assertNotIn(3, bridge.latest)
        finally:
            await fixture.asyncTearDown()

    async def test_owner_state_survives_unrelated_full_roster_projection(self):
        fixture = test_owner_pet_dispatch.OwnerPetDispatchTests()
        await fixture.asyncSetUp()
        try:
            await fixture.enter()
            bridge = fixture.b
            generation = bridge.world['pets']['0:0']['generation']
            actor_id = bridge.world['player']['entity_id']
            body = b'\x6e' + struct.pack('<H', actor_id) + bytes((1, 10, 10)) + bytes(5)
            await bridge.on_packet(body, 200)
            # An unrelated pocket deletion produces the new full owner roster.
            await bridge.on_packet(b'\x91\x02', 201)
            row = bridge.world['pets']['0:0']
            self.assertEqual(row['generation'], generation)
            self.assertEqual(row.get('status'), 1)
            self.assertEqual(row['hp'], 0)
            self.assertEqual(bridge.events[-1]['type'], 'owner_pets')
            self.assertEqual(bridge.events[-1]['pets']['0:0'].get('status'), 1)
            self.assertEqual(bridge.events[-1]['pets']['0:0']['hp'], 0)
            self.assertEqual(fixture.sent, [b'\x69'])
        finally:
            await fixture.asyncTearDown()


if __name__ == '__main__':
    unittest.main()
