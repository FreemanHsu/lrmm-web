"""Synthetic codec/session cases; no network or real delivery claim."""
import _paths
import unittest
import struct
from chat import (ChatState, MAX_MESSAGES, MAX_REQUESTS, whisper_request,
                  channel_request, parse_channel,
                  whisper_request_bytes, parse_whisper, parse_whisper_failure)


class WhisperCodecTests(unittest.TestCase):
    def test_native_layout_and_recipient_policy(self):
        self.assertEqual(whisper_request('Player2', 'hello /#%'),
                         b'\x7ePlayer2\0hello /#%\0')
        self.assertEqual(len(whisper_request('A'*12, 'B'*127)), 142)
        self.assertEqual(whisper_request_bytes(b'', b''), b'\x7e\0\0')
        name, message = '小明'.encode('gbk'), '你好'.encode('gbk')
        native = whisper_request_bytes(name, message)
        self.assertEqual(parse_whisper(native),
                         dict(channel='whisper', sender='小明', text='你好'))
        with self.assertRaises(ValueError): whisper_request('小明', 'hello')
        self.assertEqual(whisper_request('Player2', '你好'),
                         b'\x7ePlayer2\0\xc4\xe3\xba\xc3\0')

    def test_chinese_mixed_text_byte_limit_and_literal_prefix(self):
        for line in ('你'*63, '你'*63+'a', 'a'*125+'好', ' /世界 你好！　',
                     '#秘密', '$“你好，朋友……”', '【测试】１２３ＡＢＣ～'):
            with self.subTest(line=line):
                wire = whisper_request('A', line)
                self.assertEqual(wire, b'\x7eA\0'+line.encode('gbk')+b'\0')
                self.assertEqual(parse_whisper(wire)['text'], line)
        for line in ('你'*64, 'a'*126+'好', '　 ', '\u200b', '私聊\ufffd', '你\n',
                     '你\0', 'a\u0085', '\ufeff', '𠀀', '龦', '你🙂'):
            with self.subTest(line=line), self.assertRaises(ValueError) as err:
                whisper_request('A', line)
            self.assertNotIn(line, str(err.exception))

    def test_supported_double_byte_repertoire_round_trips_in_both_codecs(self):
        chars = (''.join(chr(n) for n in range(0x4e00, 0x9fa6)) +
                 ''.join(chr(n) for n in range(0xff01, 0xff5f)) +
                 '　〇、。…—·“”‘’《》〈〉「」『』【】￥')
        for start in range(0, len(chars), 63):
            line = chars[start:start+63]
            wire = whisper_request('A', line)
            self.assertEqual(len(wire), 4+2*len(line))
            self.assertEqual(wire[3:-1], line.encode('gbk'))
            self.assertEqual(parse_whisper(wire)['text'], line)

    def test_no_lossy_encoding_or_command_expansion(self):
        for name, text in [('A'*13, 'b'), ('A', 'b'*128), ('', 'b'), ('A', ''),
                           ('A B', 'b'), (' A', 'b'), ('A', '\n'), ('A', '\0'),
                           ('A', '\x7f'), ('A', '\t'), ('A', '   '),
                           ('A', '\ud800'), ('A', '🙂'), (True, 'b'), ('A', b'b')]:
            with self.subTest(name=name, text=text), self.assertRaises(ValueError):
                whisper_request(name, text)
        self.assertEqual(whisper_request('A', '/world hi')[0], 0x7e)
        for fields in [(b'A\0B', b'x'), (b'A', b'x\0'), (b'A'*13, b'x'),
                       (b'A', b'x'*128), ('A', b'x'), (b'A', bytearray(b'x'))]:
            with self.assertRaises(ValueError): whisper_request_bytes(*fields)

    def test_rx_byte_boundaries_and_no_trailing_acceptance(self):
        wire = b'\x7e' + ('明'*6).encode('gbk') + b'\0' + b'x'*127 + b'\0'
        self.assertEqual(parse_whisper(wire)['sender'], '明'*6)
        self.assertEqual(parse_whisper(b'\x7e\0\0')['text'], '')
        self.assertEqual(parse_whisper_failure(b'\x7fA\0'),
                         dict(channel='whisper', recipient='A', reason='server_whisper_failed'))
        for packet, parser in [(wire, parse_whisper), (b'\x7fA\0', parse_whisper_failure)]:
            for cut in range(len(packet)):
                with self.subTest(cut=cut), self.assertRaises(ValueError): parser(packet[:cut])
            for bad in (packet+b'\0', packet+b'x', bytearray(packet), None, b'\x00'+packet[1:]):
                with self.assertRaises(ValueError): parser(bad)
        for wire in (b'\x7e'+b'a'*13+b'\0x\0', b'\x7eA\0'+b'x'*128+b'\0',
                     b'\x7e\xff\0x\0', b'\x7eA\0\x81\0'):
            with self.assertRaises(ValueError): parse_whisper(wire)


