"""Synthetic real adapter/write-guard lifecycle; no network or real assets."""
import _paths
import asyncio
import copy
import hashlib
import json
from pathlib import Path
import unittest
import test_stat_item_session as prior
from delayed_consumable_provider import ITEMS, EVIDENCE, EVIDENCE_SHA, profile, purchase_profiles
from consumable_profiles import consumable_profiles
from ordinary_purchase_family import CONFIGURATION_FIELDS

class DelayedProviderTests(unittest.TestCase):
    def test_exact_current_evidence_all56_and_isolation(self):
        raw=(Path(__file__).resolve().parents[2]/EVIDENCE).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),EVIDENCE_SHA)
        report=json.loads(raw);self.assertTrue(report['complete'] and report['console_logged_out'])
        approved=purchase_profiles();self.assertEqual(len(approved),56);self.assertEqual(len(consumable_profiles()),66)
        self.assertEqual(set(ITEMS),{r['item']for r in report['comparisons']})
        for row in report['comparisons']:
            p=profile(row['item']);self.assertTrue(row['matches'])
            self.assertEqual(row['effects'],[[p['item'],p['effect']['effective_type'],p['stat_index'],p['amount']]])
            self.assertEqual(row['configuration'],[[approved[str(p['item'])]['configuration'][f]for f in CONFIGURATION_FIELDS]])
            self.assertTrue(p['evidence']['current_server_row_verified']);self.assertFalse(p['evidence']['live_use_verified'])
        approved['4368']['expected_new_fields']['option']=5
        self.assertEqual(purchase_profiles()['4368']['expected_new_fields']['option'],0)
        self.assertIsNone(profile(True));self.assertIsNone(profile(4371))

class DelayedStatSessionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=prior.StatItemSessionTests.asyncSetUp
    asyncTearDown=prior.StatItemSessionTests.asyncTearDown
    prepare=prior.StatItemSessionTests.prepare
    use=prior.StatItemSessionTests.use
    stat=prior.StatItemSessionTests.stat
    reduce=prior.StatItemSessionTests.reduce
    update=prior.StatItemSessionTests.update

    async def complete(self):
        await self.stat(profile(self.item['item'])['stat_index'],100)
        await self.reduce()
        self.assertEqual(self.b.world['inventory_operation']['status'],'confirmed')

    def fresh_request(self,slot=18):
        return dict(self.obj,request_id='next-request',source_slot=slot,
                    expected=copy.deepcopy(self.b.world['inventory']['pocket'][str(slot)]))

    async def test_startup_strict_boundary_and_no_intent_before_ready(self):
        self.prepare(4368);self.b._stat_delay_owners.clear();self.clock_ms=0
        for value in (0,966):
            self.clock_ms=value
            with self.assertRaises(ValueError):await self.use()
            self.assertIsNone(self.b.inventory_intent);self.assertFalse(self.sent)
        self.clock_ms=967;self.assertEqual((await self.use())['status'],'pending')
        self.assertEqual(len(self.sent),1)

    async def test_same_id_other_slot_duplicate_query_and_exact_delay(self):
        self.prepare(4368);await self.use();await self.complete()
        self.assertEqual((await self.use())['status'],'confirmed')
        self.assertEqual(len(self.sent),1,'same request query never resends during wait')
        pocket=self.b.world['inventory']['pocket'];pocket['19']=dict(pocket.pop('18'),slot=19)
        obj=self.fresh_request(19)
        for value in (967,1282):
            self.clock_ms=value
            with self.assertRaises(ValueError):await self.use(obj)
            self.assertEqual(len(self.sent),1)
        self.assertEqual(self.b.stat_item_delay_state()['remaining_ms']['4368'],1)
        self.clock_ms=1283;await self.use(obj);self.assertEqual(self.sent[-1],b'\x84\x13\x03')

    async def test_other_id_independent_and_no_preview_or_cancel_reservation(self):
        self.prepare(4368);self.assertEqual(self.b.stat_item_delay_state()['remaining_ms'],{})
        await self.use();await self.complete();self.prepare(4376)
        await self.use(dict(self.obj,request_id='other-id'))
        self.assertEqual(len(self.sent),2)
        self.assertEqual(set(self.b.stat_item_delay_state()['remaining_ms']),{'4368','4376'})

    async def test_same_owner_entry_retains_gate_other_owner_isolated(self):
        self.prepare(4368);await self.use();gate=self.b._stat_delay_owner()[0]
        self.b.epoch+=1;self.b.entry_generation+=1
        self.assertIs(self.b._stat_delay_owner()[0],gate)
        self.assertEqual(self.b.stat_item_delay_state()['remaining_ms']['4368'],316)
        old=copy.deepcopy(self.b.client.character)
        self.b.client.character={'name':'synthetic-other','slot':1};self.b.world['player']['name']='synthetic-other'
        self.assertIsNot(self.b._stat_delay_owner()[0],gate)
        self.assertEqual(self.b.stat_item_delay_state()['remaining_ms'],{})
        self.b.client.character=old;self.b.world['player']['name']=old['name']
        self.assertIs(self.b._stat_delay_owner()[0],gate)

    async def test_send_return_extends_after_drain_and_failure_keeps_unknown(self):
        self.prepare(4368);gate=self.b._stat_delay_owner()[0]
        async def failed(payload,guard):
            self.assertTrue(guard());self.sent.append(payload)
            self.assertEqual(self.b.stat_item_delay_state()['remaining_ms']['4368'],316)
            self.clock_ms+=100
            raise OSError('synthetic after write')
        self.b.client.send_guarded=failed
        r=await self.use();self.assertEqual(r['status'],'unconfirmed')
        self.assertFalse(self.b.ready)
        self.assertEqual(gate.snapshot()['remaining_ms']['4368'],316)
        self.clock_ms+=316
        self.assertEqual(gate.snapshot()['remaining_ms'],{})
        self.assertEqual(self.b.world['inventory_operation']['status'],'unconfirmed')
        self.assertEqual(len(self.sent),1);self.assertTrue(self.aborted)
        with self.assertRaises(ValueError):await self.use()
        self.assertEqual(len(self.sent),1)

    async def test_write_guard_rechecks_source_without_reserving_or_ack(self):
        self.prepare(4368);gate=self.b._stat_delay_owner()[0]
        async def stale(payload,guard):
            self.b.world['inventory']['pocket']['18']['count']=2
            self.assertFalse(guard());raise OSError('synthetic stale write')
        self.b.client.send_guarded=stale
        self.assertEqual((await self.use())['status'],'unconfirmed')
        self.assertEqual(gate.snapshot()['remaining_ms'],{})
        self.assertFalse(self.sent)

if __name__=='__main__':unittest.main()
