"""Root C7 integration through actual Standalone MRO and packet dispatch.
Historical sanitized sources and synthetic connection writes; no game network.
"""
import _paths
import copy
import unittest
import test_pet_revive_payment_session as fixtures
from pet_revive_session import pet_revive_capabilities
from standalone import StandaloneBridge
from test_pet_revive_intent import be


class BulkReviveDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.PetRevivePaymentTests.asyncSetUp(self)
        self.b._pet_revive_quote=lambda level,tax: StandaloneBridge._pet_revive_quote(self.b,level,tax)
        await self.b.on_packet(be(100000),104)
        self.sent.clear()

    async def asyncTearDown(self):
        await fixtures.PetRevivePaymentTests.asyncTearDown(self)

    def bulk(self):
        state=self.b.state();quote=state['pet_revive_service']['bulk_quote']
        return dict(epoch=self.b.epoch,request_id='bulk-root',
            expected_service=copy.deepcopy(state['pet_revive_service']['service']),
            expected_pockets=[copy.deepcopy(state['world']['pets'].get(f'1:{i}')) for i in range(20)],
            expected_quotes=copy.deepcopy(quote['targets']),expected_gold=quote['gold_before'],
            maximum_total_fee=quote['maximum_total_fee'])

    async def test_explicit_capability_and_complete_dispatch_receipts(self):
        self.assertTrue(all('all_revive' not in row for row in pet_revive_capabilities().values()))
        self.assertTrue(all(row['all_revive'] for row in self.b.state()['pet_revive_capabilities'].values()))
        obj=self.bulk();initial=copy.deepcopy(self.b.world['pets'])
        result=await self.b.api_post('/api/pets/revive/all',obj)
        self.assertEqual(result['status'],'pending');self.assertEqual(self.sent,[b'\xc7\x07\x64'])
        self.assertEqual(self.b.world['pets'],initial)
        with self.assertRaises(ValueError):self.b.check_shop_idle()
        with self.assertRaises(ValueError):self.b.check_pet_revive_idle()
        with self.assertRaises(ValueError):self.b._pet_summon_other_idle()
        quote=self.b.state()['pet_revive_service'];self.assertEqual(quote['quotes'],[]);self.assertIsNone(quote['bulk_quote'])
        gold=obj['expected_gold']
        for i,row in enumerate(obj['expected_quotes']):
            gold-=row['fee'];await self.b.on_packet(be(gold),105+2*i)
            await self.b.on_packet(bytes((0xa4,row['pocket_slot'])),106+2*i)
            observed=self.b.state()['pet_revive_all_operation']
            self.assertEqual(sum(r['status']=='confirmed' for r in observed['targets']),i+1)
            self.assertEqual(observed['status'],'confirmed' if i+1==len(obj['expected_quotes']) else 'pending')
        self.b.check_shop_idle();self.b.check_pet_revive_idle()
        self.assertEqual(observed['confirmed_total_fee'],sum(r['fee'] for r in obj['expected_quotes']))
        self.assertTrue(all(p['variant']==0 for p in self.b.world['pets'].values()))
        cached=await self.b.api_post('/api/pets/revive/all',copy.deepcopy(obj))
        self.assertEqual(cached,observed);self.assertEqual(len(self.sent),1)
        cached['targets'][0]['status']='corrupted'
        self.assertEqual(self.b.state()['pet_revive_all_operations'][0]['targets'][0]['status'],'confirmed')

    async def test_unknown_candidate_cannot_be_silently_omitted(self):
        original=self.b._pet_revive_quote
        self.b._pet_revive_quote=lambda level,tax: None if level==38 else original(level,tax)
        state=self.b.state()['pet_revive_service']
        self.assertTrue(state['quotes']);self.assertIsNone(state['bulk_quote'])
        self.assertEqual(self.sent,[])

    async def test_one_and_scroll_cannot_bypass_bulk_shared_lock(self):
        obj=self.bulk();await self.b.api_post('/api/pets/revive/all',obj)
        one=copy.deepcopy(self.obj);one['request_id']='other-one';one['expected_gold']=100000
        with self.assertRaises(ValueError):await self.b.api_post('/api/pets/revive/one',one)
        # This method is exactly the one the scroll sender calls under its
        # write lock, avoiding rejection of its own scroll reservation.
        from pet_revive_all_session import PetReviveAllSession
        with self.assertRaises(ValueError):PetReviveAllSession.check_pet_revive_idle(self.b)
        self.assertEqual(self.sent,[b'\xc7\x07\x64'])

    async def test_invalid_complete_preimages_never_write(self):
        obj=self.bulk()
        for mutate in (lambda o:o['expected_pockets'].pop(),lambda o:o['expected_pockets'].__setitem__(19,{}),
                       lambda o:o['expected_quotes'].pop(),lambda o:o.update(maximum_total_fee=o['maximum_total_fee']+1),
                       lambda o:o.update(extra=True)):
            bad=copy.deepcopy(obj);mutate(bad)
            with self.assertRaises(ValueError):await self.b.api_post('/api/pets/revive/all',bad)
        self.assertEqual(self.sent,[])

    async def test_partial_phase_end_retains_rows_and_never_confirms_unseen_targets(self):
        obj=self.bulk();await self.b.api_post('/api/pets/revive/all',obj)
        row=obj['expected_quotes'][0]
        await self.b.on_packet(be(100000-row['fee']),105)
        await self.b.on_packet(bytes((0xa4,row['pocket_slot'])),106)
        self.b.set_phase('reconnecting')
        result=self.b.pet_revive_all_operation_view()
        self.assertEqual(result['status'],'unconfirmed');self.assertTrue(result['partial_observed'])
        self.assertEqual(result['targets'][0]['status'],'confirmed')
        self.assertTrue(all(r['status']=='not_observed' for r in result['targets'][1:]))
        self.assertEqual(self.sent,[b'\xc7\x07\x64'])

if __name__=='__main__':unittest.main()
