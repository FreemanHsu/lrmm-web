"""Offline 111/281 fare tests, in-memory writer and a private temporary ledger."""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import _paths
from client import ProtocolError
from dialogs import DialogSession
from fare_session import FareSession, TRIP
from npc import npc_dialog
from test_region_travel import arrived, fixture


ROUTE = SimpleNamespace(source='111', resource=281, npc_cell=(133, 89), candidate=5,
                        destination='057', bounds=(155, 158, 99, 104))
B0 = b'\xb0'
B1 = b'\xb1\x01' + bytes(4) + struct.pack('<H', 20168) + bytes(5)
PAY = bytes.fromhex('a6 0700 0500')


def menu(name):
    # Take just the branch IDs and menu text. Replace the greeting's addressee
    # before encoding a synthetic A7 for the test's local entity index.
    steps = json.loads((_paths.ROOT / 'docs/evidence/t019-npc-live.json').read_text())['steps']
    page = next(d for row in steps if (d := row['npc_session']['dialog']) and d['resource'] == 281)
    parts = [(i['id'], i['text']) for i in page['items']]
    parts[0] = (parts[0][0], name + '：' + parts[0][1].split('：', 1)[1])
    return npc_dialog(bytes((0xa7, 7, 0, len(parts))) + b''.join(
        struct.pack('<H', i) + text.encode('gb18030') + b'\x00' for i, text in parts))


def host():
    h, _ = fixture(ROUTE)
    h.dialog_session = d = DialogSession()
    d.request('talk', 7, 281)
    d.fare_speaker = ('talk', 26)
    d.receive(menu(h.world['player']['name']), 281)
    h.seen = {0x66, 0x68}
    h.world['player']['gold'] = 1437
    item = dict(slot=4, item=170, count=1, duration=0, option=0,
                option_level=0, synergy=0, synergy_level=0)
    h.world.update(inventory=dict(pocket={'4': item}, equipment={}),
                   pets_snapshot_complete=True, skills_snapshot_complete=True)
    h.request_lock = asyncio.Lock()
    h._owner_pet_current = lambda: True
    h.check_skill_idle = h.check_shop_idle = h.publish_dialog = lambda: None
    h.sent, h.events, h.timers = [], [], []
    h.task = h.timers.append
    h.emit = lambda kind, **kw: h.events.append((kind, kw))

    async def write(body, guard):
        if not guard():
            raise ProtocolError('synthetic guard refused')
        h.sent.append(body)
    h.client.send_guarded = write
    return h


def land(h, gold=937, *, cross_zone=False):
    inventory, zone = deepcopy(h.world['inventory']), h.client.zone
    arrived(h, ROUTE)
    if not cross_zone:
        h.client.zone = zone
    h.world.update(inventory=inventory, pets_snapshot_complete=True, skills_snapshot_complete=True)
    h.world['player']['gold'] = gold
    h.dialog_session = DialogSession()


