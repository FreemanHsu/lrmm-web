"""Offline codecs: synthetic boundaries and one checked-in historical A7.

No network, settings, external resource files or asset-cache access.
"""
import _paths
import json
import struct
import unittest

from npc import npc_dialog, npc_request, system_message


def dialog(npc=0, items=()):
    return struct.pack('<BHB', 0xa7, npc, len(items)) + b''.join(
        struct.pack('<H', item_id) + text + b'\0' for item_id, text in items)


class NpcRequestTests(unittest.TestCase):
    def test_default_and_little_endian_boundaries(self):
        self.assertEqual(npc_request(0), bytes.fromhex('a600000100'))
        self.assertEqual(npc_request(63, 256), bytes.fromhex('a63f000001'))
        self.assertEqual(npc_request(32, 0x1234), bytes.fromhex('a620003412'))
        self.assertEqual(npc_request(63, 65535), bytes.fromhex('a63f00ffff'))

    def test_strict_integer_arguments(self):
        class IntSubclass(int):
            pass
        for value in (True, False, 1.0, '1', None, [], {}, b'1', IntSubclass(1)):
            with self.subTest(npc=value), self.assertRaises(ValueError):
                npc_request(value)
            with self.subTest(choice=value), self.assertRaises(ValueError):
                npc_request(1, value)

    def test_out_of_range_arguments(self):
        for npc in (-1, 64, 256, 65535):
            with self.subTest(npc=npc), self.assertRaises(ValueError):
                npc_request(npc)
        for choice in (-1, 65536, 2 ** 64):
            with self.subTest(choice=choice), self.assertRaises(ValueError):
                npc_request(0, choice)

    def test_local_close_cannot_encode_choice_zero(self):
        for npc in range(64):
            with self.subTest(npc=npc), self.assertRaises(ValueError):
                npc_request(npc, 0)


