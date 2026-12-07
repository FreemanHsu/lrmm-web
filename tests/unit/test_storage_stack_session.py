"""Opt-in trusted stack profile through real storage session and guarded send."""
import _paths
from copy import deepcopy
import struct
import unittest
import test_storage_item_session as fixtures
from test_storage_item_session import Host, packet


def plain(slot,count):
    return dict(slot=slot,item=8115,count=count,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)

class StackHost(Host):
    limit=999
    def _storage_item_policy(self,item):return item==8115
    def _storage_stack_limit(self,item):return self.limit

class StorageStackSessionTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixtures.StorageItemSessionTests.setUp
    async def stack_host(self,direction):
        h=StackHost();self.addCleanup(h.cleanup)
        h.world['inventory']['pocket']={'3':plain(3,10)}
        await h.read()
        row=plain(0,4)
        h.receive(b'\xf8\x09\x00\x14\x00\x14\x01'+struct.pack('<BHHI',0,8115,4,99))
        await h.storage_action('/api/storage/detail',dict(epoch=h.epoch,request_id='detail',session_id=h.storage_session_id,generation=h.storage_generation,revision=h.storage_state.revision,slot=0,expected=dict(item=8115,count=4)))
        h.receive(bytes((0xf8,5,8,0))+packet(row)[4:])
        return h

    async def test_trusted_stack_both_directions_orders_and_single_send(self):
        for direction in ('deposit','withdraw'):
            for reverse in (False,True):
                h=await self.stack_host(direction);obj=h.transfer_body(direction=direction);obj['quantity']=2
                before=deepcopy(h.world);result=await h.transfer_storage_item(obj)
                self.assertEqual(result['status'],'pending');self.assertEqual(h.world,before)
                self.assertEqual(h.client.zone.sent[-1],bytes((0xf7,7,4,1 if direction=='deposit' else 2,3 if direction=='deposit' else 0,2,0)))
                changes=[(h.receive,packet(plain(0,6 if direction=='deposit' else 2))),
                         (h.pocket,packet(plain(3,8 if direction=='deposit' else 12),'pocket'))]
                for call,body in reversed(changes) if reverse else changes:call(body)
                op=h.storage_operation_view();self.assertEqual(op['status'],'confirmed');self.assertEqual(op['target_slot'],0 if direction=='deposit' else 3)
                sent=len(h.client.zone.sent);self.assertEqual((await h.transfer_storage_item(obj))['status'],'confirmed');self.assertEqual(len(h.client.zone.sent),sent)

    async def test_profile_drift_in_real_write_lock_sends_no_transfer(self):
        for replacement in (None,998,True):
            h=await self.stack_host('deposit');obj=h.transfer_body();obj['quantity']=2;sent=len(h.client.zone.sent)
            async def mutate():h.limit=replacement
            h.client.zone.before=mutate
            result=await h.transfer_storage_item(obj)
            self.assertEqual(result['status'],'unconfirmed');self.assertEqual(len(h.client.zone.sent),sent)

    async def test_client_cannot_supply_internal_stack_limit(self):
        h=await self.stack_host('deposit');obj=h.transfer_body();obj['stack_limit']=999
        with self.assertRaises(ValueError):await h.transfer_storage_item(obj)