class FareTests(unittest.IsolatedAsyncioTestCase):
    def setup_trip(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name).resolve() / 'fare.json'
        h, fare = host(), FareSession(path)
        self.addCleanup(lambda: [t.close() for t in h.timers])
        self.assertEqual(TRIP.layer, 253)
        offer = fare.view(h)['fare_candidate']
        self.assertEqual(offer, dict(epoch=4, entry_generation=6, npc_key='5:7', resource=281,
                                    revision=1, choice=5, gold=1437, price=500, ring_slot=4,
                                    ring=h.world['inventory']['pocket']['4'], destination='057', layer=253))
        return h, fare, dict(epoch=4, request_id='fare-1', expected=offer), path

    async def test_offer_invalidation_is_read_only(self):
        for change in (
            lambda h: h.dialog_session.close(),
            lambda h: delattr(h.dialog_session, 'fare_speaker'),
            lambda h: h.dialog_session.dialog['items'][2].update(text='other'),
            lambda h: h.dialog_session.dialog['options'].reverse(),
            lambda h: h.dialog_session.dialog['items'][1].update(text_encoding_valid=False),
            lambda h: h.dialog_session.requests['talk'].update(choice=5),
            lambda h: setattr(h.dialog_session, 'fare_speaker', ('stale', 26)),
            lambda h: h.world['entities']['5:7'].update(entry_generation=27),
            lambda h: h.world['player'].update(gold=499),
            lambda h: h.world['inventory']['pocket']['4'].update(item=119),
            lambda h: h.world['inventory']['pocket']['4'].update(count=2),
            lambda h: h.world['inventory']['pocket']['4'].update(duration=1),
            lambda h: h.world['inventory']['pocket'].update({'5': dict(h.world['inventory']['pocket']['4'], slot=5)}),
            lambda h: h.world['inventory']['pocket'].clear(),
            lambda h: h.seen.discard(0x68),
            lambda h: h.world.update(skills_snapshot_complete=False),
            lambda h: setattr(h, '_owner_pet_current', lambda: False),
            lambda h: h.latest[0].update(position_requires_resync=True),
            lambda h: h.world['combat'].update(target='4:12'),
            lambda h: h.client.character.update(name='other'),
        ):
            h, fare, obj, path = self.setup_trip()
            change(h)
            with self.subTest(line=change.__code__.co_firstlineno):
                self.assertIsNone(fare.view(h)['fare_candidate'])
                with self.assertRaises(ValueError):
                    await fare.submit(h, obj)
                self.assertFalse(h.sent or path.exists())

    async def test_expected_fields_are_exact_and_dialog_id_cannot_be_reused(self):
        h, fare, obj, path = self.setup_trip()
        for bad in (dict(obj, request_id='talk'), dict(obj, price=500), dict(obj, epoch=True),
                    *(dict(obj, expected={**obj['expected'], **patch}) for patch in
                      (dict(ring_slot=4.0), dict(layer=254), dict(choice=6), dict(revision=2),
                       dict(price=0), dict(gold=1438), dict(ring={})))):
            with self.assertRaises(ValueError):
                await fare.submit(h, bad)
        self.assertFalse(h.sent or path.exists())

    async def test_recheck_during_writer_wait_never_reserves_or_writes(self):
        for change in (
            lambda h: h.world['player'].update(gold=1438),
            lambda h: h.world['inventory']['equipment'].update({'1': {}}),
            lambda h: h.world['inventory']['pocket']['4'].update(synergy=1),
            lambda h: h.world['map_collision'].update(revision=1),
            lambda h: h.latest[0].update(received_ms=555),
            lambda h: h.dialog_session.close(),
            lambda h: h.world['entities'].update({'5:7': dict(h.world['entities']['5:7'])}),
            lambda h: setattr(h.client, 'zone', object()),
            lambda h: setattr(h, 'ready', False),
        ):
            h, fare, obj, path = self.setup_trip()
            write = h.client.send_guarded

            async def delayed(body, guard):
                change(h)
                await write(body, guard)

            h.client.send_guarded = delayed
            with self.subTest(line=change.__code__.co_firstlineno), self.assertRaises(ValueError):
                await fare.submit(h, obj)
            self.assertFalse(h.sent or path.exists())

    async def test_reservation_precedes_only_write_and_duplicate_cannot_resend(self):
        h, fare, obj, path = self.setup_trip()
        write = h.client.send_guarded

        async def checked(body, guard):
            def reserve():
                ok = guard()
                self.assertEqual(json.loads(path.read_text())['operation']['status'], 'pending')
                self.assertFalse(h.sent)
                return ok
            await write(body, reserve)

        h.client.send_guarded = checked
        first, duplicate = await asyncio.gather(fare.submit(h, obj), fare.submit(h, deepcopy(obj)))
        self.assertEqual(first, duplicate)
        self.assertEqual(first['status'], 'pending')
        self.assertIsNone(h.dialog_session.dialog)
        self.assertEqual(h.sent, [PAY])
        first['status'] = 'confirmed'
        self.assertEqual(fare.view(h)['fare_operation']['status'], 'pending')
        with self.assertRaises(ValueError):
            await fare.submit(h, dict(obj, request_id='another'))
        with self.assertRaises(ValueError):
            await fare.submit(h, dict(obj, expected={}))
        self.assertEqual(h.sent, [PAY])

    async def test_valid_b0_b1_and_new_world_price_landing_and_inventory(self):
        for packet in (B0, B1):
            h, fare, obj, path = self.setup_trip()
            await fare.submit(h, obj)
            if packet == B0:
                fare.balance(h, 937)
                self.assertEqual(fare.record['operation']['status'], 'pending')
            fare.transition(h, packet)
            fare.phase(h, 'transitioning')
            self.assertEqual(fare.record['operation']['status'], 'transitioning')
            land(h, cross_zone=packet == B1)
            if packet == B1:
                h.transition['cell'][:] = [158, 104]
            fare.arrived(h)
            op = fare.view(h)['fare_operation']
            self.assertEqual((op['status'], op['after_gold']), ('confirmed', 937))
            self.assertTrue(op['charged'] and op['landed'] and op['ring_unchanged'])
            self.assertEqual(h.sent, [PAY])
            restarted = FareSession(path)
            restarted.check_idle()
            self.assertEqual(restarted.view(h)['fare_operation'], op)
            h.client.character['slot'] = 2
            self.assertIsNone(restarted.view(h)['fare_operation'])

    async def test_handoff_after_leave_only_in_same_transfer_once(self):
        for fault in ('none', 'repeat', 'epoch', 'old_zone', 'map'):
            h, fare, obj, path = self.setup_trip()
            await fare.submit(h, obj)
            fare.transition(h, B0)
            old, h.world = h.world, None
            h.phase, h.epoch = 'transitioning', 5
            h.transition = dict(previous_epoch=4, from_map='111')
            if fault == 'epoch': h.epoch += 1
            if fault == 'old_zone': h.client.zone = object()
            if fault == 'map': h.transition['from_map'] = '057'
            fare.transition(h, B1)
            if fault == 'repeat': fare.transition(h, B1)
            if fault == 'none':
                h.world, h.epoch, h.phase = old, 4, 'online'
                land(h, cross_zone=True)
                fare.arrived(h)
            self.assertEqual(fare.record['operation']['status'], 'confirmed' if fault=='none' else 'conflict')
            self.assertEqual(h.sent, [PAY])

    async def test_partial_or_wrong_arrival_evidence_cannot_confirm(self):
        for change in (
            lambda h: h.world['player'].update(gold=1437),
            lambda h: h.world['player'].update(gold=936),
            lambda h: h.transition.update(cell=[154, 99]),
            lambda h: h.transition['cell'].__setitem__(1, 105),
            lambda h: h.world['inventory']['pocket'].clear(),
            lambda h: h.world['inventory']['pocket']['4'].update(count=2),
            lambda h: h.world['inventory']['equipment'].update({'8': {}}),
            lambda h: h.transition.update(previous_epoch=3),
            lambda h: h.transition.update(previous_epoch=4.0),
            lambda h: h.transition.update(epoch=5.0),
            lambda h: h.transition['cell'].__setitem__(0, 156.5),
            lambda h: h.world['player'].update(cell=[155.0, 99]),
            lambda h: h.world['player'].update(gold=937.0),
            lambda h: h.transition.update(from_map='057'),
            lambda h: h.client.character.update(slot=0),
            lambda h: h.world['map_collision'].update(status='unavailable'),
        ):
            h, fare, obj, path = self.setup_trip()
            await fare.submit(h, obj)
            fare.balance(h, 937)
            fare.transition(h, B0)
            land(h)
            change(h)
            fare.arrived(h)
            with self.subTest(line=change.__code__.co_firstlineno):
                self.assertEqual(fare.record['operation']['status'], 'conflict')
                with self.assertRaises(ValueError):
                    FareSession(path).check_idle()
                self.assertEqual(h.sent, [PAY])

    async def test_bad_or_duplicate_transition_and_unexpected_balance_freeze(self):
        for event in (lambda f, h: f.transition(h, B0+B0),
                      lambda f, h: f.transition(h, B1[:-1]),
                      lambda f, h: f.transition(h, b'\xb1' + bytes(12)),
                      lambda f, h: (f.transition(h, B0), f.transition(h, B0)),
                      lambda f, h: f.balance(h, 936),
                      lambda f, h: f.arrived(h)):
            h, fare, obj, path = self.setup_trip()
            await fare.submit(h, obj)
            event(fare, h)
            fare.balance(h, 937)
            fare.transition(h, B0)
            land(h)
            fare.arrived(h)
            self.assertEqual(fare.record['operation']['status'], 'conflict')
            self.assertEqual(h.sent, [PAY])

    async def test_cancel_before_and_after_write(self):
        for after in (False, True):
            h, fare, obj, path = self.setup_trip()
            write, reached = h.client.send_guarded, asyncio.Event()

            async def blocked(body, guard):
                if after:
                    await write(body, guard)
                reached.set()
                await asyncio.Future()

            h.client.send_guarded = blocked
            task = asyncio.create_task(fare.submit(h, obj))
            await asyncio.wait_for(reached.wait(), 1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertEqual(h.sent, [PAY] if after else [])
            self.assertEqual(path.exists(), after)
            if after:
                self.assertEqual(FareSession(path).record['operation']['status'], 'unconfirmed')
                with self.assertRaises(ValueError):
                    fare.check_idle()
            else:
                fare.check_idle()

    async def test_pending_and_transitioning_remain_blocked_on_restart_or_disconnect(self):
        for transition in (False, True):
            h, fare, obj, path = self.setup_trip()
            await fare.submit(h, obj)
            if transition:
                fare.transition(h, B1)
            restarted = FareSession(path)
            with self.assertRaises(ValueError):
                restarted.check_idle()
            self.assertEqual((await restarted.submit(h, obj))['status'], 'unconfirmed')
            with self.assertRaises(ValueError):
                await restarted.submit(h, dict(obj, request_id='new'))
            fare.phase(h, 'offline')
            fare.balance(h, 937)
            land(h)
            fare.arrived(h)
            self.assertEqual(fare.record['operation']['status'], 'unconfirmed')
            self.assertEqual(h.sent, [PAY])

    async def test_timeout_never_retries_and_storage_failure_blocks_write(self):
        h, fare, obj, path = self.setup_trip()
        with patch.object(fare.store, 'write', side_effect=OSError('test')):
            with self.assertRaises(ValueError):
                await fare.submit(h, obj)
        self.assertFalse(h.sent or path.exists())
        await fare.submit(h, obj)
        with patch('fare_session.asyncio.sleep', return_value=None):
            await h.timers.pop()
        self.assertEqual(FareSession(path).record['operation']['status'], 'unconfirmed')
        self.assertEqual(h.sent, [PAY])


    async def test_corrupt_confirmation_never_unlocks_on_restart(self):
        h, fare, obj, path = self.setup_trip()
        await fare.submit(h, obj)
        fare.transition(h, B0)
        land(h)
        fare.arrived(h)
        good = json.loads(path.read_text())
        self.assertEqual(good['operation']['status'], 'confirmed')
        for change in (
            lambda r: r['operation'].pop('request_id'),
            lambda r: r['operation'].update(request_id=''),
            lambda r: r['operation'].update(extra=True),
            lambda r: r['operation'].update(charged=False),
            lambda r: r['operation'].update(after_gold=937.0),
            lambda r: r['before'].update(choice=6),
            lambda r: r['before'].update(resource=282),
            lambda r: r['before'].pop('revision'),
            lambda r: r['before'].update(extra=True),
            lambda r: r['owner'].__setitem__(0, True),
        ):
            bad = deepcopy(good)
            change(bad)
            path.write_text(json.dumps(bad))
            with self.subTest(line=change.__code__.co_firstlineno), self.assertRaises(ValueError):
                FareSession(path)

    async def test_concurrent_stale_store_cannot_pay_again(self):
        h, fare, obj, path = self.setup_trip()
        other = FareSession(path)
        second = host()
        self.addCleanup(lambda: [t.close() for t in second.timers])
        await fare.submit(h, obj)
        baseline = path.read_bytes()
        with self.assertRaises(ValueError):
            await other.submit(second, dict(obj, request_id='stale-writer'))
        self.assertEqual(h.sent, [PAY])
        self.assertEqual(second.sent, [])
        self.assertEqual(path.read_bytes(), baseline)
        self.assertTrue(other.store.faulted)
        with self.assertRaises(ValueError):
            other.check_idle()

    async def test_failure_to_persist_arrival_cannot_publish_success(self):
        h, fare, obj, path = self.setup_trip()
        await fare.submit(h, obj)
        fare.transition(h, B0)
        land(h)
        with patch.object(fare.store, 'write', side_effect=OSError('test')):
            fare.arrived(h)
        self.assertEqual(h.events[-1][1]['fare_operation']['status'], 'unconfirmed')
        self.assertEqual(FareSession(path).record['operation']['status'], 'unconfirmed')
        self.assertEqual(h.sent, [PAY])
