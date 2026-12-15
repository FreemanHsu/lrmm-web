"""Paired synthetic zone actors. No network, credentials or live server."""
import _paths
import asyncio
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import struct
import tempfile
import unittest

from client import ProtocolError
from gameplay import inventory_delta
from player_trade import parse_trade, peer_binding
from player_trade_session import PlayerTradeSession


def item(slot=7, code=5904, count=1):
    return dict(slot=slot, item=code, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def wire_item(code=5904, count=1):
    return struct.pack('<HH8x', code, count)


def notice(mode, peer):
    return struct.pack('<BBH', 0xaa, mode, peer)


def offer(actor, code=5904, count=1):
    return struct.pack('<BBH', 0xac, 0, actor) + wire_item(code, count)


def gold(actor, value):
    return struct.pack('<BBHI', 0xac, 2, actor, value)


def balance(value):
    return struct.pack('<BI', 0xbe, value)


class Client:
    def __init__(self):
        self.zone = SimpleNamespace(envelope=struct.pack('<IB', 123, 0))
        self.sent = []
        self.before = self.after = None

    async def send_guarded(self, body, guard):
        if self.before:
            self.before()
        if not guard():
            raise ProtocolError('invalidated')
        self.sent.append(body)
        if self.after:
            self.after()


class Host(PlayerTradeSession):
    def __init__(self, root, actor):
        self.name = {4: 'West', 7: 'East', 8: 'North'}[actor]
        self.social_allowed_names = frozenset(('West', 'East'))
        self.entry_generation, self.epoch = 3, 5
        self.world = dict(map='057', player=dict(name=self.name, entity_id=actor, hp=10, gold=400),
                          inventory={'equipment': {}, 'pocket': {'7': item()} if actor == 4 else {}},
                          pets_snapshot_complete=True, entities={})
        self.latest = {0: dict(cell=[19, 20], target=[19, 20], position_valid=True)}
        self.motion_proof, self.motion_attack_tainted = True, False
        self.phase, self.ready, self.busy = 'online', True, False
        self.events, self.request_lock, self.client = [], asyncio.Lock(), Client()
        self.file = root / (self.name + '.json')
        self.init_player_trade(self.file)
        self.reset_player_trade_entry()
        self.counter = 0
        self.other = 4 if actor == 7 else 7
        self.introduce()

    def introduce(self, generation=17, op=0x6a):
        peer = self.other
        name = 'West' if peer == 4 else 'East'
        key = f'3:{peer}'
        row = dict(kind=3, id=peer, key=key, name=name,
                   entry_generation=generation, status=0, cell=[20, 20])
        self.world['entities'][key] = row
        packed = (peer if op == 0x6c else peer << 3) | 3 << 13
        raw = (struct.pack('<BH', op, packed) + bytes(13 if op == 0x6c else 7)
               + struct.pack('<IB', 123456789, 2) + name.encode() + b'\0')
        self.remember_trade_peer(row, raw)
        self.binding = peer_binding(row)
        self.observe_player_trade(raw)

    def check_storage_shared_idle(self, *, trade_owner=None):
        if trade_owner is not None and trade_owner is not self._trade:
            raise ValueError('wrong owner')
        if self.busy:
            raise ValueError('busy')

    check_storage_idle = check_hero_revival_idle = check_storage_shared_idle

    def emit(self, event, **kwargs):
        self.events.append((event, kwargs))

    @property
    def snapshot(self):
        return self.player_trade_snapshot()

    def command(self, action, **kwargs):
        s = self.snapshot
        self.counter += 1
        if action in ('ready', 'confirm'):
            kwargs.setdefault('expected', dict(mine=s['mine'], theirs=s['theirs']))
        result = dict(epoch=self.epoch, entry_generation=self.entry_generation,
                      revision=s['revision'], peer=self.binding,
                      request_id='test-' + str(self.counter), action=action)
        result.update(kwargs)
        return result

    async def send(self, action, **kwargs):
        return await self.player_trade(self.command(action, **kwargs))

    def recv(self, body):
        if body[0] == 0x85:
            slot, row = inventory_delta(body)
            pocket = self.world['inventory']['pocket']
            if row:
                pocket[str(slot)] = row
            else:
                pocket.pop(str(slot), None)
        if body[0] == 0xbe:
            self.world['player']['gold'] = int.from_bytes(body[1:], 'little')
        self.observe_player_trade(body)


class Codec(unittest.TestCase):
    def test_peer_binding_checks_the_trade_actor_range_and_canonical_key(self):
        for actor in (0, 1023):
            fields = dict(key=f'3:{actor}', name='Peer', entry_generation=1)
            self.assertEqual(peer_binding(dict(fields, kind=3, id=actor)), fields)
        for actor in (1024, 8191, -1, False, '9', 9.5):
            with self.assertRaises(ValueError):
                peer_binding(dict(kind=3, key=f'3:{actor}', id=actor, name='Peer', entry_generation=1))
        for key in ('3:09', '3:10', '2:9'):
            with self.assertRaises(ValueError):
                peer_binding(dict(kind=3, key=key, id=9, name='Peer', entry_generation=1))

    def test_complete_receipts_only(self):
        for b in (notice(9, 4), gold(4, 5), offer(4)):
            parse_trade(b)
            for malformed in [b + b'\0', *[b[:i] for i in range(len(b))]]:
                with self.assertRaises(ValueError):
                    parse_trade(malformed)
        for bad in (notice(6, 4), notice(0, 1024), gold(4, 0), gold(4, 1001), offer(4, 3704),
                    offer(4, 319, 1000), offer(4, 5904, 2), offer(4)[:-1] + b'\1', b'\xac\1\4\0'):
            with self.assertRaises(ValueError):
                parse_trade(bad)


class Exchange(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.a, self.b, self.c = [Host(self.root, i) for i in (4, 7, 8)]

    async def invite(self):
        await self.a.send('invite')
        self.assertEqual(self.a.client.sent[-1], struct.pack('<BHIB', 0xa8, 7, 123456789, 2))
        self.a.recv(notice(0, 7))
        self.b.recv(notice(3, 4))
        self.assertEqual(self.a.snapshot['status'], 'outgoing')
        self.assertEqual(self.b.snapshot['status'], 'incoming')

    async def start(self):
        await self.invite()
        await self.b.send('accept')
        self.assertEqual(self.b.client.sent[-1], b'\xa9\x01')
        self.a.recv(notice(1, 7))
        self.b.recv(notice(1, 4))
        self.assertEqual(self.a.snapshot['status'], 'open')
        self.assertEqual(self.b.snapshot['status'], 'open')

    def broadcast(self, body):
        self.a.recv(body)
        self.b.recv(body)

    async def quote(self):
        await self.start()
        await self.a.send('item', slot=7, count=1, expected_item=item())
        self.assertEqual(self.a.client.sent[-1], b'\xab\0\7\1\0\0\0')
        self.assertEqual(self.a.snapshot['mine']['items'], [])
        self.broadcast(offer(4))
        await self.b.send('gold', gold=5, expected_gold=400)
        self.assertEqual(self.b.client.sent[-1], b'\xab\2\0\5\0\0\0')
        self.broadcast(gold(7, 5))

    async def ready(self):
        await self.quote()
        for host in (self.a, self.b):
            await host.send('ready')
            self.assertEqual(host.client.sent[-1], b'\xad')
            self.assertNotIn('confirm', host.snapshot['allowed'])
            host.recv(notice(4, host.other))
            self.assertEqual(host.snapshot['status'], 'both_ready')

    async def previous_and_ready(self, mode=10):
        await self.ready()
        for host in (self.a, self.b):
            await host.send('confirm')
            host.recv(notice(mode, host.other))
        originals = [h.file.read_bytes() for h in (self.a, self.b)]
        self.assertEqual(list(self.root.glob('*-receipt-*.json')), [])
        await self.ready()
        return originals

    async def test_preserve_receipts_before_next_confirmation(self):
        from hashlib import sha256
        originals = await self.previous_and_ready()
        for host, raw in zip((self.a, self.b), originals):
            old = host.file.with_name(host.file.stem+'-receipt-'+sha256(raw).hexdigest()+'.json')
            await host.send('confirm')
            self.assertEqual(old.read_bytes(), raw)
            self.assertEqual(old.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(raw)['status'], 'rejected')
            self.assertNotEqual(json.loads(raw)['request_id'], host.snapshot['request_id'])
            self.assertEqual(json.loads(host.file.read_bytes())['status'], 'unconfirmed')
            self.assertNotIn(old.name, json.dumps(host.events))
            self.assertEqual(host.client.sent.count(b'\xae'), 2)
            host.recv(notice(9, host.other))  # no matching assets
            self.assertEqual(host.snapshot['status'], 'unconfirmed')
            again = Host(self.root, host.world['player']['entity_id'])
            with self.assertRaises(ValueError):
                again.check_player_trade_idle()
            self.assertEqual(old.read_bytes(), raw)
        self.assertEqual(len(list(self.root.glob('*-receipt-*.json'))), 2)
        self.assertFalse(self.c.events)

    async def test_corrupt_receipt_destination_blocks_next_ae(self):
        from hashlib import sha256
        raw, other = await self.previous_and_ready(7)
        path = self.root / ('West-receipt-'+sha256(raw).hexdigest()+'.json')
        path.write_bytes(other)
        with self.assertRaises(ProtocolError):
            await self.a.send('confirm')
        self.assertEqual(self.a.client.sent.count(b'\xae'), 1)
        self.assertEqual(path.read_bytes(), other)
        self.assertEqual(self.a.file.read_bytes(), raw)
        self.assertEqual(self.a.snapshot['status'], 'unconfirmed')
        self.assertNotIn('confirm', self.a.snapshot['allowed'])

    async def test_confirmed_pair_can_be_audited_during_another_unresolved_trade(self):
        from review_trade_interruption import find_receipt, Mismatch
        from trade_reconciliation import receipt_path, reconcile_trade

        await self.ready()
        pair = self.a, self.b
        for h in pair:
            await h.send('confirm')
        self.a.recv(b'\x85\7\0')
        self.b.recv(b'\x85\4\1' + wire_item())
        for h, total in zip(pair, (405, 395)):
            h.recv(balance(total))
            h.recv(notice(9, h.other))
        originals = [h._trade_store.value for h in pair]
        saved = [deepcopy(h.world) for h in pair]
        await self.start()
        await self.a.send('gold', gold=2, expected_gold=405)
        self.broadcast(gold(4, 2))
        for h in pair:
            await h.send('ready')
            h.recv(notice(4, h.other))
            await h.send('confirm')
            h.invalidate_player_trade()
        files = {p:p.read_bytes() for p in self.root.iterdir()}

        def lookup(h, r):
            return find_receipt(h.file, r['epoch'], r['entry'], r['before'], r['after'])

        previous = [lookup(h, r) for h, r in zip(pair, originals)]
        self.assertEqual(previous, originals)
        report = reconcile_trade(*previous, *saved, independent_reentry=True)
        self.assertEqual(report['status'], 'confirmed')
        self.assertEqual(report['net_gold_loss'], 0)
        self.assertEqual({p:p.read_bytes() for p in self.root.iterdir()}, files)
        for h in pair:
            self.assertEqual(h.snapshot['status'], 'unconfirmed')
            self.assertEqual(h.client.sent.count(b'\xae'), 2)
        # More than one matching image pair cannot establish the prior request.
        original = originals[0]
        other = dict(original, request_id='distinct')
        extra = receipt_path(self.a.file, other)
        extra.write_text(json.dumps(other, sort_keys=True, separators=(',', ':'))+'\n')
        with self.assertRaisesRegex(Mismatch, 'ambiguous'):
            lookup(self.a, original)
        extra.write_bytes(receipt_path(self.a.file, original).read_bytes())
        with self.assertRaisesRegex(Mismatch, 'digest'):
            lookup(self.a, original)
        extra.unlink()
        extra.symlink_to(self.b.file)
        with self.assertRaises(OSError):
            lookup(self.a, original)

    async def test_archive_directory_sync_failure_prevents_overwrite_and_send(self):
        import os
        from unittest.mock import patch
        from trade_reconciliation import receipt_path

        originals = await self.previous_and_ready()
        with patch('durable_json_store.os.fsync', side_effect=[None, OSError('sync')]):
            with self.assertRaises(ProtocolError):
                await self.a.send('confirm')
        self.assertEqual(self.a.client.sent.count(b'\xae'), 1)
        self.assertEqual(self.a.file.read_bytes(), originals[0])
        path = receipt_path(self.a.file, self.a._trade_store.value)
        self.assertEqual(path.read_bytes(), originals[0])
        inode = os.stat(path).st_ino
        # Restart after archive creation but before journal replacement.
        self.a, self.b = [Host(self.root, i) for i in (4, 7)]
        self.a.counter = self.b.counter = 100
        self.assertFalse(self.a.client.sent)
        await self.ready()
        await self.a.send('confirm')
        self.assertEqual(os.stat(path).st_ino, inode)
        self.assertEqual(path.read_bytes(), originals[0])
        self.assertEqual(self.a.client.sent.count(b'\xae'), 1)

    async def test_archive_never_replaces_a_newer_live_journal(self):
        originals = await self.previous_and_ready()
        self.a.file.write_bytes(originals[1])
        with self.assertRaises(ProtocolError):
            await self.a.send('confirm')
        self.assertEqual(self.a.file.read_bytes(), originals[1])
        self.assertEqual(self.a.client.sent.count(b'\xae'), 1)
        self.a.invalidate_player_trade()
        with self.assertRaises(ValueError):
            self.a.check_player_trade_idle()

    async def test_pair_settled_only_after_inventory_balance_and_notice(self):
        await self.ready()
        for host in (self.a, self.b):
            await host.send('confirm')
            self.assertEqual(host.client.sent[-1], b'\xae')
            self.assertEqual(json.loads(host.file.read_text())['status'], 'unconfirmed')
            self.assertTrue(host.snapshot['locked'])
        self.a.recv(b'\x85\7\0')
        self.b.recv(b'\x85\4\1' + wire_item())
        self.a.recv(balance(405))
        self.b.recv(balance(395))
        for host in (self.a, self.b):
            self.assertEqual(host.snapshot['status'], 'confirming')
            host.recv(notice(9, host.other))
            self.assertEqual(host.snapshot['status'], 'confirmed')
            self.assertFalse(host.snapshot['locked'])
            self.assertEqual(json.loads(host.file.read_text())['after']['inventory'], host.world['inventory'])
            host.recv(notice(9, host.other))
            self.assertEqual(host.snapshot['status'], 'confirmed')
            self.assertNotIn('123456789', json.dumps(host.events))
            self.assertNotIn('123456789', host.file.read_text())
            self.assertNotIn('slot', host.snapshot['mine']['items'][0] if host is self.a else {})
        self.assertFalse(self.a.world['inventory']['pocket'])
        self.assertEqual(self.b.world['inventory']['pocket'], {'4': item(4)})
        for event in (notice(3, 7), offer(4), gold(7, 5), notice(9, 7)):
            self.c.recv(event)
        self.assertFalse(self.c.events)
        self.assertEqual(self.c.snapshot['allowed'], [])
        self.assertIsNone(self.c.snapshot['peer'])

    async def late_pair(self):
        await self.ready()
        for host in (self.a, self.b):
            await host.send('confirm')
            host.sealed = host.file.read_bytes()
            host.original = deepcopy(vars(host._trade.settlement))
            host._trade_expire(host._trade_context, host._trade)

    def check_late(self, host, evidence):
        state = host.snapshot
        self.assertEqual(state.get('late_evidence'), evidence)
        self.assertEqual(state['status'], 'unconfirmed')
        self.assertTrue(state['locked'])
        self.assertEqual(state['allowed'], [])
        self.assertNotIn('asset_changes', state)
        self.assertEqual(host.file.read_bytes(), host.sealed)
        self.assertEqual(vars(host._trade.settlement), host.original)
        self.assertEqual(host.client.sent.count(b'\xae'), 1)
        with self.assertRaises(ValueError):
            host.check_player_trade_idle()

    async def test_delayed_assets_and_notice_are_only_evidence(self):
        await self.late_pair()
        for h, update, amount in ((self.a, b'\x85\7\0', 405),
                                  (self.b, b'\x85\4\1' + wire_item(), 395)):
            self.check_late(h, None)
            h.recv(update)
            self.check_late(h, 'partial')
            h.recv(balance(amount))
            self.check_late(h, 'assets_only')
            h.recv(notice(9, h.other))
            self.check_late(h, 'settled_notice')
            revision = h.snapshot['revision']
            h.recv(notice(9, h.other))
            self.assertEqual(h.snapshot['revision'], revision)
            self.check_late(h, 'settled_notice')
            h.recv(notice(7, h.other))
            self.check_late(h, 'conflict')
            h.recv(notice(9, h.other))
            self.check_late(h, 'conflict')
            h.invalidate_player_trade()
            self.assertNotIn('late_evidence', h.snapshot)
            h.reset_player_trade_entry()
            h.recv(notice(9, h.other))
            self.assertNotIn('late_evidence', h.snapshot)
            self.assertTrue(h.snapshot['locked'])
        self.assertFalse(self.c.events)

    async def test_delayed_rejection_or_cancel_requires_unchanged_assets(self):
        await self.late_pair()
        for h, mode, evidence in ((self.a, 8, 'rejected_notice'), (self.b, 7, 'cancelled_notice')):
            h.recv(notice(mode, h.other))
            self.check_late(h, evidence)
            h.recv(balance(396))
            self.check_late(h, 'conflict')

    async def test_delayed_foreign_or_premature_notice_cannot_be_repaired(self):
        await self.late_pair()
        for h, actor in ((self.a, 8), (self.b, 4)):
            h.recv(notice(9, actor))
            self.check_late(h, 'conflict')
            h.recv(notice(7, h.other))
            self.check_late(h, 'conflict')

    async def test_delayed_wrong_balance_and_peer_replacement(self):
        await self.late_pair()
        self.a.recv(balance(404))
        self.check_late(self.a, 'conflict')
        self.b.introduce(generation=18)
        self.b.recv(notice(7, 4))
        self.check_late(self.b, 'conflict')

    async def test_reject_empty_and_cancel_are_not_success(self):
        await self.invite()
        await self.b.send('reject')
        self.assertEqual(self.b.client.sent[-1], b'\xa9\0')
        self.assertEqual(self.b.snapshot['status'], 'reject_sent')
        self.a.recv(notice(5, 7))
        self.assertEqual(self.a.snapshot['status'], 'rejected')
        await self.start()
        with self.assertRaises(ValueError):
            await self.a.send('ready')
        await self.a.send('cancel')
        self.assertEqual(self.a.client.sent[-1], b'\xaf')
        self.b.recv(notice(7, 4))
        self.assertEqual(self.a.snapshot['status'], 'cancel_sent')
        self.assertEqual(self.b.snapshot['status'], 'cancelled')
        self.assertFalse(self.a.file.exists())
        self.assertEqual(self.a.world['inventory']['pocket']['7'], item())

    async def test_reprice_revokes_ready_and_never_reconfirms(self):
        await self.quote()
        old = self.a.command('ready')
        await self.b.send('gold', gold=6, expected_gold=400)
        self.broadcast(gold(7, 6))
        with self.assertRaises(ValueError):
            await self.a.player_trade(old)
        with self.assertRaises(ValueError):
            await self.a.send('ready', expected=old['expected'])
        with self.assertRaises(ValueError):
            await self.b.send('gold', gold=5, expected_gold=400)
        await self.a.send('ready')
        await self.b.send('gold', gold=7, expected_gold=400)
        self.broadcast(gold(7, 7))
        self.a.recv(notice(4, 7))
        self.assertEqual(self.a.snapshot['allowed'], ['cancel'])
        with self.assertRaises(ValueError):
            await self.a.send('confirm')
        await self.a.send('cancel')
        self.assertNotIn(b'\xae', self.a.client.sent)

    async def test_replay_and_entry_change(self):
        for op in (0x6b, 0x6c):
            self.a.introduce(op=op)
        old = self.a.command('invite')
        await self.a.player_trade(old)
        with self.assertRaises(ValueError):
            await self.a.player_trade(old)
        self.a.recv(notice(0, 7))
        with self.assertRaises(ValueError):
            await self.a.send('cancel', request_id=old['request_id'])
        self.a.introduce(generation=18)
        with self.assertRaises(ValueError):
            await self.a.send('cancel')
        self.a.entry_generation += 1
        self.assertIsNone(self.a.snapshot['peer'])
        self.assertEqual(len(self.a.client.sent), 1)

    async def test_write_guard_races(self):
        def mutate():
            self.a.world['entities']['3:7']['cell'] = [22, 20]
        self.a.client.before = mutate
        with self.assertRaises(ValueError):
            await self.a.send('invite')
        self.assertEqual(self.a.client.sent, [])
        self.a.introduce()
        self.a.client.before = None
        await self.ready()
        self.a.client.before = lambda: setattr(self.a, 'busy', True)
        with self.assertRaises(ValueError):
            await self.a.send('confirm')
        self.assertNotIn(b'\xae', self.a.client.sent)
        self.assertFalse(self.a.file.exists())
        self.a.busy = False
        self.a.client.before = lambda: self.a.world['inventory']['pocket'].clear()
        with self.assertRaises(ValueError):
            await self.a.send('confirm')
        self.assertNotIn(b'\xae', self.a.client.sent)

    async def test_partial_result_restart_never_unlocks_or_repeats(self):
        await self.ready()
        await self.a.send('confirm')
        self.a.recv(balance(405))
        self.a.recv(notice(9, 7))
        self.assertEqual(self.a.snapshot['status'], 'unconfirmed')
        self.assertNotIn('asset_changes', self.a.snapshot)
        self.a.recv(b'\x85\7\0')
        self.a.recv(notice(9, 7))
        self.assertNotIn('late_evidence', self.a.snapshot)
        self.a.invalidate_player_trade()
        restarted = Host(self.root, 4)
        self.assertTrue(restarted.snapshot['matches_preimage'])
        sealed = restarted.file.read_bytes()
        restarted.world['player']['gold'] = 395
        self.assertEqual(restarted.snapshot['asset_changes'],
                         dict(gold_delta=-5, pocket_changes=0, equipment_changes=0))
        row = restarted.world['inventory']['pocket'].pop('7')
        restarted.world['inventory']['equipment']['2'] = dict(row, slot=2)
        self.assertEqual(restarted.snapshot['asset_changes'],
                         dict(gold_delta=-5, pocket_changes=1, equipment_changes=1))
        self.assertEqual(restarted.file.read_bytes(), sealed)
        self.assertFalse(restarted.snapshot['matches_preimage'])
        self.assertEqual(restarted.snapshot['status'], 'unconfirmed')
        self.assertEqual(restarted.snapshot['allowed'], [])
        with self.assertRaises(ValueError):
            restarted.check_player_trade_idle()
        with self.assertRaises(ValueError):
            await restarted.send('invite')
        self.assertEqual(restarted.client.sent, [])
        self.assertEqual(json.loads(self.a.file.read_text())['status'], 'unconfirmed')

    async def test_interruption_after_guard(self):
        await self.ready()
        def interruption():
            raise TimeoutError()
        self.b.client.after = interruption
        await self.b.send('confirm')
        self.assertEqual(self.b.snapshot['status'], 'unconfirmed')
        self.assertEqual(self.b.client.sent.count(b'\xae'), 1)
        self.assertEqual(json.loads(self.b.file.read_text())['status'], 'unconfirmed')
        self.b.recv(notice(7, 4))
        self.assertEqual(self.b.snapshot.get('late_evidence'), 'cancelled_notice')
        self.assertEqual(self.b.snapshot['status'], 'unconfirmed')

    async def test_zone_reuse_without_owner_is_not_authorized(self):
        self.a.client.before = lambda: setattr(self.a.client.zone, 'envelope', struct.pack('<IB', 123, 1))
        with self.assertRaises(ProtocolError):
            await self.a.send('invite')
        self.assertFalse(self.a.client.sent)
        self.assertFalse(self.a.snapshot['allowed'])

    async def test_terminal_wins_over_drain_error_and_late_duplicate(self):
        await self.ready()
        def on_drain():
            self.b.recv(b'\x85\4\1' + wire_item())
            self.b.recv(balance(395))
            self.b.recv(notice(9, 4))
            raise OSError()
        self.b.client.after = on_drain
        await self.b.send('confirm')
        self.assertEqual(self.b.snapshot['status'], 'confirmed')
        self.b.recv(b'\xaa\x09')
        self.assertEqual(self.b.snapshot['status'], 'confirmed')
        self.assertFalse(self.b.snapshot['locked'])

    async def test_declined_settlement(self):
        await self.ready()
        await self.b.send('confirm')
        self.b.recv(notice(10, 4))
        self.assertEqual(self.b.snapshot['status'], 'rejected')
        self.assertFalse(self.b.snapshot['locked'])
        self.assertEqual(json.loads(self.b.file.read_text())['status'], 'rejected')

    async def test_limits_wrong_role_and_full_bag(self):
        self.a.social_allowed_names = frozenset()
        with self.assertRaises(ValueError):
            await self.a.send('invite')
        self.a.social_allowed_names = self.b.social_allowed_names
        for change in ({'entry_generation': True}, {'epoch': 4}, {'uid': 123},
                       {'peer': dict(self.a.binding, entry_generation=True)}):
            with self.assertRaises(ValueError):
                await self.a.send('invite', **change)
        self.b.world['inventory']['pocket'] = {str(i): item(i, 189) for i in range(80)}
        await self.start()
        for change in (dict(slot=True), dict(count=0), dict(expected_item=item(code=189)),
                       dict(expected_item=dict(item(), option=False))):
            args = dict(slot=7, count=1, expected_item=item())
            with self.assertRaises(ValueError):
                await self.a.send('item', **{**args, **change})
        await self.a.send('item', slot=7, count=1, expected_item=item())
        self.broadcast(offer(4))
        self.assertEqual(self.b.snapshot['allowed'], ['cancel'])
        self.assertEqual(self.b.snapshot['reason'], '背包已满，请取消交易后整理')
        self.assertEqual(self.a.snapshot['reason'], '')
        self.assertEqual(self.b.snapshot['status'], 'conflict')
        self.assertFalse(self.b.file.exists())
        with self.assertRaises(ValueError):
            await self.b.send('confirm')
        with self.assertRaises(ValueError):
            await self.b.send('ready')
        with self.assertRaises(ValueError):
            self.b.check_player_trade_idle()

    async def test_split_and_merge_stack_receipts(self):
        self.a.world['inventory']['pocket']['7'] = item(7, 4370, 11)
        self.b.world['inventory']['pocket']['2'] = item(2, 4370, 5)
        await self.start()
        await self.a.send('item', slot=7, expected_item=item(7, 4370, 11), count=1)
        self.broadcast(offer(4, 4370, 1))
        for host in (self.a, self.b):
            await host.send('ready')
            host.recv(notice(4, host.other))
            await host.send('confirm')
        self.a.recv(b'\x85\7\1' + wire_item(4370, 10))
        self.b.recv(b'\x85\2\1' + wire_item(4370, 6))
        for host in (self.a, self.b):
            host.recv(notice(9, host.other))
            self.assertEqual(host.snapshot['status'], 'confirmed')

    async def test_peer_leaves_or_disabled_mid_action(self):
        del self.c.social_allowed_names
        with self.assertRaises(ValueError):
            await self.c.send('invite')
        self.c.recv(notice(3, 7))
        self.assertFalse(self.c.events)
        await self.ready()
        del self.a.world['entities']['3:7']
        self.a.recv(b'\x6e')
        self.a.introduce(generation=18)
        self.assertEqual(self.a.snapshot['status'], 'unconfirmed')
        with self.assertRaises(ValueError):
            await self.a.send('confirm')
        self.assertNotIn(b'\xae', self.a.client.sent)

    async def test_concurrent_confirm_sends_once_and_rejects_wrong_evidence(self):
        await self.ready()
        commands = [self.b.player_trade(self.b.command('confirm')) for _ in range(2)]
        results = await asyncio.gather(*commands, return_exceptions=True)
        self.assertEqual(sum(isinstance(r, ValueError) for r in results), 1)
        self.assertEqual(self.b.client.sent.count(b'\xae'), 1)
        self.b.recv(balance(399))
        self.b.recv(notice(8, 4))
        self.assertEqual(self.b.snapshot['status'], 'unconfirmed')
        self.assertEqual(json.loads(self.b.file.read_text())['status'], 'unconfirmed')

    async def test_journal_failure_prevents_final_send(self):
        await self.ready()
        self.a.file.write_text('{}')
        with self.assertRaises(ProtocolError):
            await self.a.send('confirm')
        self.assertNotIn(b'\xae', self.a.client.sent)
        self.assertEqual(self.a.snapshot['status'], 'unconfirmed')
        self.a.recv(notice(7, 7))
        self.assertNotIn('late_evidence', self.a.snapshot)
        with self.assertRaises(ValueError):
            Host(self.root, 4)

    async def test_incomplete_or_ambiguous_noncompletion_remains_locked(self):
        await self.ready()
        for host in (self.a, self.b):
            await host.send('confirm')
        self.b.recv(b'\x85\4\1' + wire_item())
        self.b.recv(notice(7, 4))
        self.a.world['player']['gold'] -= 1
        self.a.recv(notice(8, 7))
        for host in (self.a, self.b):
            self.assertEqual(host.snapshot['status'], 'unconfirmed')
            self.assertTrue(host.snapshot['locked'])
            self.assertEqual(json.loads(host.file.read_text())['status'], 'unconfirmed')

    async def test_directory_sync_failure_stays_blocked_even_after_context_invalidation(self):
        from unittest.mock import patch
        import os

        await self.ready()
        sync = os.fsync
        calls = 0

        def fail_after_replace(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError('directory sync')
            return sync(fd)

        with patch('durable_json_store.os.fsync', side_effect=fail_after_replace):
            with self.assertRaises(ProtocolError):
                await self.a.send('confirm')
        self.assertEqual(calls, 2)
        self.assertNotIn(b'\xae', self.a.client.sent)
        self.a.invalidate_player_trade()
        self.assertTrue(self.a.snapshot['locked'])
        self.a.reset_player_trade_entry()
        with self.assertRaises(ValueError):
            self.a.check_player_trade_idle()
        self.assertEqual(self.a.snapshot['status'], 'unconfirmed')
        self.assertNotIn('matches_preimage', self.a.snapshot)
        restarted = Host(self.root, 4)
        self.assertEqual(restarted.snapshot['status'], 'unconfirmed')

    async def test_terminal_marker_alone_cannot_unlock_corrupt_evidence(self):
        await self.ready()
        await self.a.send('confirm')
        damaged = self.a._trade_store.value
        damaged.update(status='confirmed', after=deepcopy(damaged['before']))
        self.a.file.write_text(json.dumps(damaged))
        with self.assertRaises(ValueError):
            Host(self.root, 4)


class BridgeExchange(unittest.IsolatedAsyncioTestCase):
    async def test_guard_real_packet_routing_and_diagnostic_redaction(self):
        from unittest.mock import patch
        import bridge
        import standalone
        from test_remote_presence import introduction

        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for module in (bridge, standalone):
            self.enterContext(patch.object(module, 'RUNTIME', root))
        self.enterContext(patch.object(standalone, 'WEB', root))
        b = standalone.StandaloneBridge()
        b.social_allowed_names = frozenset(('East', 'West'))
        b.client = Client()
        b.client.characters, b.client.character = [], {'pets': [], 'name': 'West', 'slot': 0, 'type': 0}
        b.epoch = b.entry_generation = 1
        row = bytearray(106)
        struct.pack_into('<13sxHBBHI', row, 0, b'West', 57, 20, 30, 8, 400)
        struct.pack_into('<HHH', row, 71, 10, 0, 10)
        await b.on_packet(struct.pack('<BIH', 0x66, 100, 4) + row + bytes(7), 100)
        await b.on_packet(b'\x68\1\7' + wire_item() + b'\0', 101)
        peer = introduction(0x6b, owner=7, name='East')
        await b.on_packet(peer[:10] + struct.pack('<IB', 123456789, 2) + peer[15:], 102)
        b.world['pets_snapshot_complete'] = True
        b.ready, b.phase = True, 'online'

        async def send(action, **extra):
            s = b.state()['player_trade']
            if action in ('ready', 'confirm'):
                extra['expected'] = dict(mine=s['mine'], theirs=s['theirs'])
            return await b.api_post('/api/player-trade', dict(
                revision=s['revision'], epoch=s['epoch'], entry_generation=s['entry_generation'],
                request_id='example-' + action, action=action,
                peer=peer_binding(b.world['entities']['3:7']), **extra))

        await send('invite')
        await b.on_packet(notice(0, 7), 103)
        await b.on_packet(notice(1, 7), 104)
        with self.assertRaisesRegex(ValueError, '交易'):
            await b.api_post('/api/shop/buy', {})
        await send('item', slot=7, count=1, expected_item=item())
        await b.on_packet(offer(4), 105)
        await b.on_packet(gold(7, 5), 106)
        await send('ready')
        await b.on_packet(notice(4, 7), 107)
        await send('confirm')
        await b.on_packet(b'\x85\7\0', 108)
        await b.on_packet(balance(405), 109)
        await b.on_packet(notice(9, 7), 110)
        self.assertEqual(b.state()['player_trade']['status'], 'confirmed')
        self.assertEqual(b.world['player']['gold'], 405)
        self.assertEqual(b.world['inventory']['pocket'], {})
        self.assertEqual([v[0] for v in b.client.sent], [0xa8, 0xab, 0xad, 0xae])
        b.emit('snapshot', state=b.state())
        self.assertNotIn('player_trade', b.log.read_text())
        self.assertNotIn('example-confirm', b.log.read_text())
        self.assertNotIn('123456789', json.dumps(b.events))


class StandalonePair(unittest.IsolatedAsyncioTestCase):
    """Real dispatchers and independent temporary stores, synthetic zone traffic."""
    names = ('West', 'East', 'North')
    actors = (4, 7, 8)
    slots = (21, 6, 1)
    uid = (2345601, 2345602, 2345603)

    async def asyncSetUp(self):
        from unittest.mock import patch
        import standalone

        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(standalone, 'WEB', self.root))
        self.counter = 0
        self.a, self.b, self.c = [await self.enter(i) for i in range(3)]

    async def enter(self, i, *, restart=False, settled=False, gateway=None):
        import bridge
        import standalone
        from unittest.mock import patch
        from test_remote_presence import introduction

        runtime = self.root / self.names[i]
        with patch.object(bridge, 'RUNTIME', runtime), patch.object(standalone, 'RUNTIME', runtime):
            host = (gateway or standalone.StandaloneBridge)()
        host.social_allowed_names = frozenset(self.names)
        host.client = Client()
        host.client.zone.envelope = struct.pack('<IB', self.uid[i], 0)
        host.client.characters = []
        host.client.character = dict(name=self.names[i], pets=[], slot=0, type=0)
        host.epoch = host.entry_generation = 2 if restart else 1
        funds = (409, 391, 400) if settled else (400, 400, 400)
        stacks = (10, 14, 3) if settled else (11, 13, 3)
        row = bytearray(106)
        struct.pack_into('<13sxHBBHI', row, 0, self.names[i].encode(), 57, 20, 30, 8, funds[i])
        struct.pack_into('<HHH', row, 71, 10, 0, 10)
        offset = 10 if restart else 0
        await host.on_packet(struct.pack('<BIH', 0x66, 100, self.actors[i] + offset)
                             + row + bytes(7), 100)
        await host.on_packet(bytes((0x68, 1, self.slots[i])) + wire_item(4370, stacks[i]) + b'\0', 101)
        for j in range(3):
            if j != i:
                intro = introduction(0x6b, owner=self.actors[j] + offset, name=self.names[j])
                await host.on_packet(intro[:10] + struct.pack('<IB', self.uid[j], 0) + intro[15:], 102)
        host.ready, host.phase = True, 'online'
        return host

    def command(self, host, action, **extra):
        self.counter += 1
        s = host.state()['player_trade']
        if action in ('ready', 'confirm'):
            extra['expected'] = dict(mine=s['mine'], theirs=s['theirs'])
        key = '3:7' if host is self.a else '3:4'
        return dict(revision=s['revision'], epoch=s['epoch'], entry_generation=s['entry_generation'],
                    request_id='pair-' + str(self.counter), action=action,
                    peer=peer_binding(host.world['entities'][key]), **extra)

    async def send(self, host, action, **extra):
        return await host.api_post('/api/player-trade', self.command(host, action, **extra))

    async def broadcast(self, body):
        for host in (self.a, self.b):
            await host.on_packet(body, 110)

    async def open(self, *, reverse=False, reject=False):
        sender, recipient = (self.b, self.a) if reverse else (self.a, self.b)
        peer, own = (4, 7) if reverse else (7, 4)
        await self.send(sender, 'invite')
        await sender.on_packet(notice(0, peer), 103)
        await recipient.on_packet(notice(3, own), 103)
        if reject:
            await self.send(recipient, 'reject')
            await sender.on_packet(notice(5, peer), 104)
            return
        await self.send(recipient, 'accept')
        await self.a.on_packet(notice(1, 7), 104)
        await self.b.on_packet(notice(1, 4), 104)

    async def test_third_inviter_busy_without_displacing_empty_pair(self):
        await self.open()
        pair = (self.a, self.b)
        before = [h.state()['player_trade'] for h in pair]
        for h in pair:
            self.assertNotIn('ready', h.state()['player_trade']['allowed'])
            cmd = self.command(h, 'invite')
            cmd['peer'] = peer_binding(h.world['entities']['3:8'])
            with self.assertRaises(ValueError):
                await h.api_post('/api/player-trade', cmd)
            with self.assertRaises(ValueError):
                await self.send(h, 'ready')
            self.assertEqual(len(h.client.sent), 1)
        await self.send(self.c, 'invite')
        await self.c.on_packet(notice(5, 4), 105)
        refused = self.c.state()['player_trade']
        self.assertEqual(refused['status'], 'rejected')
        self.assertEqual(refused['reason'], '对方忙或拒绝交易')
        self.assertFalse(refused['locked'])
        self.assertEqual(refused['allowed'], ['invite'])
        for key in ('mine', 'theirs'):
            self.assertEqual(refused[key], dict(gold=0, items=[]))
        for packet in (offer(4, 4370, 1), gold(7, 9), notice(4, 7)):
            await self.c.on_packet(packet, 106)
        self.assertEqual(self.c.state()['player_trade'], refused)
        self.assertEqual(len(self.c.client.sent), 1)
        self.assertEqual([h.state()['player_trade'] for h in pair], before)
        await self.send(self.a, 'cancel')
        await self.b.on_packet(notice(7, 4), 107)
        self.assertEqual([h.state()['player_trade']['status'] for h in pair],
                         ['cancel_sent', 'cancelled'])
        for h in (*pair, self.c):
            self.assertIsNone(h._trade_store.value)

    async def quote(self, price, *, reverse=False):
        await self.open(reverse=reverse)
        await self.send(self.a, 'item', slot=21, count=1, expected_item=item(21, 4370, 11))
        await self.broadcast(offer(4, 4370, 1))
        await self.send(self.b, 'gold', gold=price, expected_gold=400)
        await self.broadcast(gold(7, price))

    async def ready(self):
        await self.quote(9)
        for host in (self.a, self.b):
            await self.send(host, 'ready')
        await self.a.on_packet(notice(4, 7), 111)
        await self.b.on_packet(notice(4, 4), 111)

    async def confirm_pair(self):
        await self.ready()
        for host in (self.a, self.b):
            await self.send(host, 'confirm')
            self.assertEqual(host._trade_store.value['status'], 'unconfirmed')
        await self.a.on_packet(b'\x85\x15\1' + wire_item(4370, 10), 112)
        await self.b.on_packet(b'\x85\6\1' + wire_item(4370, 14), 112)
        await self.a.on_packet(balance(409), 113)
        await self.b.on_packet(balance(391), 113)

    async def check_third_party(self):
        # Even misdelivered quote/settlement packets cannot create a session.
        for packet in (offer(4, 4370, 1), gold(7, 9), notice(4, 7), notice(9, 7)):
            await self.c.on_packet(packet, 114)
        state = self.c.state()['player_trade']
        self.assertEqual(state['status'], 'idle')
        self.assertIsNone(state['peer'])
        self.assertIsNone(self.c._trade_store.value)
        self.assertFalse(self.c.client.sent)
        self.assertFalse(any(e['type'] == 'player_trade' for e in self.c.events))
        self.assertNotIn('pair-', json.dumps(self.c.events))

    async def check_blocked(self, host):
        for gate in (host.check_shop_idle, host.check_skill_idle, host.check_storage_shared_idle,
                     host._hero_revival_other_idle, host._starter_reward_other_idle,
                     host._pet_revive_other_idle):
            with self.assertRaisesRegex(ValueError, '交易'):
                gate()
        with self.assertRaisesRegex(ValueError, '交易'):
            host.check_storage_shared_idle(trade_owner=object())
        for path in ('/api/inventory/transfer', '/api/storage/gold', '/api/shop/buy'):
            with self.assertRaisesRegex(ValueError, '交易'):
                await host.api_post(path, {})

    async def test_reprice_cancel_reopen_settle_and_independent_reentry(self):
        from trade_reconciliation import reconcile_trade

        await self.open(reverse=True, reject=True)
        self.assertEqual(self.b.player_trade_snapshot()['status'], 'rejected')
        await self.open()
        await self.send(self.b, 'cancel')
        await self.a.on_packet(notice(7, 7), 105)
        self.assertEqual(self.a.player_trade_snapshot()['status'], 'cancelled')
        await self.quote(5, reverse=True)
        await self.send(self.a, 'ready')
        await self.send(self.b, 'gold', gold=7, expected_gold=400)
        await self.broadcast(gold(7, 7))
        self.assertEqual(self.a.player_trade_snapshot()['status'], 'conflict')
        with self.assertRaises(ValueError):
            await self.send(self.a, 'confirm')
        await self.send(self.a, 'cancel')
        await self.b.on_packet(notice(7, 4), 111)
        self.assertEqual(self.a.player_trade_snapshot()['status'], 'cancel_sent')
        self.assertEqual(self.b.player_trade_snapshot()['status'], 'cancelled')
        for host in (self.a, self.b):
            self.assertIsNone(host._trade_store.value)
            self.assertNotIn(b'\xae', host.client.sent)
        await self.confirm_pair()
        for host, peer in ((self.a, 7), (self.b, 4)):
            await host.on_packet(notice(9, peer), 114)
            self.assertEqual(host.player_trade_snapshot()['status'], 'confirmed')
            self.assertIsNone(host._trade_timer)
            host.set_phase('offline')
        a, b = [await self.enter(i, restart=True, settled=True) for i in (0, 1)]
        report = reconcile_trade(a._trade_store.value, b._trade_store.value,
                                 a.world, b.world, independent_reentry=True)
        self.assertEqual(report['status'], 'confirmed')
        self.assertEqual([x['gold_delta'] for x in report['sides']], [9, -9])
        self.assertEqual(report['net_gold_loss'], 0)
        await self.check_third_party()

    async def test_last_confirmation_loses_http_response_but_not_zone_receipt(self):
        import sys
        from unittest.mock import patch
        with patch.object(sys, 'path', [str(_paths.ROOT/'tests/browser'), *sys.path]):
            from interrupt_trade_reply import InterruptedTradeReply
        self.a = await self.enter(0, gateway=InterruptedTradeReply)
        await self.ready()
        await self.send(self.b, 'confirm')
        stale = self.command(self.a, 'confirm')
        with self.assertRaises(ConnectionAbortedError):
            await self.a.api_post('/api/player-trade', stale)
        self.assertTrue(self.a.fired)
        self.assertEqual(self.a._trade_store.value['status'], 'unconfirmed')
        with self.assertRaises(ValueError):
            await self.a.api_post('/api/player-trade', stale)
        for host, peer, slot, count, funds in ((self.a, 7, 21, 10, 409), (self.b, 4, 6, 14, 391)):
            await host.on_packet(bytes([0x85, slot, 1]) + wire_item(4370, count), 112)
            await host.on_packet(balance(funds), 113)
            await host.on_packet(notice(9, peer), 114)
            self.assertEqual(host._trade_store.value['status'], 'confirmed')
            self.assertEqual(host.client.sent.count(b'\xae'), 1)
            self.assertIsNone(host._trade_timer)
        await self.check_third_party()

    async def test_peer_offline_before_second_ae_preserves_first_preimage(self):
        await self.ready()
        stale = self.command(self.b, 'confirm')
        await self.send(self.a, 'confirm')
        prior = self.a._trade_store.value
        self.assertEqual(prior['before']['inventory']['pocket']['21'], item(21, 4370, 11))
        self.assertEqual(prior['before']['gold'], 400)
        self.assertEqual(prior['theirs']['gold'], 9)
        self.b.set_phase('offline')
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/player-trade', stale)
        self.assertNotIn(b'\xae', self.b.client.sent)
        self.assertIsNone(self.b._trade_store.value)
        await self.a.on_packet(struct.pack('<BH', 0x6d, 3 << 13 | 7 << 3 | 3), 112)
        await self.a.on_packet(notice(7, 7), 113)
        self.assertEqual(self.a.player_trade_snapshot()['status'], 'unconfirmed')
        self.assertNotIn('matches_preimage', self.a.player_trade_snapshot())
        await self.check_blocked(self.a)
        self.a.set_phase('offline')
        offline = self.a.player_trade_snapshot()
        self.assertTrue(offline['locked'])
        self.assertIsNone(offline['request_id'])
        self.assertIsNone(offline['peer'])
        a, b = [await self.enter(i, restart=True) for i in (0, 1)]
        self.assertEqual(a._trade_store.value, prior)
        self.assertTrue(a.player_trade_snapshot()['matches_preimage'])
        self.assertEqual(a.player_trade_snapshot()['asset_changes'],
                         dict(gold_delta=0, pocket_changes=0, equipment_changes=0))
        self.assertEqual(a.player_trade_snapshot()['allowed'], [])
        self.assertEqual(b.player_trade_snapshot()['status'], 'idle')
        await self.check_blocked(a)
        self.assertFalse(a.client.sent or b.client.sent)
        await self.check_third_party()

    async def test_one_missing_terminal_late_notice_and_reentry_never_unlock(self):
        from trade_reconciliation import reconcile_trade

        await self.confirm_pair()
        await self.b.on_packet(notice(9, 4), 114)
        timer = self.a._trade_timer
        self.assertIsNotNone(timer)
        self.assertEqual(self.a.player_trade_snapshot()['status'], 'confirming')
        self.a._trade_expire(self.a._trade_context, self.a._trade)
        self.assertTrue(timer.cancelled())
        self.assertEqual(self.a.player_trade_snapshot().get('late_evidence'), 'assets_only')
        await self.a.on_packet(notice(9, 7), 115)
        self.assertEqual(self.a.player_trade_snapshot()['status'], 'unconfirmed')
        self.assertEqual(self.a.state()['player_trade']['late_evidence'], 'settled_notice')
        self.a.ready = False
        self.assertNotIn('late_evidence', self.a.player_trade_snapshot())
        self.a.ready = True
        for host in (self.b, self.c):
            self.assertNotIn('late_evidence', host.state()['player_trade'])
        self.assertEqual(self.b.player_trade_snapshot()['status'], 'confirmed')
        for host in (self.a, self.b):
            host.set_phase('offline')
        a, b = [await self.enter(i, restart=True, settled=True) for i in (0, 1)]
        self.assertFalse(a.player_trade_snapshot()['matches_preimage'])
        self.assertNotIn('late_evidence', a.player_trade_snapshot())
        self.assertEqual(a.state()['player_trade']['asset_changes'],
                         dict(gold_delta=9, pocket_changes=1, equipment_changes=0))
        for host in (self.a, self.b, b, self.c):
            self.assertNotIn('asset_changes', host.player_trade_snapshot())
        a.world['pets_snapshot_complete'] = False
        self.assertNotIn('asset_changes', a.player_trade_snapshot())
        a.world['pets_snapshot_complete'] = True
        a.ready = False
        self.assertNotIn('asset_changes', a.player_trade_snapshot())
        a.ready = True
        report = reconcile_trade(a._trade_store.value, b._trade_store.value,
                                 a.world, b.world, independent_reentry=True)
        self.assertEqual(report['status'], 'unknown')
        self.assertTrue(all(side['matches_offer'] for side in report['sides']))
        await self.check_blocked(a)
        self.assertFalse(a.client.sent or b.client.sent)
        await self.check_third_party()

    async def test_timeout_callback_only_latches_uncertainty(self):
        from unittest.mock import patch

        await self.ready()
        await self.check_blocked(self.a)
        expired = asyncio.Event()
        expire = self.a._trade_expire

        def callback(context, flow):
            expire(context, flow)
            expired.set()

        with patch('player_trade_session.SETTLEMENT_TIMEOUT', 0), patch.object(
                self.a, '_trade_expire', callback):
            await self.send(self.a, 'confirm')
            await asyncio.wait_for(expired.wait(), timeout=1)
        self.assertEqual(self.a._trade_store.value['status'], 'unconfirmed')
        self.assertEqual(self.a.player_trade_snapshot()['status'], 'unconfirmed')
        self.assertIsNone(self.a._trade_timer)
        self.assertEqual(self.a.client.sent.count(b'\xae'), 1)
        with self.assertRaises(ValueError):
            await self.send(self.a, 'confirm')
        await self.check_blocked(self.a)

    def assert_private_lock(self, host):
        s = host.state()['player_trade']
        self.assertEqual(s['status'], 'unconfirmed')
        self.assertTrue(s['locked'])
        self.assertEqual(s['allowed'], [])
        self.assertIsNone(s['peer'])
        self.assertIsNone(s['request_id'])
        for key in ('late_evidence', 'matches_preimage', 'asset_changes'):
            self.assertNotIn(key, s)
        for key in ('mine', 'theirs'):
            self.assertEqual(s[key], dict(items=[], gold=0))
        self.assertNotIn('pair-', json.dumps(s))
        with self.assertRaises(ValueError):
            host.check_player_trade_idle()

    async def test_private_view_does_not_expose_stale_terminal_or_late_notice(self):
        await self.confirm_pair()
        self.a._trade_expire(self.a._trade_context, self.a._trade)
        for h, peer in ((self.a, 7), (self.b, 4)):
            await h.on_packet(notice(9, peer), 114)
        late = self.a.player_trade_snapshot()
        confirmed = self.b.player_trade_snapshot()
        self.assertEqual(late['late_evidence'], 'settled_notice')
        self.assertEqual(confirmed['status'], 'confirmed')
        for h, saved, index in ((self.a, late, 0), (self.b, confirmed, 1)):
            names = h.social_allowed_names
            h.social_allowed_names = {self.names[index]}
            if h is self.a:
                self.assert_private_lock(h)
            else:
                masked = h.state()['player_trade']
                self.assertEqual(masked['status'], 'idle')
                self.assertIsNone(masked['peer'])
                self.assertIsNone(masked['request_id'])
                self.assertEqual(masked['allowed'], ['invite'])
                self.assertFalse(masked['locked'])
                for key in ('mine', 'theirs'):
                    self.assertEqual(masked[key], dict(items=[], gold=0))
            h.social_allowed_names = names
            self.assertEqual(h.player_trade_snapshot(), saved)
        await self.check_third_party()

    async def test_disabled_party_cannot_see_active_trade_or_recovery(self):
        await self.ready()
        a = self.a
        before = a.player_trade_snapshot()
        names = a.social_allowed_names
        for allowed in (None, set(), {self.names[0]}, {self.names[1]}, list(names)):
            with self.subTest(allowed=allowed):
                a.social_allowed_names = allowed
                self.assert_private_lock(a)
        a.social_allowed_names = names
        self.assertEqual(a.player_trade_snapshot(), before)
        await self.send(a, 'confirm')
        record = a._trade_store.value
        a.ready = False
        self.assert_private_lock(a)
        a.set_phase('offline')
        b = await self.enter(0, restart=True)
        self.assertTrue(b.player_trade_snapshot()['matches_preimage'])
        b.ready = False
        self.assert_private_lock(b)
        b.ready = True
        for allowed in (None, set(), {self.names[0]}, {self.names[1]}):
            with self.subTest(reentry=allowed):
                b.social_allowed_names = allowed
                self.assert_private_lock(b)
        b.social_allowed_names = names
        self.assertTrue(b.player_trade_snapshot()['matches_preimage'])
        self.assertEqual(b._trade_store.value, record)
        self.assertFalse(b.client.sent)
        await self.check_third_party()

    async def test_different_character_cannot_see_pending_preimage_or_bypass_lock(self):
        await self.ready()
        await self.send(self.a, 'confirm')
        prior = self.a._trade_store.value
        self.a.set_phase('offline')
        self.a.world['player']['name'] = 'Alternate'
        self.a.client.character.update(name='Alternate', slot=1)
        self.a.client.zone.envelope = struct.pack('<IB', self.uid[0], 1)
        self.a.reset_player_trade_entry()
        self.a.world['pets_snapshot_complete'] = True
        self.a.ready, self.a.phase = True, 'online'
        s = self.a.player_trade_snapshot()
        self.assertEqual(s['status'], 'unconfirmed')
        self.assertIsNone(s['peer'])
        self.assertIsNone(s['request_id'])
        self.assertNotIn('matches_preimage', s)
        self.assertNotIn('asset_changes', s)
        self.assertEqual(s['mine'], dict(items=[], gold=0))
        self.assertEqual(s['theirs'], dict(items=[], gold=0))
        self.assertEqual(s['allowed'], [])
        self.assertEqual(self.a._trade_store.value, prior)
        with self.assertRaisesRegex(ValueError, '交易'):
            await self.a.api_post('/api/storage/gold', {})
