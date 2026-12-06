"""T224 synthetic service state, not network or revival validation."""
import _paths
import unittest
from pet_revive_service import PetReviveService


class ReviveServiceTests(unittest.TestCase):
    def setUp(self):
        self.flow = PetReviveService()
        self.reply = bytes.fromhex('9c170064')

    def open(self, request_id='read1'):
        return self.flow.request(request_id, 23, 1)

    def test_service_reply_is_raw_tax_not_items_or_quote(self):
        self.assertTrue(self.open()[1])
        result = self.flow.receive(self.reply, 1)
        self.assertEqual(result['status'], 'received')
        self.assertEqual(self.flow.view()['service'], dict(service='pet_revive',
            npc=23, mode=0, tax_ratio_raw=100, resource=1, request_id='read1', revision=1))
        self.assertIsNone(self.flow.pending)
        self.assertFalse(self.open()[1])

    def test_local_close_during_pending_keeps_lock_and_reply_does_not_reopen(self):
        self.open()
        self.flow.close()
        self.assertTrue(self.flow.pending['closed'])
        with self.assertRaises(ValueError): self.open('read2')
        self.assertEqual(self.flow.receive(self.reply, 1)['status'], 'closed')
        self.assertIsNone(self.flow.service)
        self.assertFalse(self.open()[1])
        self.assertTrue(self.open('read2')[1])
        self.flow.receive(bytes.fromhex('9c17007d'), 1)
        self.assertEqual(self.flow.service['tax_ratio_raw'], 125)
        self.assertGreater(self.flow.service['revision'], 1)

    def test_close_after_reply_invalidates_view_not_original_receipt(self):
        self.open(); self.flow.receive(self.reply, 1); self.flow.close()
        self.assertIsNone(self.flow.service)
        receipt, send = self.open()
        self.assertFalse(send)
        self.assertEqual(receipt['status'], 'received')
        self.assertIsNone(self.flow.service)

    def test_expire_latches_uncertain_and_late_reply_cannot_unlock(self):
        self.open(); self.flow.close()
        self.assertIsNone(self.flow.expire('other'))
        self.assertEqual(self.flow.expire('read1')['status'], 'unconfirmed')
        before = self.flow.view()
        self.assertIsNone(self.flow.receive(self.reply, 1))
        self.assertEqual(self.flow.view(), before)
        with self.assertRaises(ValueError): self.open('read2')
        self.assertEqual(self.open(), ({'request_id':'read1','npc':23,
            'resource':1,'mode':0,'status':'unconfirmed'},False))

    def test_wrong_identity_or_shop_reply_cannot_release_pending(self):
        self.open(); before = self.flow.view()
        for packet, resource in ((bytes.fromhex('9c180064'),1),
                                 (self.reply,2),(self.reply,True),(self.reply,None)):
            self.assertIsNone(self.flow.receive(packet,resource))
            self.assertEqual(self.flow.view(),before)
        for packet in (b'',self.reply+b'\0',bytes.fromhex('9c170164')):
            with self.assertRaises(ValueError): self.flow.receive(packet,1)
            self.assertEqual(self.flow.view(),before)
        self.assertEqual(self.flow.receive(self.reply,1)['status'],'received')

    def test_duplicate_and_changed_identity_never_send(self):
        first, send = self.open()
        self.assertTrue(send)
        self.assertEqual(self.open(),(first,False))
        for npc,resource in ((22,1),(23,2)):
            with self.assertRaises(ValueError): self.flow.request('read1',npc,resource)
        self.assertEqual(self.flow.pending['npc'],23)

    def test_results_and_views_do_not_leak_mutable_state(self):
        receipt,_=self.open(); receipt['npc']=42
        view=self.flow.view(); view['pending']['closed']=True
        result=self.flow.receive(self.reply,1); result['status']='unconfirmed'
        view=self.flow.view(); view['service']['tax_ratio_raw']=0
        self.assertEqual(self.flow.service['tax_ratio_raw'],100)
        self.assertEqual(self.flow.requests['read1']['status'],'received')

    def test_request_validation_is_atomic(self):
        before=self.flow.view()
        for values in ((None,23,1),('x',True,1),('x',64,1),('x',23,False),
                       ('x',23,0),('x',23,65536),('x'*81,23,1)):
            with self.assertRaises(ValueError): self.flow.request(*values)
            self.assertEqual(self.flow.view(),before)
            self.assertFalse(self.flow.requests)

    def test_bounded_receipts_do_not_evict_old_id_and_allow_resend(self):
        for i in range(256):
            self.open(f'read{i}'); self.flow.receive(self.reply,1)
        before=self.flow.view()
        with self.assertRaises(ValueError): self.open('overflow')
        self.assertEqual(self.flow.view(),before)
        self.assertFalse(self.open('read0')[1])
        self.assertEqual(len(self.flow.requests),256)


if __name__=='__main__': unittest.main()
