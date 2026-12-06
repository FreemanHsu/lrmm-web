"""Offline archive integrity, semantic corruption, and clean-copy isolation."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('starter_archive', ROOT / 'tools/verify_starter_source_archive.py')
archive_tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(archive_tool)


class StarterSourceArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive, cls.report = archive_tool.load_archive()

    def test_archive_fixed_inventory_and_budget(self):
        self.assertEqual(self.report['windows'], 59)
        self.assertEqual(self.report['window_bytes'], 10984)
        self.assertEqual(self.report['lua_bytes'], 1975)
        self.assertEqual(self.report['direct_calls'], 24)
        self.assertEqual(self.report['dispatches'], 5)
        self.assertEqual(self.report['lua_choice2_calls'], 25)
        self.assertLess(archive_tool.ARCHIVE.stat().st_size, 100000)

    def test_clean_copy_without_original_sources_or_repository_imports(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'tools').mkdir()
            (root / 'tests/fixtures').mkdir(parents=True)
            script = root / 'tools/verify_starter_source_archive.py'
            shutil.copyfile(ROOT / 'tools/verify_starter_source_archive.py', script)
            shutil.copyfile(archive_tool.ARCHIVE, root / 'tests/fixtures/starter-source-evidence.json')
            # A separate isolated process may read only its clean copy and Python
            # installation. This forbids the original /private/tmp and repo files.
            program = '''import os, runpy, sys
root, script = sys.argv[1:]
allowed = (os.path.realpath(root), os.path.realpath(sys.base_prefix))
def audit(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.path.realpath(args[0])
        if not any(path == p or path.startswith(p + os.sep) for p in allowed):
            raise RuntimeError('Unexpected external read: ' + path)
sys.addaudithook(audit)
sys.argv = [script]
runpy.run_path(script, run_name='__main__')
'''
            result = subprocess.run([sys.executable, '-I', '-B', '-c', program, str(root), str(script)],
                                    cwd=root, text=True, capture_output=True, check=True)
            report = json.loads(result.stdout)
            self.assertEqual(report['mode'], 'archive-only')
            self.assertEqual(report['original_sources_reauthenticated'], 0)
            self.assertFalse(report['live_or_deployment_or_persistence_verified'])

    def test_whole_archive_corruption_missing_and_oversize_fail(self):
        raw = archive_tool.ARCHIVE.read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'evidence.json'
            for data in (raw[:-1], raw + b' ', b'x' * 100001):
                with self.subTest(size=len(data)):
                    path.write_bytes(data)
                    with self.assertRaises(ValueError):
                        archive_tool.load_archive(path)
            with self.assertRaises(FileNotFoundError):
                archive_tool.load_archive(Path(folder) / 'missing.json')

    def test_manifest_and_rehashed_window_corruption_fail(self):
        for mutation in ('missing', 'reorder', 'byte', 'rehash', 'offset', 'source', 'mapping', 'lua'):
            bad = copy.deepcopy(self.archive)
            row = bad['windows'][0]
            if mutation == 'missing':
                bad['windows'].pop()
            elif mutation == 'reorder':
                bad['windows'][0], bad['windows'][1] = bad['windows'][1], bad['windows'][0]
            elif mutation in ('byte', 'rehash'):
                raw = bytearray.fromhex(row['hex'])
                raw[0] ^= 1
                row['hex'] = raw.hex()
                if mutation == 'rehash':
                    row['sha256'] = archive_tool.sha(raw)
            elif mutation == 'offset':
                row['file_offset'] += 1
            elif mutation == 'source':
                bad['sources']['server']['sha256'] = '0' * 64
            elif mutation == 'mapping':
                bad['address_mapping']['server']['va_start'] += 1
            else:
                raw = bytearray.fromhex(bad['quest534']['hex'])
                raw[-1] ^= 1
                bad['quest534']['hex'] = raw.hex()
                bad['quest534']['sha256'] = archive_tool.sha(raw)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                archive_tool.verify_contents(bad)

    def test_semantic_machine_checks_reject_without_checksum_layer(self):
        windows = {(r['source'], r['va'], r['end_exclusive']): bytes.fromhex(r['hex'])
                   for r in self.archive['windows']}
        for source, address in (
            ('server', 0x8078041),       # E8 target
            ('client', 0x415024 + 0xa4), # compact dispatch index
            ('server', 0x812cdd8 + 4 * (0x9f - 0x3f)),
            ('server', 0x807800b),       # allow-insufficient argument
            ('server', 0x8095268),       # variant -> record30
            ('server', 0x809c2de),       # revive state write
            ('client', 0x404212),        # A4 HP reduction
            ('server', 0x8127b84),       # 0.5f rounding constant
        ):
            bad = dict(windows)
            for key, raw in windows.items():
                name, lo, hi = key
                if name == source and lo <= address < hi:
                    changed = bytearray(raw)
                    changed[address - lo] ^= 1
                    bad[key] = bytes(changed)
            with self.subTest(source=source, address=hex(address)), self.assertRaises(ValueError):
                archive_tool.verify_machine_semantics(archive_tool.window_reader(bad))

    def test_bounded_reader_rejects_unknown_and_overlap_disagreement(self):
        read = archive_tool.window_reader({('server', 10, 12): b'ab', ('server', 11, 13): b'cd'})
        for address, size in ((9, 1), (10, 0), (10, -1), (11, 1), (12, 2)):
            with self.subTest(address=address, size=size), self.assertRaises(ValueError):
                read('server', address, size)

    def test_lua_semantics_reject_actor_guard_order_and_return_changes(self):
        script = bytes.fromhex(self.archive['quest534']['hex'])
        top = archive_tool.LuaReader(script).prototype()
        code_offset = top['children'][0]['code_offset']
        code = top['children'][0]['code']
        replacements = {
            7: code[6] ^ (1 << 14),       # choice1 constant
            18: code[17] ^ (1 << 14),     # choice2 false jump
            20: code[19] | (1 << 23),     # actor cnum -> reqNumber
            21: code[24],                 # EndQuest161 -> EndQuest162
            22: code[21] ^ (1 << 14),     # retain call result
            31: 22,                      # unexpected body control flow
            139: code[138] ^ (1 << 14),   # terminal control flow
        }
        for pc, replacement in replacements.items():
            bad = bytearray(script)
            struct.pack_into('<I', bad, code_offset + (pc - 1) * 4, replacement)
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                archive_tool.verify_lua(bytes(bad))
        bad = script.replace(b'NPC_QUEST_383', b'NPC_QUEST_384')
        with self.assertRaises(ValueError):
            archive_tool.verify_lua(bad)

    def test_full_source_is_explicit_and_wrong_first_source_fails(self):
        with patch.object(archive_tool.Path, 'read_bytes', return_value=b'wrong source') as read:
            with self.assertRaisesRegex(ValueError, 'Original full source differs'):
                archive_tool.full_source_check(self.archive)
            self.assertEqual(read.call_count, 1)


if __name__ == '__main__':
    unittest.main()
