"""Finite T553 offline tests; actual state shape and production reducer/session.
No start, credentials, registry, cache or network. Temporary journals only.
"""
import argparse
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
import uuid

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('t553', ROOT/'tests/browser/test_stack_purchase_recovery_live.py')
d = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(d)
import bridge
import standalone
from shop_catalog_session import ShopCatalogSession


def archived():
    r = d.read(ROOT/d.REPORT)
    return copy.deepcopy(next(v['state'] for v in r['steps'] if v['step'] == 'before_normal_close'))


def packed(row):
    return struct.pack('<HHBBIBB', *(row[k] for k in
        ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))


def delta(row=None):
    row = row or d.TARGET
    return bytes([0x85, row['slot'], 1])+packed(row)


class FakeClient:
    def __init__(self, owner):
        self.owner = owner; self.aborts = self.closes = 0; self.sends = []
        self.zone_connections = 1; self.handoffs = []
        self.character = dict(slot=2, name='1707120702', type=0, pets=[])
        self.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=self.abort)))
    def abort(self): self.aborts += 1
    async def send_guarded(self, payload, guard):
        if not guard(): raise d.ProtocolError('Stale test send')
        self.sends.append(payload); self.owner.trace('send', 'zone', payload[0], len(payload))
    async def close(self): self.closes += 1


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name).resolve()
        for module in (bridge, standalone):
            p = patch.object(module, 'RUNTIME', self.output); p.start(); self.addCleanup(p.stop)
        p = patch.object(socket, 'socket', side_effect=AssertionError('Network forbidden'))
        p.start(); self.addCleanup(p.stop)
        self.timers = []
        self.reference = d.baseline()
        self.b = await self.make_probe()

    async def asyncTearDown(self):
        for timer in self.timers: timer.close()

    async def make_probe(self):
        b = d.Probe(self.output)
        b.epoch = 154; b.world = archived()['world']; b.client = FakeClient(b)
        b.ready = b.loaded = b.desired = True; b.phase = 'online'
        b.advance_starter_reward_epoch(); b.reset_starter_reward_entry()
        b.task = self.timers.append
        b.width = b.height = 256; b.flags = bytes(65536)
        b.latest = {0: dict(slot=0, cell=[86,90], target=[86,90], budget=4, position_valid=True)}
        b.seen.add(0x68); b.gold_context = (b.epoch, b.client, b.world)
        b.reset_shop_entry(); b.shop_session.request(str(uuid.uuid4()), 16, 90)
        b.packet_counts = {'zone:receive:102': 1, 'zone:receive:103': 6,
                           'zone:receive:104': 1, 'zone:send:105': 1}
        await b.on_packet(b'\x9c\x10\x00\x64\x01'+struct.pack('<BII', 2, 3704, 5000), 100)
        return b

    async def buy(self, b=None):
        b = b or self.b
        intent = dict(epoch=154, request_id=str(uuid.uuid4()), npc_key='5:16', expected_resource=90,
                      revision=1, slot=0, expected=copy.deepcopy(d.EXPECTED))
        b.arm(intent)
        await b.api_post('/api/shop/buy', intent)

    async def test_actual_applied_stack_cut_stops_buffer_before_BE(self):
        await self.buy(); ran = []
        async def buffered():
            await self.b.on_packet(delta(), 200)
            ran.append('BE'); await self.b.on_packet(struct.pack('<BI', 0xbe, 4100), 201)
        with self.assertRaisesRegex(ConnectionResetError, 'Controlled cut'): await buffered()
        self.assertEqual(ran, []); self.assertEqual(self.b.client.aborts, 1)
        self.assertEqual(self.b.world['inventory']['pocket']['12'], d.TARGET)
        self.assertNotIn('13', self.b.world['inventory']['pocket'])
        self.assertEqual(self.b.world['player']['gold'], 9100)
        self.assertTrue(self.b.cut['operation']['inventory_observed'])
        self.assertFalse(self.b.cut['operation']['gold_observed'])
        self.assertFalse(self.b.cut['operation']['gold_received'])
        self.assertEqual(self.b.purchase_sends, 1)
        self.assertEqual(d.read(self.output/'cut.json'), self.b.cut)

    async def test_BE_first_or_full68_applies_actual_state_but_never_claims_cut(self):
        wires = [struct.pack('<BI', 0xbe, g) for g in (4100, 9100)]
        inv = copy.deepcopy(self.b.world['inventory']); inv['pocket']['12'] = copy.deepcopy(d.TARGET)
        wire = b'\x68'
        for kind in ('pocket', 'equipment'):
            wire += bytes([len(inv[kind])])+b''.join(bytes([r['slot']])+packed(r) for r in inv[kind].values())
        wires.append(wire)
        for wire in wires:
            b = await self.make_probe(); await self.buy(b)
            with self.assertRaises(d.BoundaryError): await b.on_packet(wire, 200)
            self.assertIsNone(b.cut); self.assertFalse(b.desired); self.assertGreaterEqual(b.client.aborts, 1)
            if wire[0] == 0xbe: self.assertEqual(b.world['player']['gold'], int.from_bytes(wire[1:], 'little'))
            else: self.assertEqual(b.world['inventory'], inv)

    async def test_wrong_new_slot_or_nonordinary_or_malformed85_stops(self):
        for wire in (delta({**d.TARGET, 'slot': 13, 'count': 1}), delta({**d.TARGET, 'option': 1}), b'\x85\x0c\x01'):
            b = await self.make_probe(); await self.buy(b)
            with self.assertRaises(d.BoundaryError): await b.on_packet(wire, 200)
            self.assertIsNone(b.cut); self.assertFalse(b.desired)

    async def test_foreign_owner_never_cuts_or_aborts_new_zone(self):
        for coordinate in ('epoch', 'client', 'world', 'zone', 'flow'):
            b = await self.make_probe(); await self.buy(b); old = b.client
            if coordinate == 'epoch': b.epoch = 155
            elif coordinate == 'client': b.client = FakeClient(b)
            elif coordinate == 'world': b.world = copy.deepcopy(b.world)
            elif coordinate == 'zone': b.client.zone = FakeClient(b).zone
            else: b.shop_session = ShopCatalogSession()
            await b.on_packet(delta(), 200)
            self.assertIsNone(b.cut); self.assertEqual(old.aborts, 0); self.assertEqual(b.client.aborts, 0)

    async def test_one_invocation_budget_survives_epoch_and_unknown_checkpoint(self):
        await self.buy()
        for value in (self.b.intent, {**self.b.intent, 'request_id': str(uuid.uuid4())}):
            with self.assertRaises(AssertionError): await self.b.api_post('/api/shop/buy', value)
        self.b.epoch = 155
        with self.assertRaises(AssertionError): self.b.arm({**self.b.intent, 'epoch': 155})
        self.assertEqual(self.b.purchase_sends, 1)
        b = await self.make_probe()
        b.checkpoint = lambda: (_ for _ in ()).throw(OSError('test disk failure'))
        with self.assertRaises(OSError): await self.buy(b)
        self.assertTrue(b.purchase_attempted); self.assertEqual(b.purchase_sends, 0)
        with self.assertRaises(AssertionError): await b.api_post('/api/shop/buy', b.intent)

    async def test_production_invalidation_and_new_session_cannot_backfill_receipt(self):
        await self.buy()
        with self.assertRaises(ConnectionResetError): await self.b.on_packet(delta(), 200)
        b = self.b
        b.set_phase('reconnecting'); self.assertTrue(b.desired)
        b.epoch = 155; b.retry = 1; b.client = FakeClient(b); b.world = archived()['world']
        b.world['inventory']['pocket']['12'] = copy.deepcopy(d.TARGET); b.world['player']['gold'] = 4100
        b.reset_shop_entry(); b.reset_shop_purchase_entry()
        b.ready = True; b.phase = 'online'; b.gold_context = (155, b.client, b.world)
        await b.on_packet(struct.pack('<BI', 0xbe, 4100), 300)
        d.verify_recovered(b, self.reference)
        self.assertEqual(b.client.sends, []); self.assertEqual(b.client.aborts, 0)
        b.set_phase('reconnecting'); self.assertFalse(b.desired)
        b.epoch = 156
        with self.assertRaises(d.ProtocolError): b.set_phase('login')

    async def test_full_asset_protection_and_recovery_slot13_rejection(self):
        d.assets(self.reference, self.b.state())
        mutations = [lambda w: w['inventory']['pocket']['0'].update(count=2),
                     lambda w: w['inventory']['pocket']['12'].update(count=3),
                     lambda w: w['pets']['1:5'].update(record_hex='00'),
                     lambda w: w['player'].update(free_points=23),
                     lambda w: w.update(skill_points=0), lambda w: w['inventory']['equipment'].update({'0': {}})]
        for change in mutations:
            s = copy.deepcopy(self.b.state()); change(s['world'])
            with self.assertRaises(AssertionError): d.assets(self.reference, s)
        s = copy.deepcopy(self.b.state()); s['epoch'] = 155; s['retry'] = 1
        s['world']['player']['gold'] = 4100; s['world']['inventory']['pocket']['12'] = copy.deepcopy(d.TARGET)
        d.assets(self.reference, s, recovered=True)
        s['world']['inventory']['pocket']['13'] = {**d.TARGET, 'slot': 13, 'count': 1}
        with self.assertRaises(AssertionError): d.assets(self.reference, s, recovered=True)

    async def test_cleanup_and_cut_abort_survive_evidence_failure(self):
        await self.buy()
        self.b.checkpoint = lambda: (_ for _ in ()).throw(OSError('test disk failure'))
        with self.assertRaises(OSError): await self.b.on_packet(delta(), 200)
        self.assertEqual(self.b.client.aborts, 1); self.assertFalse(self.b.desired)
        client = self.b.client; started = asyncio.Event()
        async def runner():
            try: started.set(); await asyncio.Event().wait()
            finally: await client.close()
        self.b.runner = asyncio.create_task(runner()); await started.wait()
        report = {'status': 'running'}
        def record(label): raise OSError('test disk failure')
        await d.cleanup_owned(self.b, report, record)
        self.assertEqual(client.closes, 1); self.assertTrue(report['ended_offline'])
        self.assertEqual(report['status'], 'failed'); self.assertIsNone(self.b.runner)

    async def test_logging_failure_is_sanitized_and_does_not_break_logout(self):
        self.b.emit('snapshot', secret='not-logged'); self.b.emit('phase', phase='online', reason='not-logged')
        self.assertNotIn('not-logged', (self.output/'events.ndjson').read_text())
        with patch.object(Path, 'open', side_effect=OSError('test disk failure')):
            self.b.emit('gold', gold=9100)
        self.assertFalse(self.b.desired); self.assertEqual(self.b.evidence_errors, ['OSError'])


