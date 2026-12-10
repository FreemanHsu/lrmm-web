"""T1247: real dispatcher and shared writer, synthetic only; no server I/O."""
import _paths
import asyncio
import copy
import unittest

import test_synergy_upgrade_session as old
from client import ProtocolError


class BlessedSynergySessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await old.SynergyUpgradeSessionTests.asyncSetUp(self)
        self.material['item'] = 1027
        self.target['item'] = 9003
        self.obj.update(expected_material=copy.deepcopy(self.material),
                        expected_target=copy.deepcopy(self.target))
        self.b.world['inventory']['pocket'].update({
            '18': copy.deepcopy(self.material), '19': copy.deepcopy(self.target)})

    asyncTearDown = old.SynergyUpgradeSessionTests.asyncTearDown
    fresh = old.SynergyUpgradeSessionTests.fresh
    update = old.SynergyUpgradeSessionTests.update
    result = old.SynergyUpgradeSessionTests.result
    receipt = old.SynergyUpgradeSessionTests.receipt
    use = old.SynergyUpgradeSessionTests.use
    change_context = old.SynergyUpgradeSessionTests.change_context

    async def test_snapshot_keeps_old_capability_and_adds_both_profiles(self):
        state = self.b.state()
        single = state['synergy_upgrade_capability']
        profiles = state['synergy_upgrade_capabilities']['profiles']
        self.assertEqual(single, dict(profile_id='ordinary-synergy-upgrade-1018-v1',
            material_item=1018, target_items=[9004], quantity=1, min_level=1,
            max_level=24, random=True))
        self.assertEqual(profiles, [single, dict(profile_id='blessed-synergy-upgrade-1027-v1',
            material_item=1027, target_items=[9003], quantity=1, min_level=1,
            max_level=24, random=False)])
        profiles[1]['target_items'].append(9004)
        self.assertEqual(self.b.state()['synergy_upgrade_capabilities']['profiles'][1]['target_items'], [9003])

    async def test_fixed_success_requires_all_three_receipts_and_duplicate_id_is_one_write(self):
        before = copy.deepcopy(self.b.world['inventory'])
        self.assertEqual((await self.use())['profile_id'], 'blessed-synergy-upgrade-1027-v1')
        self.assertEqual(self.b.world['inventory'], before)
        await self.use()
        for kind in ('result', 'material'):
            await self.receipt(kind)
            self.assertEqual(self.result()['status'], 'pending')
        await self.receipt('target')
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['expected_after']['target']['synergy_level'], 25)
        self.assertEqual((await self.use())['status'], 'confirmed')
        self.assertEqual(self.sent, [bytes.fromhex('c3001312')])

    async def test_cross_profiles_client_profile_and_malformed_source_are_zero_write(self):
        for patch in ({'profile_id': 'blessed-synergy-upgrade-1027-v1'},
                      {'expected_material': None},
                      {'expected_material': dict(self.material, item=True)},
                      {'expected_material': dict(self.material, item=1018)},
                      {'expected_target': dict(self.target, item=9004)},
                      {'expected_target': dict(self.target, synergy_level=25)}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                await self.use(dict(self.obj, **patch))
        self.assertFalse(self.sent)

    async def test_random_downgrade_is_sticky_conflict_never_completed_by_late_updates(self):
        await self.use()
        operation = self.b.inventory_intent
        await self.receipt('result', 2)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.result()['observed']['result'], dict(result=2, target_slot=19))
        self.assertIsNone(self.result()['expected_after']['target'])
        self.assertTrue(self.aborted)
        original = copy.deepcopy(operation.public())
        history = copy.deepcopy(self.b._inventory_previous)
        await self.receipt('material'); await self.receipt('target', 2)
        self.assertEqual(operation.public(), original)
        self.assertEqual(self.b._inventory_previous, history)
        self.assertEqual(len(self.sent), 1)

    async def test_clean_refusals_preserve_inventory(self):
        for code in (5, 6):
            await self.fresh()
            before = copy.deepcopy(self.b.world['inventory'])
            await self.use(); await self.receipt('result', code)
            self.assertEqual(self.result()['status'], 'rejected')
            self.assertEqual(self.b.world['inventory'], before)
            self.assertFalse(self.aborted)

    async def test_profile_switch_cannot_reuse_pending_id_or_bypass_shared_lock(self):
        await self.use()
        alternative = dict(self.obj, expected_material=dict(self.material, item=1018),
                           expected_target=dict(self.target, item=9004))
        with self.assertRaises(ValueError):
            await self.use(alternative)
        with self.assertRaises(ValueError):
            await self.use(dict(alternative, request_id='other-profile'))
        self.assertEqual(len(self.sent), 1)

    async def test_writer_rechecks_new_material_target_and_owner(self):
        for change in ('material', 'target', 'entry', 'zone'):
            await self.fresh()
            entered, release = asyncio.Event(), asyncio.Event()
            async def send(payload, guard):
                entered.set(); await release.wait()
                if not guard(): raise ProtocolError('guard rejected')
                self.sent.append(payload)
            self.b.client.send_guarded = send
            task = asyncio.create_task(self.use())
            await asyncio.wait_for(entered.wait(), 1)
            if change == 'material': self.b.world['inventory']['pocket']['18']['item'] = 1018
            elif change == 'target': self.b.world['inventory']['pocket']['19']['item'] = 9004
            else: self.change_context(change)
            release.set()
            if change in ('entry', 'zone'):
                with self.assertRaises(ValueError): await task
            else: self.assertEqual((await task)['status'], 'unconfirmed')
            self.assertFalse(self.sent)

    async def test_new_snapshot_cannot_backfill_fixed_success(self):
        await self.use(); await self.receipt('result'); await self.receipt('material')
        self.b.world['initial_sections'] = {}
        records = [dict(self.material, count=1), dict(self.target, synergy_level=25)]
        packet = b'\x68\x02' + b''.join(bytes([r['slot']]) + self.update(r['slot'], r)[3:]
                                          for r in records) + b'\x00'
        await self.b.on_packet(packet, 103)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(self.b._inventory_previous[1]['operation']['profile_id'],
                         'blessed-synergy-upgrade-1027-v1')
        self.assertEqual(len(self.sent), 1)


if __name__ == '__main__': unittest.main()
