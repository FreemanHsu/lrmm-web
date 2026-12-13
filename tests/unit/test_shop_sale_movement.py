"""Offline ordinary sale uses the shared in-range reported-motion envelope."""
import _paths
import asyncio
from copy import deepcopy
from types import SimpleNamespace
import unittest

from movement_guard import reported_near
from shop_sale_session import ShopSaleSession
import test_shop_sale_session as fixture


def adapter(cell=(107, 106), target=(104, 106)):
    entity = dict(kind=5, id=16, resource=90, cell=[100, 104])
    return SimpleNamespace(world={'map': '057', 'entities': {'5:16': entity}},
        latest={0: dict(cell=list(cell), target=list(target), position_valid=True)},
        motion_proof=True, motion_attack_tainted=False, flags=bytearray(65536), width=256, height=256)


class SaleMovementBounds(unittest.TestCase):
    def test_unchanged_reported_motion_inside_envelope_and_inclusive_boundary(self):
        for cell, target in [((107, 106), (104, 106)), ((104, 106), (104, 106)),
                             ((116, 104), (116, 103)), ((114, 104), (112, 104))]:
            b = adapter(cell, target)
            before = deepcopy(b.latest)
            self.assertTrue(reported_near(b.latest[0], [100, 104], 16, b.flags, 256, 256))
            self.assertIs(ShopSaleSession._sale_entity(b, '5:16'), b.world['entities']['5:16'])
            self.assertEqual(b.latest, before, 'validation never turns reported C into T')

    def test_outside_or_unsafe_native_envelope_and_malformed_motion_rejected(self):
        cases = [((117, 104), (104, 104)), ((104, 104), (117, 104)),
                 ((84, 104), (116, 104)), ((100, 100), (116, 116)),
                 ((True, 104), (104, 104)), ((-1, 104), (104, 104))]
        for cell, target in cases:
            with self.subTest(cell=cell, target=target), self.assertRaises(ValueError):
                ShopSaleSession._sale_entity(adapter(cell, target), '5:16')
        for endpoint in ('cell', 'target'):
            b = adapter(); b.flags[b.latest[0][endpoint][0] * 256 + b.latest[0][endpoint][1]] = 1
            with self.subTest(blocked=endpoint), self.assertRaises(ValueError):
                ShopSaleSession._sale_entity(b, '5:16')

    def test_existing_proof_identity_and_captured_position_guards_remain(self):
        changes = [lambda b: setattr(b, 'motion_proof', False),
                   lambda b: setattr(b, 'motion_attack_tainted', True),
                   lambda b: b.latest[0].update(position_valid=False),
                   lambda b: b.world.update(map='003'),
                   lambda b: b.world['entities']['5:16'].update(resource=91),
                   lambda b: b.world['entities']['5:16'].update(kind=True),
                   lambda b: b.world['entities']['5:16'].update(id=17)]
        for change in changes:
            b = adapter(); change(b)
            with self.assertRaises(ValueError): ShopSaleSession._sale_entity(b, '5:16')
        b = adapter(); entity = b.world['entities']['5:16']; captured = dict(entity=entity, resource=90, cell=tuple(entity['cell']))
        entity['cell'] = [101, 104]
        with self.assertRaises(ValueError): ShopSaleSession._sale_entity(b, '5:16', captured)
        entity['cell'] = [100, 104]; b.world['entities']['5:16'] = deepcopy(entity)
        with self.assertRaises(ValueError): ShopSaleSession._sale_entity(b, '5:16', captured)


class SaleMovementSession(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.SaleSessionTests.asyncSetUp(self)
        # Synthetic fixture uses the exact frozen C/T/NPC geometry, without
        # copying a live request, economic receipt or internal proof state.
        self.b.width = self.b.height = 256; self.b.flags = bytearray(65536)
        self.b.world['entities']['5:3']['cell'] = [100, 104]
        self.b.latest[0].update(cell=[107, 106], target=[104, 106], position_valid=True)

    async def asyncTearDown(self):
        await fixture.SaleSessionTests.asyncTearDown(self)

    async def test_one_open_and_sale_still_require_actual_dual_evidence_and_dedup(self):
        before = deepcopy(self.b.latest[0])
        await fixture.SaleSessionTests.opened(self)
        self.assertEqual((await self.b.sell_shop_item(self.obj))['status'], 'pending')
        await self.b.on_packet(fixture.delta(3), 104)
        self.assertEqual(self.b.shop_sale_operation_view()['status'], 'pending')
        await self.b.on_packet(fixture.be(1275), 105)
        self.assertEqual(self.b.shop_sale_operation_view()['status'], 'confirmed')
        self.assertEqual((await self.b.sell_shop_item(self.obj))['status'], 'confirmed')
        self.assertEqual(self.sent, [b'\x9b\x03\x01', b'\x9e\x03\x01\x03\x01\x00'])
        self.assertEqual(self.b.latest[0], before)

    async def test_outside_motion_while_waiting_for_write_lock_never_sends(self):
        await fixture.SaleSessionTests.opened(self)
        zone = self.b.client.zone
        await zone.lock.acquire()
        request = asyncio.create_task(self.b.sell_shop_item(self.obj))
        try:
            while self.b.shop_sale_pending is None: await asyncio.sleep(0)
            operation = self.b.shop_sale_pending
            self.b.latest[0]['target'] = [117, 104]
            zone.lock.release()
            self.assertEqual((await request)['status'], 'unconfirmed')
            self.assertFalse(operation['write_started'])
            self.assertEqual(self.sent, [b'\x9b\x03\x01'])
            self.assertTrue(self.b.shop_sale_session['uncertain'])
            with self.assertRaises(ValueError): self.b.check_shop_idle()
        finally:
            if zone.lock.locked(): zone.lock.release()
            if not request.done():
                request.cancel(); await asyncio.gather(request, return_exceptions=True)


if __name__ == '__main__': unittest.main()
