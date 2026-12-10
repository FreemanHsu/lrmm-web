"""Real Bridge.http parser over in-memory streams: no socket or game session.

Actual02 PAY contains only public expected state and an operation UUID; no
credentials or local token. All tokens below are independent fake test values.
Twenty occupied slots are a synthetic transport fixture, not a live roster.
"""
import _paths
import asyncio
from copy import deepcopy
import hashlib
import json
import unittest

from bridge import Bridge, HTTP_PORT

PATH='/api/pets/revive/all'
TOKEN='t1122-only-fake-token'

ACTUAL02_BODY=json.loads(r'''{
  "epoch": 781,
  "expected_service": {
    "service": "pet_revive",
    "npc": 6,
    "mode": 0,
    "tax_ratio_raw": 100,
    "resource": 28,
    "request_id": "289066c3-7110-47b1-bda4-ae195e3c0776",
    "revision": 1
  },
  "expected_pockets": [
    {
      "storage": 1,
      "slot": 0,
      "resource": 269,
      "name": "马尔伊诺",
      "level": 16,
      "budget": 3,
      "stats": [
        0,
        23,
        27,
        30,
        23,
        4,
        4,
        4,
        12,
        11,
        6,
        26,
        116,
        33
      ],
      "sex": 0,
      "variant": 0,
      "record91": 0,
      "experience": "23569",
      "base_experience": "23569",
      "next_experience": "30753",
      "hp": 6,
      "max_hp": 116,
      "synergy": 0,
      "equipment_slots": 1,
      "equipment_items": [
        0,
        0,
        0
      ],
      "equipment_durations": [
        0,
        0,
        0
      ],
      "generation": 1,
      "origin": {
        "record_hex": "01000d01c2edb6fbd2c1c5b500000000000000000000000000000000000000010033001000115c000000000000115c000000000000217800000000000003000017001b001e0017000400040004000c000b0006001a0074002100020000023800000000000001000000000000000000000000000000000000",
        "raw_hash": "602212afb7df11bfebd9b1c1e3ff662d2a62c28bca9ed8c4a27262e5a535f10b",
        "storage": 1,
        "slot": 0
      },
      "projection_revision": 0,
      "provenance": "packet",
      "stats_current": true,
      "record_hex": "01000d01c2edb6fbd2c1c5b500000000000000000000000000000000000000010033001000115c000000000000115c000000000000217800000000000003000017001b001e0017000400040004000c000b0006001a0074002100020000023800000000000001000000000000000000000000000000000000",
      "raw_hash": "602212afb7df11bfebd9b1c1e3ff662d2a62c28bca9ed8c4a27262e5a535f10b"
    },
    {
      "storage": 1,
      "slot": 1,
      "resource": 208,
      "name": "变异邦迪",
      "level": 20,
      "budget": 3,
      "stats": [
        0,
        28,
        16,
        40,
        48,
        4,
        4,
        5,
        15,
        12,
        182,
        58,
        182,
        58
      ],
      "sex": 0,
      "variant": 0,
      "record91": 0,
      "experience": "73469",
      "base_experience": "65136",
      "next_experience": "81751",
      "hp": 182,
      "max_hp": 182,
      "synergy": 0,
      "equipment_slots": 0,
      "equipment_items": [
        0,
        0,
        0
      ],
      "equipment_durations": [
        0,
        0,
        0
      ],
      "generation": 2,
      "origin": {
        "record_hex": "0101d000b1e4d2ecb0eeb5cf00000000000000000000000000000000000000000029001400fd1e01000000000070fe000000000000573f0100000000000300001c001000280030000400040005000f000c00b6003a00b6003a000400d2dab3b0000000000000000000000000000000000000000000000000",
        "raw_hash": "64f44eba5b5e1329500754c9a432b83fd27505a927d773191988ba42cf00988b",
        "storage": 1,
        "slot": 1
      },
      "projection_revision": 0,
      "provenance": "packet",
      "stats_current": true,
      "record_hex": "0101d000b1e4d2ecb0eeb5cf00000000000000000000000000000000000000000029001400fd1e01000000000070fe000000000000573f0100000000000300001c001000280030000400040005000f000c00b6003a00b6003a000400d2dab3b0000000000000000000000000000000000000000000000000",
      "raw_hash": "64f44eba5b5e1329500754c9a432b83fd27505a927d773191988ba42cf00988b"
    },
    {
      "storage": 1,
      "slot": 2,
      "resource": 208,
      "name": "变异邦迪",
      "level": 16,
      "budget": 3,
      "stats": [
        0,
        23,
        12,
        36,
        25,
        4,
        4,
        4,
        12,
        24,
        121,
        35,
        121,
        35
      ],
      "sex": 0,
      "variant": 0,
      "record91": 0,
      "experience": "23569",
      "base_experience": "23569",
      "next_experience": "30753",
      "hp": 121,
      "max_hp": 121,
      "synergy": 0,
      "equipment_slots": 0,
      "equipment_items": [
        0,
        0,
        0
      ],
      "equipment_durations": [
        0,
        0,
        0
      ],
      "generation": 3,
      "origin": {
        "record_hex": "0102d000b1e4d2ecb0eeb5cf00000000000000000000000000000000000000000029001000115c000000000000115c000000000000217800000000000003000017000c00240019000400040004000c00180079002300790023000500d2dab3b0000000000000000000000000000000000000000000000000",
        "raw_hash": "077a7c768add33dd2b7de90dcb64c8ac3323571998867ab50e2f5427e247c6ca",
        "storage": 1,
        "slot": 2
      },
      "projection_revision": 0,
      "provenance": "packet",
      "stats_current": true,
      "record_hex": "0102d000b1e4d2ecb0eeb5cf00000000000000000000000000000000000000000029001000115c000000000000115c000000000000217800000000000003000017000c00240019000400040004000c00180079002300790023000500d2dab3b0000000000000000000000000000000000000000000000000",
      "raw_hash": "077a7c768add33dd2b7de90dcb64c8ac3323571998867ab50e2f5427e247c6ca"
    },
    {
      "storage": 1,
      "slot": 3,
      "resource": 341,
      "name": "变异大眼",
      "level": 38,
      "budget": 3,
      "stats": [
        0,
        60,
        28,
        96,
        64,
        8,
        8,
        9,
        36,
        54,
        606,
        74,
        606,
        74
      ],
      "sex": 0,
      "variant": 1,
      "record91": 0,
      "experience": "1772989",
      "base_experience": "1772989",
      "next_experience": "2007498",
      "hp": 606,
      "max_hp": 606,
      "synergy": 0,
      "equipment_slots": 0,
      "equipment_items": [
        0,
        0,
        0
      ],
      "equipment_durations": [
        0,
        0,
        0
      ],
      "generation": 4,
      "origin": {
        "record_hex": "01035501b1e4d2ecb4f3d1db0000000000000000000000000000000000000100003f002600bd0d1b0000000000bd0d1b0000000000caa11e00000000000300003c001c0060004000080008000900240036005e024a005e024a000500d2dab3b0000000000000000000000000000000000000000000000000",
        "raw_hash": "5dc64e0d28cfd2855f92c578b7216da5be23682169aa5596e40d37bad89ee0fa",
        "storage": 1,
        "slot": 3
      },
      "projection_revision": 0,
      "provenance": "packet",
      "stats_current": true,
      "record_hex": "01035501b1e4d2ecb4f3d1db0000000000000000000000000000000000000100003f002600bd0d1b0000000000bd0d1b0000000000caa11e00000000000300003c001c0060004000080008000900240036005e024a005e024a000500d2dab3b0000000000000000000000000000000000000000000000000",
      "raw_hash": "5dc64e0d28cfd2855f92c578b7216da5be23682169aa5596e40d37bad89ee0fa"
    },
    {
      "storage": 1,
      "slot": 4,
      "resource": 327,
      "name": "斯芬克思",
      "level": 38,
      "budget": 3,
      "stats": [
        0,
        60,
        28,
        129,
        58,
        8,
        8,
        9,
        36,
        16,
        699,
        68,
        699,
        68
      ],
      "sex": 0,
      "variant": 1,
      "record91": 0,
      "experience": "1772989",
      "base_experience": "1772989",
      "next_experience": "2007498",
      "hp": 699,
      "max_hp": 699,
      "synergy": 0,
      "equipment_slots": 0,
      "equipment_items": [
        0,
        0,
        0
      ],
      "equipment_durations": [
        0,
        0,
        0
      ],
      "generation": 5,
      "origin": {
        "record_hex": "01044701cbb9b7d2bfcbcbbc0000000000000000000000000000000000000100003f002600bd0d1b0000000000bd0d1b0000000000caa11e00000000000300003c001c0081003a0008000800090024001000bb024400bb0244000300d2dab3b0000000000000000000000000000000000000000000000000",
        "raw_hash": "cddf7d380281067ed198c5244380ca97ce3f6ddc5869ac06f4995520433bad9c",
        "storage": 1,
        "slot": 4
      },
      "projection_revision": 0,
      "provenance": "packet",
      "stats_current": true,
      "record_hex": "01044701cbb9b7d2bfcbcbbc0000000000000000000000000000000000000100003f002600bd0d1b0000000000bd0d1b0000000000caa11e00000000000300003c001c0081003a0008000800090024001000bb024400bb0244000300d2dab3b0000000000000000000000000000000000000000000000000",
      "raw_hash": "cddf7d380281067ed198c5244380ca97ce3f6ddc5869ac06f4995520433bad9c"
    },
    {
      "storage": 1,
      "slot": 5,
      "resource": 278,
      "name": "顽皮球",
      "level": 35,
      "budget": 3,
      "stats": [
        0,
        92,
        29,
        83,
        55,
        7,
        7,
        8,
        32,
        14,
        610,
        65,
        610,
        65
      ],
      "sex": 0,
      "variant": 0,
      "record91": 0,
      "experience": "1184451",
      "base_experience": "1184451",
      "next_experience": "1363170",
      "hp": 610,
      "max_hp": 610,
      "synergy": 0,
      "equipment_slots": 0,
      "equipment_items": [
        0,
        0,
        0
      ],
      "equipment_durations": [
        0,
        0,
        0
      ],
      "generation": 6,
      "origin": {
        "record_hex": "01051601cde7c6a4c7f200000000000000000000000000000000000000000000003c002300c312120000000000c312120000000000e2cc1400000000000300005c001d005300370007000700080020000e0062024100620241000100d2dab3b0000000000000000000000000000000000000000000000000",
        "raw_hash": "8c852a54b6a53c864f89ed62f0fc59605980179ee7ba4badedb9d333be8a13df",
        "storage": 1,
        "slot": 5
      },
      "projection_revision": 0,
      "provenance": "packet",
      "stats_current": true,
      "record_hex": "01051601cde7c6a4c7f200000000000000000000000000000000000000000000003c002300c312120000000000c312120000000000e2cc1400000000000300005c001d005300370007000700080020000e0062024100620241000100d2dab3b0000000000000000000000000000000000000000000000000",
      "raw_hash": "8c852a54b6a53c864f89ed62f0fc59605980179ee7ba4badedb9d333be8a13df"
    },
    null,
    null,
    null,
    null,
    null,
    null,
    null,
    null,
    null,
    null,
    null,
    null,
    null,
    null
  ],
  "expected_quotes": [
    {
      "pocket_slot": 3,
      "source_generation": 4,
      "level": 38,
      "fee": 8901,
      "price_profile": "t343-original-libm-levels-16-35-38-tax-u8-v1",
      "maximum_fee": 22698
    },
    {
      "pocket_slot": 4,
      "source_generation": 5,
      "level": 38,
      "fee": 8901,
      "price_profile": "t343-original-libm-levels-16-35-38-tax-u8-v1",
      "maximum_fee": 22698
    }
  ],
  "expected_gold": 8004626,
  "maximum_total_fee": 45396,
  "request_id": "1e434b84-6f6a-4618-b49f-761c15b7f1e8"
}''')


