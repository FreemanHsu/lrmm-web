"""Real shared writer/dispatcher with synthetic packets; never a live sample."""
import _paths
import asyncio
import copy
import json
import unittest
import test_equipment_enchant_session as old
from client import ProtocolError


class SynergyUpgradeSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await old.EquipmentEnchantSessionTests.asyncSetUp(self)
        self.b.latest[0]['position_valid'] = True
        self.material.update(item=1018, count=2)
        self.target.update(item=9004, option=8, option_level=10, synergy=194, synergy_level=24)
        self.obj.update(request_id='synergy-test', expected_material=copy.deepcopy(self.material), expected_target=copy.deepcopy(self.target))
        self.b.world['inventory']['pocket'] = {'18': copy.deepcopy(self.material), '19': copy.deepcopy(self.target),
            '2': dict(self.item, slot=2, item=8593, count=93)}

    asyncTearDown = old.EquipmentEnchantSessionTests.asyncTearDown
    fresh = old.EquipmentEnchantSessionTests.fresh
    update = old.EquipmentEnchantSessionTests.update
    result = old.EquipmentEnchantSessionTests.result
    change_context = old.EquipmentEnchantSessionTests.change_context

    async def use(self, obj=None):
        return await self.b.api_post('/api/inventory/synergy-upgrade', self.obj if obj is None else obj)

    async def receipt(self, kind, result=0):
        if kind == 'result':
            packet = bytes((0xc4, result, 2, 19))
        elif kind == 'material':
            after = dict(self.material, count=self.material['count'] - 1)
            packet = self.update(18, after if after['count'] else None)
        else:
            packet = self.update(19, dict(self.target, synergy_level=24 + (1 if result == 0 else -1)))
        await self.b.on_packet(packet, 100)

    async def test_real_writer_success_and_random_downgrade_three_receipts(self):
        for outcome in (0, 2):
            await self.fresh()
            before = copy.deepcopy(self.b.world['inventory'])
            self.assertEqual((await self.use())['status'], 'pending')
            self.assertEqual(self.b.world['inventory'], before)
            self.assertEqual((await self.use())['status'], 'pending')
            for i, kind in enumerate(('result', 'material', 'target')):
                await self.receipt(kind, outcome)
                self.assertEqual(self.result()['status'], 'confirmed' if i == 2 else 'pending')
            self.assertEqual(self.result()['expected_after']['target']['synergy_level'], 25 if outcome == 0 else 23)
            self.assertIsNone(self.b.inventory_intent)
            self.assertEqual((await self.use())['status'], 'confirmed')
            self.assertEqual(self.sent, [bytes.fromhex('c3001312')])

    async def test_last_material_and_refusal(self):
        self.material['count'] = 1
        self.obj['expected_material'] = copy.deepcopy(self.material)
        self.b.world['inventory']['pocket']['18'] = copy.deepcopy(self.material)
        await self.use()
        for kind in ('result', 'material', 'target'):
            await self.receipt(kind)
        self.assertIsNone(self.result()['expected_after']['material'])
        for code in (5, 6):
            await self.fresh()
            before = copy.deepcopy(self.b.world['inventory'])
            await self.use();await self.receipt('result', code)
            self.assertEqual(self.result()['status'], 'rejected')
            self.assertEqual(self.b.world['inventory'], before)
            self.assertFalse(self.aborted)

    async def test_wrong_order_missing_consumption_and_unrelated_change(self):
        for path in (('material',), ('target',), ('result', 'target')):
            await self.fresh();await self.use()
            for kind in path:await self.receipt(kind)
            self.assertEqual(self.result()['status'], 'conflict')
            self.assertTrue(self.aborted)
            self.assertEqual(len(self.sent), 1)
        await self.fresh();await self.use();await self.receipt('result')
        item = dict(self.b.world['inventory']['pocket']['2'], count=92)
        await self.b.on_packet(self.update(2, item), 101)
        self.assertEqual(self.result()['status'], 'conflict')

    async def test_strict_api_identity_and_shared_inventory_lock(self):
        for patch in ({'epoch': True}, {'material_slot': True}, {'quantity': 1},
                      {'expected_material': dict(self.material, count=True)},
                      {'expected_target': dict(self.target, synergy_level=0)},
                      {'expected_target': dict(self.target, count=2)},
                      {'expected_target': dict(self.target, option=9)}, {'request_id':'bad id'}):
            with self.assertRaises(ValueError):await self.use(dict(self.obj, **patch))
        self.assertFalse(self.sent)
        await self.use()
        with self.assertRaises(ValueError):await self.use(dict(self.obj, request_id='another'))
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/inventory/move', dict(epoch=1, request_id='move', source_slot=2, target_slot=79, expected=self.b.world['inventory']['pocket']['2']))
        self.assertEqual(len(self.sent), 1)

    async def test_request_lock_and_actual_writer_revalidate(self):
        await self.b.request_lock.acquire()
        task = asyncio.create_task(self.use());await asyncio.sleep(0)
        self.b.epoch += 1;self.b.request_lock.release()
        with self.assertRaises(ValueError):await task
        self.assertFalse(self.sent)
        for change in ('material', 'other', 'death', 'moving', 'walking_after_ack', 'shop', 'owner', 'entity', 'name', 'entry', 'epoch', 'client', 'zone', 'world'):
            await self.fresh()
            entered, release = asyncio.Event(), asyncio.Event()
            async def send(payload, guard):
                entered.set();await release.wait()
                if not guard():raise ProtocolError('guard rejected')
                self.sent.append(payload)
            self.b.client.send_guarded = send
            task = asyncio.create_task(self.use());await asyncio.wait_for(entered.wait(), 1)
            if change == 'material':self.b.world['inventory']['pocket']['18']['count'] += 1
            elif change == 'other':self.b.world['inventory']['pocket']['2']['count'] += 1
            elif change == 'death':self.b.world['player']['hp'] = 0
            elif change == 'moving':self.b.pending = {'unrelated': True}
            elif change == 'walking_after_ack':self.b.latest[0]['target'] = [11, 10]
            elif change == 'shop':self.b.shop_session.uncertain = True
            else:self.change_context(change)
            release.set()
            if change in ('owner', 'entity', 'name', 'entry', 'epoch', 'client', 'zone', 'world'):
                with self.assertRaises(ValueError):await task
            else:self.assertEqual((await task)['status'], 'unconfirmed')
            self.assertFalse(self.sent)

    async def test_kind_routing_malformed_and_old_epoch_cannot_supply_result(self):
        for packet in (b'\xc4', bytes.fromhex('c4010013'), bytes.fromhex('c4010213'), bytes.fromhex('c4000250')):
            await self.fresh();await self.use()
            await self.b.on_packet(packet, 101)
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertTrue(self.aborted)
        for change in ('owner', 'entry', 'world'):
            await self.fresh();await self.use()
            operation = self.b.inventory_intent;before = operation.public()
            self.change_context(change)
            await self.receipt('result');await self.receipt('material');await self.b.on_packet(b'\xc4', 102)
            self.assertEqual(operation.public(), before)
            self.assertFalse(self.aborted)

    async def test_late_cross_kind_preserves_conflict(self):
        await self.use();await self.receipt('material')
        self.assertEqual(self.result()['status'], 'conflict')
        before = copy.deepcopy(self.result());history = copy.deepcopy(self.b._inventory_previous)
        await self.b.on_packet(bytes.fromhex('c4010013'), 101)
        self.assertEqual(self.result(), before)
        self.assertEqual(self.b._inventory_previous, history)

    async def test_rx_floor_and_full_snapshot_never_backfill(self):
        await self.use();operation = self.b.inventory_intent
        self.b.skill_rx_seq = operation._gateway_rx_floor
        self.b.observe_synergy_result(dict(result=0, target_slot=19))
        self.assertIsNone(operation.public()['observed']['result'])
        await self.receipt('result');await self.receipt('material')
        self.b.world['initial_sections'] = {}
        records = [dict(self.material, count=1), dict(self.target, synergy_level=25)]
        packet = b'\x68\x02'+b''.join(bytes([r['slot']])+self.update(r['slot'], r)[3:] for r in records)+b'\x00'
        await self.b.on_packet(packet, 103)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        history = copy.deepcopy(self.b._inventory_previous)
        self.assertEqual(history[1]['operation']['kind'], 'synergy_upgrade_item')
        self.b.epoch += 1;self.b.inventory_intent = None;self.b.inventory_requests = {}
        self.b.client.characters = []
        entry = next(bytes.fromhex(p['data']) for p in json.loads((_paths.ROOT/'tests/fixtures/entry-packets.json').read_text()) if p['data'].startswith('66'))
        await self.b.on_packet(entry, 200)
        self.assertEqual(self.b.world['inventory_previous'], history[1])
        self.assertEqual(len(self.sent), 1)


if __name__ == '__main__':unittest.main()