class PreflightTests(unittest.TestCase):
    def test_recent_actual_baseline_and_offline_close(self):
        self.assertEqual(d.baseline()['inventory']['pocket']['12']['count'], 2)
        s = d.read(ROOT/d.OFFLINE); d.offline(s)
        s['epoch'] = 151
        with self.assertRaises(AssertionError): d.offline(s)

    def test_import_preflight_no_runtime_constructor_network_or_output(self):
        with tempfile.TemporaryDirectory() as folder:
            lease = Path(folder)/'lease.json'
            head = d.subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
            source = d.hashes(); source_digest = d.digest(source); offline_sha = d.sha(ROOT/d.OFFLINE)
            lease.write_text(json.dumps(dict(owner='root', status='active', character='1707120702', slot=2,
                source_commit=head, source_digest=source_digest, before_offline_epoch=153,
                offline_state_sha256=offline_sha, account_ref='configured test account (not emitted)',
                execution_mode='direct-standalone', purpose='T553 offline test', expected_end='test only')))
            args = argparse.Namespace(source_commit=head, source_digest=source_digest, exclusive_root_lease=True,
                offline_state=ROOT/d.OFFLINE, offline_state_sha256=offline_sha,
                root_lease=lease, root_lease_sha256=d.sha(lease))
            with patch.object(d.Probe, '__init__', side_effect=AssertionError('No constructor')), \
                 patch.object(Path, 'mkdir', side_effect=AssertionError('No directory write')), \
                 patch.object(asyncio, 'open_connection', side_effect=AssertionError('No network')):
                other = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(other)
                self.assertTrue(callable(other.main)); d.preflight(args)
                args.source_digest = '0'*64
                with self.assertRaises(AssertionError): d.preflight(args)


if __name__ == '__main__': unittest.main()
