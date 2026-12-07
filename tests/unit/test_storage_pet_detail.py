"""Root pet-detail read integration; synthetic transport, no real accounts."""
import _paths
from copy import deepcopy
import struct
import unittest

from storage_pet import decode_storage_pet
from storage_state import StorageState
from test_storage_pet import raw
import test_storage_session as fixture


def catalog():
    # raw53/raw54 deliberately differ from record92 and remain authoritative.
    # Exact row: level:u16 sex:u8 raw52:u8 raw53:u8 raw54:u16 variant:u8.
    pet = bytes((0,))+struct.pack('<H',208)+b'pet\0'+struct.pack('<HBBBHB',16,1,23,77,54321,1)
    return b'\xf8\x09\x00\x14\x01'+pet+b'\x14\x00'+struct.pack('<I',99)


def detail(slot=0, record=None):
    return bytes((0xf8,7,8,slot))+bytes.fromhex(record or raw(2,slot))


class PetDetailSessionTests(unittest.IsolatedAsyncioTestCase):
    setUp=fixture.StorageSessionTests.setUp
    host=fixture.StorageSessionTests.host
    async def opened_pet(self):
        h=self.host();await h.read();h.receive(catalog());return h

    def body(self,h,request_id='pet-detail'):
        return dict(epoch=h.epoch,request_id=request_id,session_id=h.storage_session_id,
                    generation=h.storage_generation,revision=h.storage_state.revision,
                    slot=0,expected=deepcopy(h.storage_state.catalog['pets']['0']))

    async def read_pet(self,h,obj=None):
        return await h.storage_action('/api/storage/pet_detail',obj or self.body(h))

    async def test_detail_exact_wire_independent_cache_and_no_owner_mutation(self):
        h=await self.opened_pet();world=deepcopy(h.world)
        self.assertEqual(h.storage_state.pet_details,{})
        obj=self.body(h);await self.read_pet(h,obj);h.receive(detail())
        self.assertEqual(h.client.zone.sent, [b'\xf7\x07\x08',b'\xf7\x07\x06\x03\x00'])
        record=h.storage_state.detailed_pet(0)
        self.assertEqual(record,decode_storage_pet(raw(2,0)))
        self.assertEqual(h.world,world)
        self.assertNotIn('raw53',record);self.assertNotIn('raw54',record)
        self.assertEqual(h.storage_state.catalog['pets']['0']['raw54'],54321)
        result=await self.read_pet(h,obj)
        self.assertEqual(result['status'],'received');self.assertEqual(len(h.client.zone.sent),2)
        record['stats'][0]=999;self.assertEqual(h.storage_state.detailed_pet(0)['stats'][0],0)

    async def test_full_summary_types_revision_and_shared_lock_rechecked(self):
        h=await self.opened_pet();obj=self.body(h)
        for changes in ({'variant':True},{'raw53':78},{'name':'other'},{'slot':1}):
            bad=deepcopy(obj);bad['expected'].update(changes)
            with self.assertRaises(ValueError):await self.read_pet(h,bad)
        h.busy=True
        with self.assertRaises(ValueError):await self.read_pet(h,obj)
        h.busy=False
        async def drift():h.storage_state.revision+=1
        h.client.zone.before=drift
        result=await self.read_pet(h,obj)
        self.assertEqual(result['status'],'unconfirmed')
        self.assertEqual(len(h.client.zone.sent),1)

    async def test_wrong_address_or_summary_forces_recovery_without_fake_detail(self):
        for packet in (detail(1),detail(record=raw(1,0)),detail(record=raw(2,0,**{'30':0}))):
            h=await self.opened_pet();await self.read_pet(h);h.receive(packet)
            self.assertEqual(h.phase,'reconnecting');self.assertEqual(h.storage_state.pet_details,{})
            self.assertEqual(h.client.zone.aborts,1)

    async def test_close_late_detail_cannot_reopen_or_fill_cache(self):
        h=await self.opened_pet();await self.read_pet(h);await h.close();h.receive(detail())
        self.assertTrue(h.storage_closed);self.assertEqual(h.storage_state.pet_details,{})
        self.assertEqual(h.storage_requests['pet-detail']['result']['status'],'closed')
        self.assertEqual(h.phase,'online')

    async def test_refresh_clears_details_and_unsolicited_detail_cannot_supply_read(self):
        h=await self.opened_pet();await self.read_pet(h);h.receive(detail())
        await h.read('fresh');h.receive(catalog())
        self.assertEqual(h.storage_state.pet_details,{})
        h.receive(detail())
        self.assertEqual(h.phase,'reconnecting')
        self.assertEqual(h.storage_state.pet_details,{})


class PetDetailStateTests(unittest.TestCase):
    def test_revision_domain_and_invalidation(self):
        from storage import storage_event
        s=StorageState(1,1,'5:7',84)
        def observe(e,**kw):return s.observe(e,epoch=1,generation=1,**kw)
        observe(storage_event(catalog()));event=storage_event(detail())
        with self.assertRaises(ValueError):observe(event)
        self.assertFalse(observe(event,detail_revision=0))
        self.assertTrue(observe(event,detail_revision=s.revision))
        self.assertIsNotNone(s.detailed_pet(0))
        observe(dict(kind='pet_update',action=7,mode=1,slot=1,record_hex=raw()))
        self.assertFalse(s.complete);self.assertIsNone(s.detailed_pet(0));self.assertEqual(s.pet_details,{})
        observe(storage_event(catalog()))
        wrong=storage_event(detail(record=raw(2,0,**{'30':0})))
        with self.assertRaises(ValueError):observe(wrong,detail_revision=s.revision)
        self.assertFalse(s.complete);self.assertEqual(s.invalid_reason,'unexpected_detail')


if __name__=='__main__':unittest.main()
