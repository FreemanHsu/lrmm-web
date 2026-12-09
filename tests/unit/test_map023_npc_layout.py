"""T638 pure SCT layout boundaries; no client resources or configuration."""
import _paths
import unittest
from build_npc_assets import parse_npc
from protocol import crypt, TABLE


def encoded(text):
    return crypt(text.encode('gb18030'), 123, TABLE[500])


def sct(resource=39, kind=8, count=1, rows=('正文', '菜单')):
    header = f'{resource}\t名字\t5\t5\t0\t{kind}\t{count}\r\n'
    return header + ''.join(text + '\t'*6 + '\r\n' for text in rows)


class Map023NpcLayoutTests(unittest.TestCase):
    def test_only_known_type8_identity_and_layout(self):
        # T1014 independently verified the same original type8 layout for38.
        for resource in (38, 39):
            meta = parse_npc(encoded(sct(resource=resource)), resource)
            self.assertEqual((meta['resource'], meta['sprite'], meta['loop_delay_flag'],
                              meta['raw_field4'], meta['menu_type'], meta['body_count']),
                             (resource, 5, 5, 0, 8, 1))
        for resource in (40, 210, 223):
            with self.subTest(resource=resource), self.assertRaises(ValueError):
                parse_npc(encoded(sct(resource=resource)), resource)

    def test_type8_body_count_row_count_empty_text_and_padding_rejected(self):
        cases = [sct(count=0), sct(count=2), sct(rows=()), sct(rows=('正文',)),
                 sct(rows=('正文', '菜单', '多余')), sct(rows=('', '菜单')),
                 sct(rows=('正文', '')), sct().replace('正文\t', '正文\t坏', 1),
                 sct().replace('正文\t', '正文', 1),
                 sct().replace('正文\t', '正文\t\t', 1), sct()+'\r\n']
        for text in cases:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_npc(encoded(text), 39)

    def test_223_keeps_existing_type51_empty_body_contract(self):
        self.assertEqual(parse_npc(encoded(sct(223, 51, 0, ())), 223)['menu_type'], 51)
        for text in (sct(223, 51, 1, ()), sct(223, 51, 0, ('正文',)), sct(223, 8, 1)):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_npc(encoded(text), 223)

    def test_identity_header_shape_and_byte_bounds(self):
        for resource in (39, 223):
            valid = sct() if resource == 39 else sct(223, 51, 0, ())
            cases = [valid.replace(str(resource)+'\t', '99\t', 1),
                     valid.replace('名字\t', '', 1), valid.replace('名字\t', '名字\t额外\t', 1),
                     valid.replace('\t5\t5\t0', '\t1000\t5\t0', 1),
                     valid.replace('\t5\t5\t0', '\t5\t256\t0', 1),
                     valid.replace('\t5\t5\t0', '\t5\t5\t-1', 1)]
            for text in cases:
                with self.subTest(resource=resource, text=text), self.assertRaises(ValueError):
                    parse_npc(encoded(text), resource)


if __name__ == '__main__':
    unittest.main()
