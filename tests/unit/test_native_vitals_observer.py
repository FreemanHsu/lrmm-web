"""Synthetic passive observations only: no socket, credentials or game session."""
import _paths
import json
import struct
import unittest
from unittest.mock import patch

import native_vitals_observer as module
from native_vitals_observer import NativeVitalsObserver
from protocol import frame, MAX_FRAME
from entry import pet_entry
from pet_control import parse_pet_control

FACTOR = 93

def wire(body):
    return frame(body, 17, FACTOR)


def bc(slot=1):
    return struct.pack('<BB14HB', 0xbc, slot, *range(14), 3)


def bd(slot=1, index=11):
    return struct.pack('<BBBH', 0xbd, slot, index, 731)


def pet(storage=0, slot=1):
    record = bytearray(120)
    record[0:4] = struct.pack('<BBH', storage, slot, 2035)
    record[4:8] = b'Pet\0'
    record[35:37] = struct.pack('<H', 200)
    record[62:90] = struct.pack('<14H', *range(14))
    return b'\x67' + record


def anchored():
    observer = NativeVitalsObserver()
    observer.feed('rx', wire(b'\x65'), 0)
    return observer


class NativeVitalsObserverTests(unittest.TestCase):
    def test_first_bc_before_identity_and_real_pure_parsers(self):
        observer = NativeVitalsObserver()
        bodies = [bc(), pet(), bd()]
        events = observer.feed('rx', b''.join(wire(b) for b in [b'\x65', *bodies]), 1)
        records = [e for e in events if e['type'] == 'vitals']
        self.assertEqual([bytes.fromhex(e['data']) for e in records], bodies)
        self.assertEqual(records[0]['stats'], list(parse_pet_control(bc())['stats']))
        self.assertEqual(records[1]['stats'], pet_entry(pet())['stats'])
        self.assertEqual(records[2]['value'], 731)
        self.assertNotIn('resource', records[0])
        binding = next(e for e in events if e['type'] == 'identity')
        self.assertEqual((binding['sequence'], binding['resource'], binding['name']), (3, 2035, 'Pet'))
        self.assertLess(events.index(records[0]), events.index(binding))
        self.assertEqual(events[0], {'type': 'frame', 'direction': 'rx', 'sequence': 1, 'bytes': 1, 'at_ms': 1})
        observer.finish('rx', 2); observer.finish('tx', 2)
        self.assertTrue(observer.summary()['complete'])
        self.assertFalse(observer.summary()['authentication_verified'])
        self.assertNotIn('save_ack', observer.summary())
        self.assertEqual(observer.summary()['persistence'], 'not_observed')
        self.assertIsNone(observer._factor)

    def test_every_split_and_bytewise_coalesced_challenge(self):
        data = b''.join(wire(b) for b in [b'\x65', bc(), pet(), bd()])
        expected = NativeVitalsObserver().feed('rx', data, 1)
        for split in range(len(data)+1):
            o = NativeVitalsObserver()
            actual = o.feed('rx', data[:split], 1) + o.feed('rx', data[split:], 1)
            self.assertEqual(actual, expected)
        o = NativeVitalsObserver(); actual = []
        for byte in data:
            actual += o.feed('rx', bytes([byte]), 1)
        self.assertEqual(actual, expected)

    def test_anchor_all_factor_and_nonce_values(self):
        for factor in range(256):
            for nonce in (0, 1, 127, 255):
                o = NativeVitalsObserver()
                events = o.feed('rx', frame(b'\x65', nonce, factor) + frame(bc(), nonce, factor), 0)
                self.assertEqual(next(e['data'] for e in events if e['type']=='vitals'), bc().hex())

    def test_tx_before_anchor_even_partial_challenge_is_unprovable(self):
        for prefix in (b'', wire(b'\x65')[:2]):
            o = NativeVitalsObserver(); o.feed('rx', prefix, 0)
            result = o.feed('tx', b'X', 1)
            self.assertEqual(result[0]['reason'], 'tx_before_anchor')
            self.assertEqual(o.feed('rx', wire(b'\x65')+wire(bc()), 2), [])
            self.assertFalse(o.summary()['early_anchor'])

    def test_bad_first_frame_and_midstream_never_seek_later_anchor(self):
        for body in (b'', b'\x65\x00', bc()):
            o = NativeVitalsObserver()
            events = o.feed('rx', wire(body)+wire(b'\x65')+wire(bc()), 1)
            self.assertEqual(events[-1]['reason'], 'missing_early_anchor')
            self.assertEqual(o.summary()['body_records'], 0)
        old = anchored(); old.feed('rx', wire(pet()), 1)
        fresh = NativeVitalsObserver(); fresh.feed('rx', wire(bc()), 2)
        self.assertFalse(fresh.summary()['early_anchor'])

    def test_single_byte_anchor_is_not_authentication(self):
        o = NativeVitalsObserver()
        o.feed('rx', wire(b'\x66'), 0)
        self.assertTrue(o.summary()['early_anchor'])
        self.assertFalse(o.summary()['authentication_verified'])
        self.assertFalse(o.summary()['complete'])

    def test_other_actor_domains_and_pocket_do_not_break_stream(self):
        o = anchored()
        bodies = [b'\xbc\x03'+bytes(31), bd(3), bc(10), bd(29), bc(255), bd(4), pet(1, 19), bc(), bd(), pet()]
        events = o.feed('rx', b''.join(map(wire, bodies)), 1)
        self.assertEqual(len([e for e in events if e['type']=='frame']), len(bodies))
        self.assertEqual([e['data'] for e in events if e['type']=='vitals'], [bc().hex(),bd().hex(),pet().hex()])
        self.assertFalse(o.summary()['stopped'])

    def test_only_needed_prefix_is_decoded_for_opaque_frames(self):
        o = anchored()
        calls = []
        original = o._prefix
        def prefix(raw, count):
            calls.append(count)
            return original(raw, count)
        with patch.object(o, '_prefix', prefix):
            o.feed('rx', wire(b'\x06'+b'PRIVATE'*200), 1)
            self.assertEqual(calls, [1]); calls.clear()
            o.feed('rx', wire(b'\xbc\x03'+b'PRIVATE'*100), 2)
            self.assertEqual(calls, [1,2]); calls.clear()
            o.feed('rx', wire(pet(1, 19)), 3)
            self.assertEqual(calls, [1,3]); calls.clear()
            o.feed('tx', wire(b'PRIVATE'*200), 4)
            self.assertEqual(calls, [])

    def test_authentication_sentinels_never_escape(self):
        secret = b'SYNTHETIC-AUTH-TICKET-KEY-DO-NOT-OUTPUT'
        o = anchored(); events = []
        chunks = [('rx', wire(b'\x06'+secret)), ('rx', wire(b'\xb1'+secret)),
                  ('rx', wire(b'\xbc\xff'+secret)), ('tx', wire(secret)),
                  ('tx', wire(b'\x64'+secret)), ('tx', wire(secret)[:12])]
        for i, (direction, data) in enumerate(chunks, 1):
            events += o.feed(direction, data, i)
        events += o.finish('rx', 7) + o.finish('tx', 7)
        public = json.dumps([events, o.summary(), repr(o)])
        for forbidden in (secret.decode(), secret.hex(), wire(secret).hex()):
            self.assertNotIn(forbidden, public)
        self.assertNotIn('data', public)
        self.assertEqual(sum(e['type']=='incomplete' for e in events), 1)
        self.assertTrue(all(not parser.buffer for parser in o._parsers.values()))
        self.assertIsNone(o._factor)

    def test_bad_active_shapes_storage_and_index_stop_once(self):
        bad = [b'\xbc', b'\xbd', bc()[:-1], bc()+b'X', bd()[:-1], bd(index=14),
               pet()[:-1], pet(2,0), pet(0,3), pet(1,20)]
        for body in bad:
            with self.subTest(body=body[:3].hex()):
                o = anchored(); result = o.feed('rx', wire(body), 1)
                self.assertEqual(result[-1]['reason'], 'malformed_pet_frame')
                self.assertEqual(o.feed('rx', wire(bc()), 2), [])
                self.assertEqual(o.summary()['body_records'], 0)
                self.assertIsNone(o._factor)

    def test_parser_exception_is_fixed_no_message_or_repr(self):
        o = anchored()
        with patch.object(module, 'parse_pet_control', side_effect=ValueError('SYNTHETIC-SECRET')):
            result = o.feed('rx', wire(bc()), 1)
        self.assertEqual(result[-1]['reason'], 'malformed_pet_frame')
        self.assertNotIn('SYNTHETIC-SECRET', json.dumps([result,o.summary(),repr(o)]))

    def test_parser_field_failures_stop_without_partial_events_or_counters(self):
        cases = [(bc(), 'parse_pet_control', {}),
                 (bc(), 'parse_pet_control', {'active_slot': 1, 'stats': None}),
                 (bd(), 'parse_pet_control', {'active_slot': 1, 'index': 11}),
                 (pet(), 'pet_entry', {'slot': 1, 'stats': list(range(14)),
                                       'resource': 2035, 'name': 'Pet'})]
        for body, parser, parsed in cases:
            with self.subTest(opcode=body[0], parsed=parsed):
                o = anchored()
                with patch.object(module, parser, return_value=parsed):
                    result = o.feed('rx', wire(body), 1)
                self.assertEqual([e['type'] for e in result], ['frame', 'incomplete'])
                self.assertEqual(result[-1]['reason'], 'malformed_pet_frame')
                self.assertEqual(o.summary()['body_records'], 0)
                self.assertEqual(o.summary()['body_bytes'], 0)
                self.assertIsNone(o._factor)
                self.assertTrue(all(not p.buffer for p in o._parsers.values()))
                self.assertEqual(o.feed('rx', wire(bc()), 2), [])

    def test_time_direction_and_chunk_type_are_strict(self):
        for timestamp in (True, False, -1, float('nan'), float('inf'), '1', None, 10**1000):
            o = anchored(); events = o.feed('rx', wire(bc()), timestamp)
            self.assertEqual(events[0]['reason'], 'invalid_time')
            json.dumps(events, allow_nan=False)
        for direction in ('RX', 'rx SECRET', None, 1, ['rx']):
            o = anchored()
            self.assertEqual(o.feed(direction, b'', 1)[0]['reason'], 'invalid_direction')
        for data in (bytearray(), memoryview(b''), None, 'SECRET'):
            o = anchored(); self.assertEqual(o.feed('rx', data, 1)[0]['reason'], 'invalid_chunk')
        o = anchored(); o.feed('tx', wire(b''), 2)
        self.assertEqual(o.feed('rx', wire(bc()), 1)[0]['reason'], 'time_reversed')

    def test_chunk_and_frame_limits_clear_partial_buffers(self):
        o = anchored(); o.feed('tx', b'\x05', 1)
        events = o.feed('rx', bytes(module.MAX_CHUNK+1), 2)
        self.assertEqual(events[0]['reason'], 'chunk_limit')
        self.assertEqual(o.summary()['directions']['tx']['residual_bytes'], 1)
        o = anchored(); events = o.feed('rx', struct.pack('<HB', MAX_FRAME+1, 0), 1)
        self.assertEqual(events[0]['reason'], 'invalid_frame')
        o = anchored(); events = o.feed('tx', wire(b'')*(module.MAX_FRAMES-1), 1)
        self.assertEqual(events[-1]['reason'], 'frame_limit')
        self.assertEqual(o.summary()['frames'], 20000)
        self.assertEqual(o.feed('tx', wire(b''), 2), [])

    def test_body_record_bound_and_explicit_byte_bound(self):
        o = anchored(); events = []
        for i in range(4):
            events += o.feed('rx', wire(bd())*1024, i+1)
        self.assertEqual(events[-1]['reason'], 'body_record_limit')
        self.assertEqual(o.summary()['body_records'], 4096)
        self.assertEqual(o.summary()['body_bytes'], 4096*5)
        # Default 1MiB is an independent defense; 4096*121 already tighter.
        self.assertEqual(module.MAX_BODY_BYTES, 1024*1024)
        with patch.object(module, 'MAX_BODY_BYTES', 35):
            o = anchored(); events = o.feed('rx', wire(bc())+wire(bd()), 1)
            self.assertEqual(events[-1]['reason'], 'body_byte_limit')
            self.assertEqual(o.summary()['body_records'], 1)
            self.assertEqual(o.summary()['body_bytes'], 31)
        with patch.object(module, 'MAX_BODY_BYTES', 31):
            o = anchored(); events = o.feed('rx', wire(bc()), 1)
            self.assertEqual(events[-1]['reason'], 'body_byte_limit')

    def test_finish_partial_both_directions_retains_counts_only(self):
        o = anchored(); o.feed('rx', wire(bc())[:8], 1); o.feed('tx', b'\x01\x00', 1)
        events = o.finish('rx', 2) + o.finish('tx', 2)
        self.assertEqual(sum(e['type']=='incomplete' for e in events), 1)
        s = o.summary()
        self.assertEqual(s['directions']['rx']['residual_bytes'], 8)
        self.assertEqual(s['directions']['tx']['residual_bytes'], 2)
        self.assertFalse(s['complete'])
        self.assertEqual(o.finish('rx', 2), [])
        self.assertTrue(all(not p.buffer for p in o._parsers.values()))

    def test_empty_rx_finish_and_post_eof_inputs(self):
        o = NativeVitalsObserver()
        self.assertEqual(o.finish('rx', 0)[0]['reason'], 'missing_early_anchor')
        o.finish('tx', 0); self.assertFalse(o.summary()['complete'])
        o = anchored(); o.finish('rx', 1)
        o.feed('tx', wire(b''), 2); o.finish('tx', 3)
        self.assertTrue(o.summary()['complete'])
        self.assertEqual(o.feed('rx', b'', 4)[0]['reason'], 'data_after_finish')
        self.assertFalse(o.summary()['complete'])

    def test_detached_outputs_and_immutable_input(self):
        o = anchored(); data = wire(pet()) + wire(bc()); saved = bytes(data)
        events = o.feed('rx', data, 1); snapshot = json.loads(json.dumps(events))
        s = o.summary(); s['directions']['rx']['frames'] = -1
        s['scope'] = 'wrong'
        o.feed('rx', wire(bd()), 2)
        self.assertEqual(events, snapshot)
        self.assertEqual(data, saved)
        self.assertEqual(o.summary()['directions']['rx']['frames'], 4)
        self.assertEqual(o.summary()['scope'], 'active_pet_bc_bd_67_only')
        self.assertEqual(repr(o), '<NativeVitalsObserver>')


if __name__ == '__main__':
    unittest.main()
