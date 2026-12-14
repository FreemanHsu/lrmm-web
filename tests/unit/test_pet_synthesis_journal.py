"""Crash windows in the real gateway with an isolated runtime and synthetic transport."""
import _paths
from copy import deepcopy
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import standalone
from pet_synthesis_journal import SynthesisJournal, digest
import test_pet_synthesis_execution_dispatch as fixture


class JournalTests(unittest.IsolatedAsyncioTestCase):
    base = fixture.SynthesisExecutionDispatchTests
    asyncSetUp = base.asyncSetUp
    asyncTearDown = base.asyncTearDown
    execute = base.execute
    execute_intent = base.execute_intent
    success_assets = base.success_assets
    open = base.open
    query = base.query

    @property
    def path(self):
        return standalone.RUNTIME / 'pet-synthesis-journal.json'

    def restart(self):
        fresh = standalone.StandaloneBridge()
        self.assertGreaterEqual(fresh.epoch, self.b.epoch)
        # StandaloneBridge.run increments the loaded high-water mark at login.
        fresh.epoch += 1
        fresh.advance_owned_epoch()
        fresh.world = deepcopy(self.b.world)
        fresh.client = SimpleNamespace(character=deepcopy(self.b.client.character), zone=object())
        fresh.reset_pet_synthesis_entry()
        return fresh

    async def test_checkpoint_precedes_transport_even_on_abrupt_restart(self):
        async def write(body, guard):
            self.assertFalse(self.path.exists())
            self.assertTrue(guard())
            self.assertFalse(guard())
            saved = SynthesisJournal(self.path).slots['0']
            self.assertEqual(saved['receipt']['status'], 'pending')
            self.assertEqual(saved['pets'], self.b.world['pets'])
            self.assertEqual(saved['assets'], self.b._pet_synthesis_assets())
            self.assertEqual(saved['intent'], self.execute_intent())
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
            child = self.restart()
            self.assertGreater(child.epoch, self.b.epoch)
            self.assertIsNone(child.pet_synthesis_operation_view())
            self.assertEqual(child.pet_synthesis_service_view()['recovery'],
                             dict(status='unknown', main_slot=0, sub_slot=1, fee=4000, gold_before=10000))
            for path in ('/api/pets/synthesis/execute','/api/player-trade','/api/move','/api/shop/purchase'):
                with self.assertRaisesRegex(ValueError, '上次合成结果待核'):
                    await child.api_post(path, {})
            self.sent.append(body)
        self.b.client.send_guarded = write
        await self.execute()
        self.assertEqual(sum(p[0] == 0xa0 for p in self.sent), 1)

    async def test_partial_effects_and_late_result_never_clear_restart_barrier(self):
        await self.execute()
        await self.success_assets()
        self.b.set_phase('reconnecting')
        saved = self.path.read_bytes()
        self.assertEqual(json.loads(saved)['slots']['0']['receipt']['status'], 'unconfirmed')
        await self.b.on_packet(fixture.a3(), 140)
        self.assertEqual(saved, self.path.read_bytes())
        child = self.restart()
        self.assertIsNone(child.pet_synthesis_service_view()['candidate'])
        with self.assertRaisesRegex(ValueError, '上次合成结果待核'):
            child.check_shop_idle()
        self.assertEqual(self.b.world['player']['gold'], 6000)

    async def test_other_slot_does_not_inherit_or_disclose_the_pending_pair(self):
        await self.execute()
        child = self.restart()
        child.client.character['slot'] = 1
        child.reset_pet_synthesis_entry()
        self.assertNotIn('recovery', child.pet_synthesis_service_view())
        self.assertIsNone(child.pet_synthesis_operation_view())
        child.client.character['slot'] = 0
        child.client.character['name'] = child.world['player']['name'] = 'another'
        self.assertEqual(child.pet_synthesis_service_view()['recovery'], {'status': 'unavailable'})

    async def test_confirmed_history_and_consumed_id_survive_restart(self):
        obj = self.execute_intent()
        await self.execute(obj)
        operation = self.b.pet_synthesis_execution_pending
        await self.success_assets()
        await self.b.on_packet(fixture.a3(), 126)
        child = self.restart()
        previous = child.pet_synthesis_operation_view()
        self.assertEqual((previous['prior_session'], previous['status'], previous['outcome']),
                         (True, 'confirmed', 'success'))
        self.assertNotIn('recovery', child.pet_synthesis_service_view())
        with self.assertRaises(ValueError):
            child.synthesis_journal.reserve(child, operation)
        self.assertEqual((await self.execute(obj))['status'], 'confirmed')
        self.assertEqual(sum(p[0] == 0xa0 for p in self.sent), 1)
        child.client.character['slot'] = 1
        child.reset_pet_synthesis_entry()
        self.assertIsNone(child.pet_synthesis_operation_view())

    async def test_tax_rejection_is_not_uncertain_or_paid(self):
        await self.execute()
        await self.b.on_packet(bytes.fromhex('a30000'), 125)
        fresh = self.restart()
        self.assertEqual(fresh.pet_synthesis_operation_view()['status'], 'rejected')
        self.assertNotIn('recovery', fresh.pet_synthesis_service_view())
        self.assertEqual(fresh.world['player']['gold'], 10000)

    async def test_paid_random_failure_survives_reload(self):
        await self.execute()
        for packet in (fixture.pet(0, level=17, dead=True), fixture.pet(1, level=17, sex=1, dead=True),
                       fixture.be(6000), fixture.a3(0, experience=14)):
            await self.b.on_packet(packet, 125)
        fresh = self.restart()
        op = fresh.pet_synthesis_operation_view()
        self.assertEqual((op['status'],op['outcome']), ('confirmed','failure'))
        self.assertEqual(op['synthesis_techniques_after'][1], 14)
        self.assertNotIn('recovery', fresh.pet_synthesis_service_view())

    async def test_stale_character_before_write_does_not_reserve_or_send(self):
        original = self.b.client.send_guarded
        async def change(body, guard):
            self.b.client.character['slot'] = 2
            await original(body, guard)
        self.b.client.send_guarded = change
        await self.execute()
        self.assertFalse(any(p[0] == 0xa0 for p in self.sent))
        self.assertFalse(self.path.exists())

    async def test_failed_prewrite_latches_and_sends_nothing(self):
        with patch.object(self.b.synthesis_journal.store,'write',side_effect=OSError):
            await self.execute()
        self.assertFalse(any(p[0] == 0xa0 for p in self.sent))
        self.assertEqual(self.b.pet_synthesis_service_view()['recovery'], {'status':'storage_error'})

    async def test_failed_settlement_leaves_pending_on_disk(self):
        await self.execute()
        await self.success_assets()
        with patch.object(self.b.synthesis_journal.store,'write',side_effect=OSError):
            await self.b.on_packet(fixture.a3(), 126)
        self.assertEqual(self.b.pet_synthesis_operation_view()['status'], 'unconfirmed')
        self.assertEqual(self.b.pet_synthesis_service_view()['recovery'], {'status':'storage_error'})
        self.assertEqual(self.restart().pet_synthesis_service_view()['recovery']['status'], 'unknown')

    async def test_torn_or_inconsistent_checkpoint_cannot_unlock(self):
        await self.execute()
        data = json.loads(self.path.read_text())
        self.path.write_text('{')
        with self.assertRaises(ValueError):
            SynthesisJournal(self.path)
        data['slots']['0']['receipt']['status'] = 'rejected'
        self.path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            SynthesisJournal(self.path)
        data['checksum'] = digest([data['slots'],data['ids']])
        self.path.write_text(json.dumps(data))
        with self.assertRaises((KeyError,ValueError)):
            SynthesisJournal(self.path)