def encode(body):
    return json.dumps(body,ensure_ascii=False,separators=(',',':')).encode('utf-8')


def full_twenty():
    body=deepcopy(ACTUAL02_BODY);source=body['expected_pockets'][4]
    body['expected_pockets']=[];body['expected_quotes']=[]
    for slot in range(20):
        pet=deepcopy(source);raw=bytearray.fromhex(pet['record_hex']);raw[1]=slot
        pet.update(slot=slot,generation=slot+1,record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
        pet['origin']=dict(storage=1,slot=slot,record_hex=pet['record_hex'],raw_hash=pet['raw_hash'])
        body['expected_pockets'].append(pet)
        body['expected_quotes'].append(dict(ACTUAL02_BODY['expected_quotes'][1],pocket_slot=slot,source_generation=slot+1))
    body['maximum_total_fee']=20*22698
    return body


class Reader(asyncio.StreamReader):
    def __init__(self):
        super().__init__(limit=8192);self.body_reads=[]
    async def readexactly(self,n):
        self.body_reads.append(n)
        return await super().readexactly(n)


class Writer:
    def __init__(self):self.data=bytearray();self.closed=False
    def write(self,data):self.data.extend(data)
    async def drain(self):pass
    def close(self):self.closed=True


class ProbeBridge(Bridge):
    def __init__(self):
        # Avoid Bridge.__init__ runtime mkdir/log; exercise inherited HTTP only.
        self.token=TOKEN;self.calls=[];self.error=None
    async def api_post(self,path,obj):
        self.calls.append((path,obj))
        if self.error is not None:raise self.error
        return {'accepted_for_validation':True}


class BulkHttpTests(unittest.IsolatedAsyncioTestCase):
    async def request(self,body,*,path=PATH,length=None,headers=None,error=None,chunks=False):
        bridge=ProbeBridge();bridge.error=error
        reader=Reader();writer=Writer()
        h={'Host':f'127.0.0.1:{HTTP_PORT}','X-Bridge-Token':TOKEN,
           'Origin':f'http://127.0.0.1:{HTTP_PORT}','Content-Length':str(len(body) if length is None else length)}
        h.update(headers or {})
        reader.feed_data(('POST '+path+' HTTP/1.1\r\n'+''.join(k+': '+v+'\r\n'for k,v in h.items())+'\r\n').encode())
        async def feed():
            if chunks:
                # Split UTF-8 and JSON tokens; API cannot run on a prefix.
                for i in range(0,len(body),137):
                    self.assertEqual(bridge.calls,[])
                    reader.feed_data(body[i:i+137]);await asyncio.sleep(0)
            else:reader.feed_data(body)
            reader.feed_eof()
        producer=asyncio.create_task(feed())
        try:await asyncio.wait_for(bridge.http(reader,writer),2)
        finally:await producer
        self.assertTrue(writer.closed)
        return bridge,reader,bytes(writer.data)

    async def test_actual02_six_complete_sources_cross_old_limit(self):
        wire=encode(ACTUAL02_BODY)
        self.assertEqual(len(wire),7468)
        self.assertEqual(len(ACTUAL02_BODY['expected_pockets']),20)
        self.assertEqual(sum(p is not None for p in ACTUAL02_BODY['expected_pockets']),6)
        bridge,reader,response=await self.request(wire)
        self.assertTrue(response.startswith(b'HTTP/1.1 200 OK'),response)
        self.assertEqual(bridge.calls,[(PATH,ACTUAL02_BODY)])
        self.assertEqual(reader.body_reads,[7468])

    async def test_twenty_full_sources_and_fragmented_readexactly(self):
        body=full_twenty();wire=encode(body)
        self.assertGreater(len(wire),20*1000);self.assertLess(len(wire),65536)
        self.assertEqual(len(body['expected_quotes']),20)
        for slot,p in enumerate(body['expected_pockets']):
            self.assertEqual(len(bytes.fromhex(p['record_hex'])),120)
            self.assertEqual(p['origin']['record_hex'],p['record_hex'])
            self.assertEqual(p['slot'],slot)
        bridge,reader,response=await self.request(wire,chunks=True)
        self.assertTrue(response.startswith(b'HTTP/1.1 200 OK'))
        self.assertEqual(reader.body_reads,[len(wire)])
        self.assertEqual(bridge.calls,[(PATH,body)])

    async def test_inclusive_64k_and_over_limit_without_body_read(self):
        wire=encode(full_twenty());wire+=b' '*(65536-len(wire))
        bridge,reader,response=await self.request(wire)
        self.assertTrue(response.startswith(b'HTTP/1.1 200 OK'))
        self.assertEqual(reader.body_reads,[65536]);self.assertEqual(len(bridge.calls),1)
        for size in (65537,2**64):
            with self.subTest(size=size):
                bridge,reader,response=await self.request(b'',length=size)
                self.assertTrue(response.startswith(b'HTTP/1.1 413 Payload Too Large'),response)
                self.assertIn(b'65536',response)
                self.assertEqual(reader.body_reads,[]);self.assertEqual(bridge.calls,[])

    async def test_host_token_and_origin_precede_size_and_body(self):
        for headers,status in (({'Host':'untrusted.invalid'},b''),
                ({'X-Bridge-Token':'wrong'},b'HTTP/1.1 403 Forbidden'),
                ({'Origin':'https://untrusted.invalid'},b'HTTP/1.1 403 Forbidden')):
            with self.subTest(headers=headers):
                bridge,reader,response=await self.request(b'',length=65537,headers=headers)
                self.assertTrue(response.startswith(status))
                if not status:self.assertEqual(response,b'')
                self.assertNotIn(b'413',response)
                self.assertEqual(reader.body_reads,[]);self.assertEqual(bridge.calls,[])

    async def test_other_endpoints_keep_4095_and_reject_4096(self):
        for path in ('/api/pets/revive/one','/api/pets/revive/all/','/api/move'):
            for size in (4095,4096):
                with self.subTest(path=path,size=size):
                    bridge,reader,response=await self.request(b'{}'+b' '*(size-2),path=path)
                    if size==4095:
                        self.assertTrue(response.startswith(b'HTTP/1.1 200 OK'))
                        self.assertEqual(bridge.calls,[(path,{})]);self.assertEqual(reader.body_reads,[size])
                    else:
                        self.assertEqual(response,b'');self.assertEqual(bridge.calls,[]);self.assertEqual(reader.body_reads,[])

    async def test_api_validation_conflict_and_incomplete_body_never_dispatch(self):
        bridge,reader,response=await self.request(encode(ACTUAL02_BODY),error=ValueError('stale full source'))
        self.assertTrue(response.startswith(b'HTTP/1.1 409 Conflict'))
        self.assertIn(b'stale full source',response);self.assertEqual(len(bridge.calls),1)
        bridge,reader,response=await self.request(b'{',length=7468)
        self.assertEqual(response,b'');self.assertEqual(reader.body_reads,[7468]);self.assertEqual(bridge.calls,[])
        for length in (0,-1):
            bridge,reader,response=await self.request(b'',length=length)
            self.assertEqual(response,b'');self.assertEqual(reader.body_reads,[]);self.assertEqual(bridge.calls,[])


if __name__=='__main__':unittest.main()