class ChannelCodecTests(unittest.TestCase):
    def test_local_emotes_are_exact_script_rows_one_through_fifteen(self):
        for suffix in 'abcdefghijklmno':
            text = '@' + suffix
            wire = text.encode('ascii') + b'\0'
            self.assertEqual(channel_request('local', text), b'\x7d' + wire)
            self.assertEqual(parse_channel(b'\x7d\x34\x12A\0' + wire)['text'], text)
            self.assertEqual(whisper_request('A', text), b'\x7eA\0' + wire)
            with self.assertRaises(ValueError):
                channel_request('party', text, envelope=b'UID!\x02', party_id=513)
        for text in ('@', '@A', '@p', '@q', '@go', '@stop', '@x', '@o ', ' @a', '@a@b',
                     '@a\n', '@a\0', '@a你好', '＠ａ'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                channel_request('local', text)

    def test_different_channel_layouts_and_byte_limits(self):
        for text in ('附近你好', '中'*63+'x'):
            wire = text.encode('gbk')+b'\0'
            self.assertEqual(channel_request('local', text), b'\x7d'+wire)
            self.assertEqual(channel_request('party', text, envelope=b'UID!\x02', party_id=513),
                             b'\xc9\x0aUID!\x01\x02'+wire)
            self.assertEqual(parse_channel(b'\x7d\x01\x02A\0'+wire),
                             dict(channel='local', sender='A', entity_id=513, text=text))
            self.assertEqual(parse_channel(b'\xc9\x0aA\0'+wire),
                             dict(channel='party', sender='A', text=text))
        for text in ('中'*64, '/command', ' $party', '#guild', '@hello', '你\0x', '🙂'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                channel_request('local', text)
        for channel, envelope, party in [('party', None, 3), ('party', b'UID!\x04', 3),
                                         ('party', b'UID!\x01', True), ('local', b'UID!\0', 1),
                                         ('guild', None, None)]:
            with self.assertRaises(ValueError):
                channel_request(channel, 'hello', envelope=envelope, party_id=party)

    def test_strict_channel_rx_and_party_membership(self):
        for head in (b'\x7d\x34\x12', b'\xc9\x0a'):
            data = head+b'A\0hello\0'
            for cut in range(len(data)):
                with self.assertRaises(ValueError):
                    parse_channel(data[:cut])
            for invalid in (data+b'\0', head+b'A\0\x81\0', head+b'A'*13+b'\0text\0',
                            head+b'A\0'+b'x'*128+b'\0', b'\xc9\x0bA\0text\0'):
                with self.assertRaises(ValueError):
                    parse_channel(invalid)
        state = ChatState(3)
        self.assertIsNone(state.receive(3, data))
        self.assertEqual(state.snapshot()['messages'], [])


class WhisperStateTests(unittest.TestCase):
    def test_send_has_no_delivery_ack_and_failure_not_guessed(self):
        state = ChatState(12)
        self.assertEqual(state.prepare(12, 'r1', 'B', 'hello'), b'\x7eB\0hello\0')
        self.assertEqual(state.sent(12, 'r1')['status'], 'sent_unconfirmed')
        state.prepare(12, 'r2', 'B', 'hello again')
        state.sent(12, 'r2')
        incoming = state.receive(12, b'\x7eB\0hello\0')
        self.assertEqual(incoming['status'], 'received')
        failure = state.receive(12, b'\x7fB\0')
        self.assertIsNone(failure['request_id'])
        self.assertEqual(failure['status'], 'rejected')
        self.assertEqual([r['status'] for r in state.snapshot()['messages'][:2]],
                         ['sent_unconfirmed']*2)

    def test_duplicate_before_after_io_and_uncertain_never_resends(self):
        state = ChatState(1)
        state.prepare(1, 'r', 'B', 'hello')
        self.assertIsNone(state.prepare(1, 'r', 'B', 'hello'))
        with self.assertRaises(ValueError): state.prepare(1, 'r', 'B', 'different')
        state.uncertain(1, 'r')
        self.assertEqual(state.sent(1, 'r')['status'], 'unconfirmed')
        self.assertIsNone(state.prepare(1, 'r', 'B', 'hello'))
        self.assertEqual(state.snapshot()['request_count'], 1)

    def test_epoch_close_and_fresh_state_no_replay(self):
        for epoch in (True, -1, '1', 1.5):
            with self.assertRaises(ValueError): ChatState(epoch)
        state = ChatState(2)
        state.prepare(2, 'r', 'B', 'hello')
        for epoch in (1, 3, True, '2'):
            for call in (lambda: state.prepare(epoch, 's', 'B', 'hello'),
                         lambda: state.receive(epoch, b'\x7eB\0hi\0'),
                         lambda: state.sent(epoch, 'r')):
                with self.assertRaises(ValueError): call()
        state.close()
        state.close()
        self.assertTrue(state.snapshot()['messages'][0]['prior_session'])
        self.assertEqual(state.snapshot()['messages'][0]['status'], 'unconfirmed')
        with self.assertRaises(ValueError): state.receive(2, b'\x7eB\0hi\0')
        with self.assertRaises(ValueError): state.sent(2, 'r')
        self.assertEqual(ChatState(3).snapshot()['messages'], [])

    def test_bounded_requests_outlive_ring_eviction(self):
        state = ChatState(1)
        for i in range(MAX_REQUESTS):
            state.prepare(1, str(i), 'B', 'hello')
        self.assertEqual(len(state.snapshot()['messages']), MAX_MESSAGES)
        self.assertIsNone(state.prepare(1, '0', 'B', 'hello'))
        with self.assertRaises(ValueError): state.prepare(1, 'overflow', 'B', 'hello')
        for _ in range(MAX_MESSAGES+1): state.receive(1, b'\x7eB\0hi\0')
        self.assertEqual(len(state.snapshot()['messages']), MAX_MESSAGES)
        self.assertEqual(state.sent(1, '0')['status'], 'sent_unconfirmed')
        replay = state.request('0')
        replay['status'] = 'fake'
        self.assertEqual(state.request('0')['status'], 'sent_unconfirmed')
        self.assertEqual(state.snapshot()['request_count'], MAX_REQUESTS)

    def test_invalid_input_atomic_and_snapshots_detached(self):
        state = ChatState(1)
        for request_id in ('', 'x'*129, None, [], 'a\nb'):
            with self.assertRaises(ValueError): state.prepare(1, request_id, 'B', 'hi')
        for wire in (b'', b'\x7eB\0unterminated', b'\x7fB\0tail', b'\xf3\0', None):
            with self.assertRaises(ValueError): state.receive(1, wire)
        self.assertEqual(state.snapshot()['messages'], [])
        row = state.receive(1, b'\x7eB\0<b>hi</b>\0')
        row['text'] = 'changed'
        view = state.snapshot()
        view['messages'][0]['text'] = 'changed'
        self.assertEqual(state.snapshot()['messages'][0]['text'], '<b>hi</b>')
        with self.assertRaises(ValueError): state.sent(1, 'absent')


class ExistingMultiplayerIdentityTests(unittest.TestCase):
    def test_player_and_three_pet_slots_share_owner_but_keep_distinct_keys(self):
        from entry import entity_entry, entity_motion
        # Native MakeNewHero/Hench and MakeMovingHero fixed header layouts.
        # Empty synthetic appearance/guild/effect fields, plus 6A's extra byte/word.
        for kind in range(4):
            actor, direction, resource = 513, 7, (2 if kind == 3 else 208)
            for opcode in (0x6a, 0x6b):
                wire = bytes([opcode]) + struct.pack('<HHBBBHI B',
                    kind << 13 | actor << 3 | direction, resource << 5 | 5,
                    0, 133, 100, 15, 0x12345678, 1) + b'Remote\0'
                entity = entity_entry(wire + bytes((55 if opcode == 0x6a else 52) if kind == 3 else 1))
                self.assertEqual(entity['key'], f'{kind}:{actor}')
                self.assertEqual(entity['direction'], direction)
                self.assertEqual(entity['name'], 'Remote')
                self.assertEqual(entity['cell'], [133, 100])
            moving = b'\x6c' + struct.pack('<HHB4BIHIB',
                kind << 13 | actor, resource << 5 | 5, 0,
                133, 100, 134, 101, 98765, 15, 0x12345678, 1) + b'Remote\0'
            entity = entity_entry(moving + bytes(52 if kind == 3 else 1))
            motion = entity_motion(b'\x78' + struct.pack('<HB4BI', kind << 13 | actor,
                                   5, 133, 100, 134, 101, 98765))
            self.assertEqual(entity['key'], motion['key'])
            self.assertEqual(entity['target'], motion['target'])
            self.assertEqual(entity['deadline'], motion['deadline'])


if __name__ == '__main__': unittest.main()
