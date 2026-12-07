"""T101 synthetic boundary tests: real Probe/StandaloneBridge, zero network/main."""
import _paths
import asyncio
import copy
import importlib.util
import json
from pathlib import Path
import socket
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import bridge
import standalone
from shop_catalog_session import ShopCatalogSession

SPEC = importlib.util.spec_from_file_location(
    'shop_purchase_recovery_probe', _paths.ROOT / 'tests/browser/test_shop_purchase_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


def item(slot, resource=806):
    return dict(slot=slot, item=resource, count=1, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def world():
    return {'map': '111', 'player': {'hp': 1000, 'max_hp': 1000, 'status': 0,
                                    'gold': probe.GOLD_BEFORE, 'cell': [10, 10]},
            'pets': {f'1:{i}': dict(storage=1, slot=i, resource=400+i, name='synthetic',
                                    budget=5, sex=0, variant=0, record91=0, stats=[0]*14)
                     for i in range(8)},
            'inventory': {'pocket': {str(i): item(i, 806 if i == 19 else 100+i) for i in range(20)},
                          'equipment': {str(i): item(i, 200+i) for i in range(11)}},
            'entities': {'5:7': dict(key='5:7', kind=5, id=7, resource=66, cell=[11, 11])},
            'combat': {'target': None}, 'pickup_pending': {}, 'initial_sections': {},
            'pets_snapshot_complete': True, 'skills_snapshot_complete': True,
            'shop_operation': None}


def packed_item(row):
    return struct.pack('<HHBBIBB', *(row[k] for k in
                       ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))


def full68(inventory):
    wire = b'\x68'
    for kind in ('pocket', 'equipment'):
        rows = inventory[kind]
        wire += bytes([len(rows)]) + b''.join(bytes([v['slot']])+packed_item(v) for v in rows.values())
    return wire


class FakeClient:
    def __init__(self, owner):
        self.owner = owner
        self.aborts = self.closes = 0
        self.sends = []
        self.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=self.abort)))

    def abort(self):
        self.aborts += 1

    async def send_guarded(self, payload, guard):
        from client import ProtocolError
        if not guard():raise ProtocolError('Stale synthetic send')
        await self.send(payload)

    async def send(self, payload):
        self.sends.append(payload)
        self.owner.trace('send', 'zone', payload[0], len(payload))

    async def close(self):
        self.closes += 1


class RecoveryProbeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name).resolve()
        for module in (bridge, standalone):
            runtime = patch.object(module, 'RUNTIME', self.output)
            runtime.start()
            self.addCleanup(runtime.stop)
        network = patch.object(socket, 'socket', side_effect=AssertionError('Network forbidden'))
        network.start()
        self.addCleanup(network.stop)
        self.timers = []
        self.b = await self.make_probe()
        self.intent = {'epoch': 7, 'request_id': 'synthetic-once', 'npc_key': '5:7',
                       'expected_resource': 66, 'revision': 1, 'slot': 0,
                       'expected': copy.deepcopy(probe.EXPECTED)}

    async def make_probe(self):
        b = probe.Probe(self.output)
        b.epoch = 7
        b.world = world()
        b.client = FakeClient(b)
        b.ready = b.loaded = b.desired = True
        b.phase = 'online'
        b.task = self.timers.append
        b.width = b.height = 100
        b.flags = bytes(10000)
        b.latest = {0: {'slot': 0, 'cell': [10, 10], 'target': [10, 10], 'budget': 5}}
        b.seen.add(0x68)
        b.gold_context = (b.epoch, b.client, b.world)
        b.reset_shop_entry()
        b.shop_session.request('catalog', 7, 66)
        await b.on_packet(b'\x9c\x07\0\x64\1'+struct.pack('<BII', 2, 806, 100), 100)
        return b

    async def asyncTearDown(self):
        for timer in self.timers:
            timer.close()

    async def buy(self, b=None):
        b = b or self.b
        b.arm(self.intent)
        await b.api_post('/api/shop/buy-one', self.intent)

    async def delta(self, row=None, b=None):
        row = row or item(79)
        await (b or self.b).on_packet(bytes([0x85, row['slot'], 1])+packed_item(row), 200)

    async def gold(self, value=None, b=None):
        await (b or self.b).on_packet(struct.pack('<BI', 0xbe, probe.GOLD_AFTER if value is None else value), 201)

    async def test_applied_new85_cut_raises_before_buffered_be(self):
        await self.buy()
        client = self.b.client
        ran = []
        async def buffered_receive():
            await self.delta()
            ran.append('BE')
            await self.gold()
        with self.assertRaisesRegex(ConnectionResetError, 'Controlled cut'):
            await buffered_receive()
        self.assertEqual(ran, [])
        self.assertEqual(client.aborts, 1)
        self.assertEqual(self.b.world['inventory']['pocket']['79'], item(79))
        self.assertEqual(self.b.world['player']['gold'], probe.GOLD_BEFORE)
        self.assertTrue(self.b.cut['operation']['inventory_observed'])
        self.assertFalse(self.b.cut['operation']['gold_observed'])
        self.assertFalse(self.b.cut['operation']['gold_received'])
        self.assertEqual(self.b.cut['operation']['status'], 'pending')
        self.assertEqual(json.loads((self.output / 'cut.json').read_text()), self.b.cut)
        self.assertFalse(self.b.armed)
        self.assertEqual(self.b.purchase_sends, 1)

    async def test_unarmed_or_no_pending85_cannot_cut(self):
        await self.delta(item(78))
        self.b.arm(self.intent)
        await self.delta(item(79))
        self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.client.aborts, 0)

    async def test_wrong85_or_old806_or_deleted_slot_stops_without_cut(self):
        for wire in (bytes([0x85, 79, 1])+packed_item(item(79, 807)),
                     bytes([0x85, 19, 1])+packed_item(item(19)), b'\x85\x01\x00'):
            b = await self.make_probe()
            await self.buy(b)
            with self.assertRaises(probe.BoundaryError):
                await b.on_packet(wire, 201)
            self.assertIsNone(b.cut)
            self.assertIsNotNone(b.boundary_failure)
            self.assertFalse(b.desired)
            self.assertGreaterEqual(b.client.aborts, 1)

    async def test_be_first_including_unchanged_is_applied_then_stops_no_sample(self):
        for value in (probe.GOLD_AFTER, probe.GOLD_BEFORE, 1):
            b = await self.make_probe()
            await self.buy(b)
            with self.assertRaisesRegex(probe.BoundaryError, 'BE/full68'):
                await self.gold(value, b)
            self.assertEqual(b.world['player']['gold'], value)
            self.assertIsNone(b.cut)
            self.assertFalse(b.desired)

    async def test_full68_is_applied_but_never_fake_cut(self):
        await self.buy()
        inventory = copy.deepcopy(self.b.world['inventory'])
        inventory['pocket']['79'] = item(79)
        with self.assertRaisesRegex(probe.BoundaryError, 'BE/full68'):
            await self.b.on_packet(full68(inventory), 201)
        self.assertEqual(self.b.world['inventory'], inventory)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.b.desired)
        self.assertEqual(self.b.last_shop_operation['status'], 'unconfirmed')

    async def test_npc_notice_ending_purchase_stops_without_waiting_for_other_packets(self):
        await self.buy()
        with self.assertRaisesRegex(probe.BoundaryError, 'context ended'):
            await self.b.on_packet(b'\x52\x00\x07', 201)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.b.desired)

    async def test_context_coordinates_and_request_isolate_cut(self):
        for coordinate in ('epoch', 'client', 'world', 'zone', 'flow', 'request'):
            b = await self.make_probe()
            await self.buy(b)
            old_client = b.client
            if coordinate == 'epoch':
                b.epoch += 1
            elif coordinate == 'client':
                b.client = FakeClient(b)
            elif coordinate == 'world':
                b.world = world()
            elif coordinate == 'zone':
                b.client.zone = FakeClient(b).zone
            elif coordinate == 'flow':
                b.shop_session = ShopCatalogSession()
            else:
                b.intent['request_id'] = 'different-armed-request'
            await self.delta(b=b)
            self.assertIsNone(b.cut, coordinate)
            self.assertIsNone(b.boundary_failure, coordinate)
            self.assertEqual(old_client.aborts, 0, coordinate)
            self.assertEqual(b.client.aborts, 0, coordinate)

    async def test_once_guard_and_lifetime_counter_survive_epochs(self):
        await self.buy()
        for obj in (self.intent, {**self.intent, 'request_id': 'second'}):
            with self.assertRaisesRegex(AssertionError, 'one explicitly armed'):
                await self.b.api_post('/api/shop/buy-one', obj)
        self.b.epoch += 1
        self.b.packet_counts = {}
        with self.assertRaises(AssertionError):
            self.b.arm({**self.intent, 'epoch': self.b.epoch})
        self.assertEqual(self.b.purchase_sends, 1)
        self.assertEqual(self.b.send_epochs, [7])
        self.assertEqual(len(self.b.client.sends), 1)

    async def test_real_invalidation_and_two_new_epochs_do_not_backfill_or_replay(self):
        baseline = {'inventory': copy.deepcopy(self.b.world['inventory']),
                    'pets': probe.pet_assets(self.b.world)}
        await self.buy()
        with self.assertRaises(ConnectionResetError):
            await self.delta()
        for _ in range(2):
            self.b.set_phase('reconnecting')
            self.b.epoch += 1
            self.b.client = FakeClient(self.b)
            self.b.world = world()
            self.b.world['inventory']['pocket']['79'] = item(79)
            self.b.world['player']['gold'] = probe.GOLD_AFTER
            self.b.reset_shop_entry()
            self.b.reset_shop_purchase_entry()
            self.b.gold_context = (self.b.epoch, self.b.client, self.b.world)
            self.b.ready = True
            self.b.phase = 'online'
            await self.gold()  # A fresh authoritative BE must not upgrade old operation.
            probe.verify_recovered(self.b, baseline, 7, self.intent['request_id'])
            self.assertEqual(self.b.client.sends, [])
            self.assertEqual(self.b.client.aborts, 0)

    async def test_recovered_asset_checks_protect_first806_all_prior_items_and_pets(self):
        baseline = {'inventory': copy.deepcopy(self.b.world['inventory']),
                    'pets': probe.pet_assets(self.b.world)}
        probe.verify_assets(self.b, baseline)
        for change in ('first806', 'equipment', 'pet', 'gold'):
            self.b.world = world()
            if change == 'first806':
                self.b.world['inventory']['pocket']['19']['count'] = 2
            elif change == 'equipment':
                self.b.world['inventory']['equipment']['0']['option'] = 1
            elif change == 'pet':
                self.b.world['pets']['1:0']['variant'] = 1
            else:
                self.b.world['player']['gold'] -= 1
            with self.assertRaises(AssertionError, msg=change):
                probe.verify_assets(self.b, baseline)

    async def test_malformed85_stops_without_fabricated_cut(self):
        await self.buy()
        with self.assertRaisesRegex(probe.BoundaryError, 'Invalid packet'):
            await self.b.on_packet(b'\x85\x4f\x01', 201)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.b.desired)

    async def test_cut_checkpoint_failure_still_aborts_and_exits_receive(self):
        await self.buy()
        def fail():
            raise OSError('synthetic disk failure')
        self.b.checkpoint = fail
        with self.assertRaises(OSError):
            await self.delta()
        self.assertEqual(self.b.client.aborts, 1)
        self.assertIsNotNone(self.b.cut)

    async def test_safe_logs_and_side_effect_free_import(self):
        self.b.emit('entry', identity='SECRET')
        self.b.emit('snapshot', state={'token': 'SECRET'})
        self.b.emit('phase', phase='online', reason='SECRET')
        self.b.emit('gold', gold=100, token='SECRET')
        self.assertNotIn('SECRET', (self.output / 'events.ndjson').read_text())
        other = importlib.util.module_from_spec(SPEC)
        with patch.object(Path, 'mkdir', side_effect=AssertionError('Import wrote directory')), \
                patch.object(probe.urllib.request, 'urlopen', side_effect=AssertionError('HTTP forbidden')), \
                patch.object(asyncio, 'open_connection', side_effect=AssertionError('Game login forbidden')):
            SPEC.loader.exec_module(other)
        self.assertTrue(callable(other.main))

    async def test_wait_timeout_and_boundary_failure_are_bounded(self):
        with self.assertRaises(TimeoutError):
            await probe.wait_for(self.b, lambda: False, .001)
        self.b.boundary_failure = {'synthetic': True}
        with self.assertRaises(probe.BoundaryError):
            await probe.wait_for(self.b, lambda: False, 1)

    async def test_cleanup_checkpoint_failure_cannot_skip_real_owned_logout(self):
        client = self.b.client
        started = asyncio.Event()
        async def runner():
            try:
                started.set()
                await asyncio.Event().wait()
            finally:
                await client.close()
        self.b.runner = asyncio.create_task(runner())
        await started.wait()
        def fail(label):
            raise OSError('synthetic disk failure')
        report = {'status': 'running'}
        await probe.cleanup_owned(self.b, report, fail)
        self.assertEqual(client.closes, 1)
        self.assertTrue(report['ended_offline'])
        self.assertEqual(report['status'], 'failed')
        self.assertIsNone(self.b.runner)
        self.assertIsNone(self.b.client)

    async def test_disk_failure_during_phase_emit_still_closes_owned_runner(self):
        client = self.b.client
        started = asyncio.Event()
        async def runner():
            try:
                started.set()
                await asyncio.Event().wait()
            finally:
                await client.close()
        self.b.runner = asyncio.create_task(runner())
        await started.wait()
        report = {'status': 'running'}
        def record(label):
            probe.save_json(self.output / 'report.json', {'step': label})
        with patch.object(Path, 'open', side_effect=OSError('synthetic disk failure')):
            await probe.cleanup_owned(self.b, report, record)
        self.assertEqual(client.closes, 1)
        self.assertTrue(report['ended_offline'])
        self.assertEqual(report['status'], 'failed')
        self.assertIsNone(self.b.runner)


