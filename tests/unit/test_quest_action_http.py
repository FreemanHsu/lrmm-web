"""Synthetic browser JSON through Bridge.http in memory. No server or game connection."""
import _paths
import asyncio
from hashlib import sha256
import json
import unittest

from bridge import Bridge, HTTP_PORT
from npc300_guidance import GuidanceIntent
from quest_action_profile import intent
from quest_state import MAX_QUEST_BODY

ACTION = '/api/quests/action'
GUIDANCE = '/api/quests/npc300-guidance'


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def submission(*, large=False):
    def row(slot):
        return dict(slot=slot, item=6000 + slot, count=1, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)

    def slots(size):
        return {str(i): row(i) for i in range(size)}

    pocket = slots(80 if large else 25)
    pocket['5'].update(item=4418, count=10)
    equipment = slots(15 if large else 9)
    count = 19 if large else 16
    roster = {f'1:{i}': [i + 1, 0, sha256(str(i).encode()).hexdigest()] for i in range(count)}
    quests = {'138': 2, '139': 1}
    if large:
        quests.update({str(60000 + i): 255 for i in range((MAX_QUEST_BODY - 3) // 3 - 2)})
    else:
        quests.update({str(i): 2 for i in range(1, 9)})
    expected = dict(quests=quests, gold=12345678, inventory=dict(pocket=pocket, equipment=equipment),
                    hero=dict(level=24, name='行者', experience='165614', next_experience='193506'),
                    roster=dict(revision=count, slots=roster))
    body = dict(epoch=123, npc_key='5:26', expected_resource=250, revision=11,
                action='submit', request_id='', expected=expected)
    # Match the observed length without copying live data or removing any asset.
    body['request_id'] = 'q' * (80 if large else 5373 - len(encode(body)))
    return body


class Reader(asyncio.StreamReader):
    def __init__(self):
        super().__init__(limit=8192)
        self.reads = []

    async def readexactly(self, n):
        self.reads.append(n)
        return await super().readexactly(n)


class Writer:
    def __init__(self):
        self.data = bytearray()
        self.closed = False

    def write(self, data):
        self.data.extend(data)

    async def drain(self):
        pass

    def close(self):
        self.closed = True


class Probe(Bridge):
    def __init__(self):
        self.token = 'synthetic'
        self.calls = []

    async def api_post(self, path, obj):
        self.calls.append((path, obj))
        if path == GUIDANCE:
            return GuidanceIntent(obj['request_id'], obj['action'], obj['expected'], npc=3, sequence=1).public()
        if path == ACTION:
            # Exercise the existing strict quest 139 delivery validator as well.
            model = intent(obj['expected_resource'], obj['request_id'], obj['action'],
                           obj['expected'], npc=26, sequence=1)
            return model.public()
        return {}


class QuestActionHTTP(unittest.IsolatedAsyncioTestCase):
    async def request(self, data, *, path=ACTION, length=None, token='synthetic', origin=None):
        probe, reader, writer = Probe(), Reader(), Writer()
        host = f'127.0.0.1:{HTTP_PORT}'
        origin = origin or f'http://{host}'
        size = len(data) if length is None else length
        reader.feed_data((f'POST {path} HTTP/1.1\r\nHost: {host}\r\nOrigin: {origin}\r\n'
                          f'X-Bridge-Token: {token}\r\nContent-Length: {size}\r\n\r\n').encode())
        task = asyncio.create_task(probe.http(reader, writer))
        for i in range(0, len(data), 997):
            self.assertFalse(probe.calls)
            reader.feed_data(data[i:i+997])
            await asyncio.sleep(0)
        reader.feed_eof()
        await asyncio.wait_for(task, 2)
        self.assertTrue(writer.closed)
        return probe.calls, reader.reads, bytes(writer.data)

    async def test_full_5373_byte_139_and_maximum_slots_survive_fragmentation(self):
        for large in (False, True):
            body = submission(large=large)
            encoded = encode(body)
            if large:
                self.assertGreater(len(encoded), 8192)
                self.assertLess(len(encoded), 65536)
                encoded = encoded.ljust(65536)
            else:
                self.assertEqual(len(encoded), 5373)
            calls, reads, response = await self.request(encoded)
            self.assertEqual(reads, [len(encoded)])
            self.assertEqual(calls, [(ACTION, body)])
            self.assertTrue(response.startswith(b'HTTP/1.1 200 OK'), response[:160])
            result = json.loads(response.split(b'\r\n\r\n', 1)[1])
            self.assertEqual(result['expected'], body['expected'])
            self.assertEqual((result['quest'], result['action'], result['status']), (139, 'submit', 'pending'))

    async def test_guidance_full_inventory_preserves_the_entire_baseline(self):
        body = submission(large=True)
        expected = body['expected']
        del expected['roster'], expected['hero']
        expected['quests'] = {'104': 2, '105': 2}
        body.update(npc_key='5:3', expected_resource=300, action='ask_guidance')
        encoded = encode(body)
        self.assertGreater(len(encoded), 4096)
        calls, _, response = await self.request(encoded, path=GUIDANCE)
        self.assertEqual(calls, [(GUIDANCE, body)])
        self.assertTrue(response.startswith(b'HTTP/1.1 200 OK'))
        self.assertEqual(json.loads(response.split(b'\r\n\r\n', 1)[1])['expected'], expected)
        calls, reads, response = await self.request(b'', path=GUIDANCE, length=65537)
        self.assertEqual((calls, reads), ([], []))
        self.assertTrue(response.startswith(b'HTTP/1.1 413'))

    async def test_over_limit_is_explicit_json_before_read_or_dispatch(self):
        for size in (65537, 2**64):
            calls, reads, response = await self.request(b'', length=size)
            self.assertEqual((calls, reads), ([], []))
            self.assertTrue(response.startswith(b'HTTP/1.1 413 Payload Too Large'))
            self.assertIn(b'Content-Type: application/json', response)
            self.assertIn('65536', json.loads(response.split(b'\r\n\r\n', 1)[1])['error'])
        for change in ({'token': 'wrong'}, {'origin': 'http://example.invalid'}):
            calls, reads, response = await self.request(b'', length=65537, **change)
            self.assertEqual((calls, reads), ([], []))
            self.assertTrue(response.startswith(b'HTTP/1.1 403 Forbidden'))

    async def test_short_body_and_domain_validation_are_not_bypassed(self):
        encoded = encode(submission())
        self.assertEqual(await self.request(encoded[:-1], length=len(encoded)), ([], [len(encoded)], b''))
        body = submission()
        body['expected']['inventory']['pocket']['5']['count'] = 9
        calls, _, response = await self.request(encode(body))
        self.assertEqual(calls, [(ACTION, body)])
        self.assertTrue(response.startswith(b'HTTP/1.1 409 Conflict'))

    async def test_siblings_and_lookalikes_remain_small(self):
        for path in (ACTION + '/', ACTION + '-extra', '/api/quests/tree-handoff',
                     GUIDANCE + '/', '/api/npc/select', '/api/move'):
            calls, reads, response = await self.request(b'{}'.ljust(4095), path=path)
            self.assertEqual((calls, reads), ([(path, {})], [4095]))
            self.assertTrue(response.startswith(b'HTTP/1.1 200 OK'))
            self.assertEqual(await self.request(b'{}'.ljust(4096), path=path), ([], [], b''))
