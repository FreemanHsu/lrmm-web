"""T049: complete original SCT, strict malformed input and JS text preservation."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from build_skill_catalog import SOURCE_SHA256, build_catalog, javascript, parse_rows

ROOT = Path(__file__).resolve().parents[2]


def sample():
    return ''.join(f'{i}\t技能{i}\t' + '\t'.join(['0'] * 18) + '\t原文@@<b> & 空格 \r\n'
                   for i in range(1, 32)).encode('gb18030')


def load_js(path):
    result = subprocess.run(['node', '-e',
                             'process.stdout.write(JSON.stringify(require(process.argv[1])))', str(path)],
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


class CatalogStrictTests(unittest.TestCase):
    def test_literal_markers_spaces_and_markup_are_not_normalized(self):
        rows = parse_rows(sample())
        self.assertEqual(len(rows), 31)
        for i, row in enumerate(rows, 1):
            self.assertEqual(row[0], str(i))
            self.assertEqual(row[20], '原文@@<b> & 空格 ')

    def test_missing_extra_duplicate_unknown_and_reordered_rows_are_rejected(self):
        rows = sample().splitlines(keepends=True)
        variants = [b''.join(rows[:-1]), sample() + rows[-1],
                    b''.join([rows[0], rows[0], *rows[2:]]),
                    sample().replace(b'31\t', b'32\t', 1),
                    b''.join([rows[1], rows[0], *rows[2:]]), sample() + b'\r\n']
        for data in variants:
            with self.subTest(data=data[-60:]), self.assertRaises(ValueError):
                parse_rows(data)

    def test_unknown_columns_invalid_numbers_and_line_endings_are_rejected(self):
        for data in [sample().replace(b'\t0\t', b'\t?\t', 1),
                     sample().replace(b'\t0\t', b'\t', 1),
                     sample().replace(b'\t0\t', b'\t0\t0\t', 1),
                     sample().replace(b'\r\n', b'\n'), sample()[:-2]]:
            with self.subTest(data=data[:40]), self.assertRaises(ValueError):
                parse_rows(data)

    def test_invalid_encoding_replacement_controls_and_empty_text_are_rejected(self):
        for value in [b'\xff', b'\x81', b'\0', b'\x1b', b'', '\ufffd'.encode('gb18030')]:
            data = sample().replace('技能1'.encode('gb18030'), value, 1)
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_rows(data)

    def test_unpinned_file_fails_before_generating_a_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'skillinfo.sct'
            path.write_bytes(sample())
            with self.assertRaisesRegex(ValueError, 'SHA256 differs'):
                build_catalog(path)

    def test_js_keeps_text_literal_and_escapes_script_delimiters(self):
        text = '</script><img src=x onerror=alert(1)>@@&\u2028\u2029'
        data = {'entries': {'1': {'name': text}}, 'source': {}, 'scopeEvidence': {}}
        rendered = javascript(data)
        self.assertNotIn('</script>', rendered)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'catalog.js'
            path.write_text(rendered, encoding='utf-8')
            self.assertEqual(load_js(path), data)


class CatalogOriginalSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(os.environ.get('LRMM_CLIENT_ROOT', ROOT / 'client-data'))
        cls.source = root / 'data/script/skillinfo.sct'
        if not cls.source.is_file() and 'LRMM_CLIENT_ROOT' not in os.environ:
            raise unittest.SkipTest('Original SCT unavailable; set LRMM_CLIENT_ROOT for full-source checks')
        # An explicit root must fail, never silently skip a missing source.
        cls.raw = cls.source.read_bytes()
        cls.catalog = build_catalog(cls.source)

    def test_all_31_rows_match_independent_source_decode_and_hash(self):
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), SOURCE_SHA256)
        # Independent byte transform, using the committed original cipher table.
        table = json.loads((ROOT / 'gateway/cipher-table.json').read_text())
        plaintext = bytes(value ^ table[511 - 2 * (i % 256)] ^ table[247] ^ table[500]
                          for i, value in enumerate(self.raw))
        text = plaintext.decode('gb2312', errors='strict')
        self.assertEqual(text, plaintext.decode('gbk', errors='strict'))
        self.assertEqual(text, plaintext.decode('gb18030', errors='strict'))
        self.assertEqual(plaintext.count(b'\r\n'), 31)
        self.assertEqual(plaintext.count(b'@'), 0)
        lines = text[:-2].split('\r\n')
        self.assertEqual(len(lines), 31)
        for i, line in enumerate(lines, 1):
            columns = line.split('\t')
            self.assertEqual(len(columns), 21)
            self.assertEqual(self.catalog['entries'][str(i)], {
                'id': i, 'name': columns[1], 'description': columns[20],
                'scope': 'pet_candidate' if 14 <= i <= 22 else 'character', 'sourceLine': i})
        self.assertEqual(self.catalog['source']['plaintext_sha256'], hashlib.sha256(plaintext).hexdigest())

    def test_committed_catalog_rebuild_is_byte_identical_and_frozen_in_js(self):
        output = ROOT / 'web/skill-catalog.js'
        self.assertEqual(output.read_bytes(), javascript(self.catalog).encode('utf-8'))
        self.assertEqual(load_js(output), self.catalog)
        subprocess.run(['node', '-e', "const c=require(process.argv[1]); "
                        "for (const x of [c,c.entries,c.source,c.scopeEvidence,...Object.values(c.entries)]) "
                        "if (!Object.isFrozen(x)) throw Error('mutable catalog'); "
                        "const context={window:{}}; require('vm').runInNewContext("
                        "require('fs').readFileSync(process.argv[1],'utf8'),context); "
                        "if(JSON.stringify(context.window.SkillCatalog)!==JSON.stringify(c)) "
                        "throw Error('browser catalog differs');", str(output)], check=True)

    def test_historical_character_list_and_duplicate_names_do_not_infer_pet_ownership(self):
        packets = json.loads((ROOT / 'tests/fixtures/entry-packets.json').read_text())
        lists = [bytes.fromhex(packet['data']) for packet in packets if packet['data'].startswith('4a')]
        self.assertEqual(len(lists), 1)
        packet = lists[0]
        self.assertEqual(packet[1], 18)
        for at in range(2, len(packet), 8):
            self.assertEqual(self.catalog['entries'][str(packet[at])]['scope'], 'character')
        self.assertEqual(self.catalog['entries']['6']['name'], '治愈术')
        self.assertEqual(self.catalog['entries']['17']['name'], '治愈术')
        self.assertEqual(self.catalog['entries']['17']['scope'], 'pet_candidate')
        for entry in self.catalog['entries'].values():
            self.assertEqual(set(entry), {'id', 'name', 'description', 'scope', 'sourceLine'})


if __name__ == '__main__':
    unittest.main()