def baseline_reports():
    w = world()
    rows = []
    for kind, records in w['inventory'].items():
        for r in records.values():
            rows.append(dict(id_idx=1, hero_order=0, serial=str(len(rows)+100),
                             item_idx=r['item'], socket_type=0 if kind == 'pocket' else 2,
                             socket_num=r['slot'], count=r['count'], opt=r['option'],
                             opt_level=r['option_level'], duration=r['duration'],
                             synergy=r['synergy'], synergy_level=r['synergy_level']))
    saved = {'status': 'passed', 'tool': 'T098', 'mode': 'after', 'read_only': True,
             'console_logged_out': True, 'source_sha256_start': {'fixture': 'hash'},
             'source_sha256_end': {'fixture': 'hash'},
             'assets': {'items': rows, 'gold': probe.GOLD_BEFORE,
                        'pets': [dict(position=p['storage'], hench_order=p['slot'], monster_type=p['resource'],
                                      serial=str(500+p['slot'])) for p in w['pets'].values()]},
             'verification': {'gold_spent': 100, 'protected_item_serials': 30,
                              'protected_pet_serials': 8, 'new_item': rows[19]}}
    live = {'status': 'passed', 'actual_game_server': True, 'synthetic_events': False,
            'ended_offline': True, 'source_hashes_stable': True, '9d_audit': {'total': 1},
            'steps': [{'phase': 'online', 'ready': True, 'inventory': w['inventory'],
                       'pets': probe.pet_assets(w), 'gold': probe.GOLD_BEFORE}]}
    return live, saved