class NpcDialogTests(unittest.TestCase):
    def test_historical_snow_teleport_dialog(self):
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        packet = bytes.fromhex(fixture['dialog_packet'])
        result = npc_dialog(packet)
        self.assertEqual(result['npc'], 32)
        self.assertEqual([item['id'] for item in result['items']], list(range(0, 1)) + list(range(2, 8)))
        self.assertTrue(result['text'].startswith('oh~,'))
        self.assertEqual(result['text'], result['items'][0]['text'])
        self.assertEqual(result['options'], result['items'][1:])
        self.assertEqual(result['options'][0], {'id': 2, 'text': '[布鲁迈雪地传送]',
                                              'text_encoding_valid': True})
        self.assertTrue(result['text_encoding_valid'])
        self.assertTrue(all(item['text_encoding_valid'] for item in result['items']))
        for length in range(len(packet)):
            with self.subTest(length=length), self.assertRaises(ValueError):
                npc_dialog(packet[:length])

    def test_zero_items_are_structure_only(self):
        for npc in (0, 63):
            self.assertEqual(npc_dialog(dialog(npc)),
                             {'npc': npc, 'items': [], 'text': '',
                              'text_encoding_valid': True, 'options': []})

    def test_single_body_preserves_first_id(self):
        self.assertEqual(npc_dialog(dialog(63, [(513, '正文'.encode('gb18030'))])),
                         {'npc': 63, 'items': [{'id': 513, 'text': '正文',
                                               'text_encoding_valid': True}],
                          'text': '正文', 'text_encoding_valid': True, 'options': []})

    def test_nonordinal_duplicate_and_zero_option_ids_are_preserved(self):
        packet = dialog(1, [(17, b'body'), (256, b'next'), (0, b''), (256, b'again')])
        result = npc_dialog(packet)
        self.assertEqual(result, {'npc': 1,
            'items': [{'id': 17, 'text': 'body', 'text_encoding_valid': True},
                      {'id': 256, 'text': 'next', 'text_encoding_valid': True},
                      {'id': 0, 'text': '', 'text_encoding_valid': True},
                      {'id': 256, 'text': 'again', 'text_encoding_valid': True}],
            'text': 'body', 'text_encoding_valid': True,
            'options': [{'id': 256, 'text': 'next', 'text_encoding_valid': True},
                        {'id': 0, 'text': '', 'text_encoding_valid': True},
                        {'id': 256, 'text': 'again', 'text_encoding_valid': True}]})
        self.assertEqual(npc_request(result['npc'], result['options'][0]['id']),
                         bytes.fromhex('a601000001'))

    def test_full_u8_item_count_is_allowed(self):
        result = npc_dialog(dialog(0, [(i, b'') for i in range(255)]))
        self.assertEqual(len(result['items']), 255)
        self.assertEqual(len(result['options']), 254)
        self.assertEqual(result['items'][-1], {'id': 254, 'text': '', 'text_encoding_valid': True})

    def test_gb18030_and_replacement_decoding(self):
        text = '中文𠀀'
        self.assertEqual(npc_dialog(dialog(items=[(0, text.encode('gb18030'))]))['text'], text)
        self.assertEqual(npc_dialog(dialog(items=[(0, b'\xff')]))['text'], '\ufffd')

    def test_encoding_proof_is_per_item_and_never_inferred_from_replacement_character(self):
        valid = '中文𠀀\ufffd@'.encode('gb18030')
        result = npc_dialog(dialog(items=[(17, valid), (256, b'\xff@@'), (2, b'\x81@@')]))
        self.assertTrue(result['text_encoding_valid'])
        self.assertEqual([item['text_encoding_valid'] for item in result['items']], [True, False, True])
        self.assertEqual([item['text'] for item in result['items']], ['中文𠀀\ufffd@', '\ufffd@@', '丂@'])
        self.assertEqual([item['id'] for item in result['items']], [17, 256, 2])
        self.assertEqual(result['options'], result['items'][1:])
        result = npc_dialog(dialog(items=[(0, b'\x81@\x81@@\x81'), (2, b'valid@')]))
        self.assertFalse(result['text_encoding_valid'])
        self.assertEqual(result['text'], '丂丂@\ufffd')
        self.assertTrue(result['options'][0]['text_encoding_valid'])

    def test_original_281_text_is_preserved_for_display_projection(self):
        text = ('arlen1707：@    您好,欢迎您来到<<猎人mm单机版>>@@'
                '    我是传送师，可以让您传送到想去的地方，但您必须携带传送戒指，'
                '而且每次传送需要收取500GP的费用。')
        options = [(i, label.encode('gb18030')) for i, label in enumerate(
            ('传送至 贝赫鲁', '传送至 黑尔斯波', '传送至 米格瑞塔',
             '传送至 马吉利塔', '传送至 罗林克斯平原', '传送至 鲁狄斯'), 2)]
        result = npc_dialog(dialog(items=[(0, text.encode('gb18030')), *options]))
        self.assertEqual(result['text'], text)
        self.assertTrue(result['text_encoding_valid'])
        self.assertEqual([item['id'] for item in result['options']], list(range(2, 8)))

    def test_maximum_total_length(self):
        packet = dialog(items=[(65535, b'x' * 993)])
        self.assertEqual(len(packet), 1000)
        self.assertEqual(npc_dialog(packet)['text'], 'x' * 993)
        with self.assertRaises(ValueError):
            npc_dialog(dialog(items=[(0, b'x' * 994)]))

    def test_bad_header_opcode_and_npc(self):
        for packet in (b'', b'\xa7', b'\xa7\0', b'\xa7\0\0', b'\xa6\0\0\0',
                       dialog(64), dialog(256), dialog(65535)):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                npc_dialog(packet)

    def test_truncated_ids_text_counts_and_unexpected_tail(self):
        for packet in (b'\xa7\0\0\1', b'\xa7\0\0\1\x12',
                       b'\xa7\0\0\1\x12\x34', b'\xa7\0\0\1\x12\x34text',
                       b'\xa7\0\0\2\0\0\0', dialog() + b'\0',
                       dialog(items=[(0, b'body')]) + b'\0'):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                npc_dialog(packet)

    def test_binary_input_only(self):
        for value in (None, True, 4, '', 'a7000000', [0xa7, 0, 0, 0], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                npc_dialog(value)
        self.assertEqual(npc_dialog(bytearray(dialog())), npc_dialog(dialog()))


class SystemMessageTests(unittest.TestCase):
    def test_zero_args_preserves_number_without_inventing_text(self):
        self.assertEqual(system_message(bytes.fromhex('f3341200')),
                         {'message_id': 0x1234, 'args': []})
        self.assertEqual(system_message(bytes.fromhex('f3000000')),
                         {'message_id': 0, 'args': []})

    def test_ten_args_and_little_endian(self):
        args = [0, 1, 256, 0x1234, 65535, 5, 6, 7, 8, 9]
        packet = bytes.fromhex('f3ffff0a') + struct.pack('<10H', *args)
        self.assertEqual(system_message(packet), {'message_id': 65535, 'args': args})
        self.assertEqual(system_message(bytes.fromhex('f309000200013412')),
                         {'message_id': 9, 'args': [256, 0x1234]})

    def test_eleven_args_rejected_even_with_exact_length(self):
        with self.assertRaises(ValueError):
            system_message(bytes.fromhex('f301000b') + bytes(22))
        with self.assertRaises(ValueError):
            system_message(bytes.fromhex('f301000b') + bytes(20))

    def test_every_truncation_and_tail_rejected(self):
        packet = bytes.fromhex('f309000a') + bytes(20)
        for length in range(len(packet)):
            with self.subTest(length=length), self.assertRaises(ValueError):
                system_message(packet[:length])
        for packet in (packet + b'\0', bytes.fromhex('f309000000'),
                       bytes.fromhex('f309000100'), bytes.fromhex('f3090001000000'),
                       bytes.fromhex('a7090000')):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                system_message(packet)

    def test_binary_input_only(self):
        for value in (None, True, 4, '', 'f3000000', [0xf3, 0, 0, 0], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                system_message(value)
        self.assertEqual(system_message(bytearray.fromhex('f3000000')),
                         {'message_id': 0, 'args': []})


if __name__ == '__main__':
    unittest.main()