class BaselineTests(unittest.TestCase):
    def test_requires_normal_pass_and_saved_after_fixed_baseline(self):
        live, saved = baseline_reports()
        baseline = probe.validate_baseline(live, saved)
        self.assertEqual(baseline['first_806_slot'], 19)
        for target, change in (('live', {'status': 'failed'}), ('live', {'synthetic_events': True}),
                               ('live', {'ended_offline': False}), ('live', {'9d_audit': {'total': 2}}),
                               ('save', {'mode': 'before'}), ('save', {'console_logged_out': False}),
                               ('save', {'source_sha256_end': {'fixture': 'changed'}})):
            a, b = baseline_reports()
            (a if target == 'live' else b).update(change)
            with self.assertRaises(AssertionError):
                probe.validate_baseline(a, b)
        for field in ('count', 'opt', 'item_idx'):
            a, b = baseline_reports()
            b['assets']['items'][0][field] += 1
            with self.assertRaises(AssertionError):
                probe.validate_baseline(a, b)
        for change in ('count30', 'gold', 'first806', 'pet'):
            a, b = baseline_reports()
            if change == 'count30':
                b['assets']['items'].pop()
            elif change == 'gold':
                b['assets']['gold'] = 4172224935
            elif change == 'first806':
                b['verification']['new_item'] = b['assets']['items'][0]
            else:
                b['assets']['pets'][0]['monster_type'] += 1
            with self.assertRaises(AssertionError, msg=change):
                probe.validate_baseline(a, b)

    def test_saved_report_must_fingerprint_exact_live_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            live_path, saved_path = root/'live.json', root/'save.json'
            a, b = baseline_reports()
            live_path.write_text(json.dumps(a))
            b['source_sha256_start'] = b['source_sha256_end'] = {str(live_path): probe.digest(live_path)}
            saved_path.write_text(json.dumps(b))
            self.assertEqual(probe.load_baseline(live_path, saved_path)['gold'], probe.GOLD_BEFORE)
            live_path.write_text(json.dumps(a)+'\n')
            with self.assertRaisesRegex(AssertionError, 'fingerprint'):
                probe.load_baseline(live_path, saved_path)


if __name__ == '__main__':
    unittest.main()
