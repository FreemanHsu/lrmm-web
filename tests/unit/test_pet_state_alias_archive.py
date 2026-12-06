"""T215 static archive checks, including tamper rejection; no live operations."""
import _paths
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    'pet_state_alias_archive_tool', _paths.ROOT / 'tools/verify_pet_state_alias.py')
archive_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive_tool)


class PetStateAliasArchiveTests(unittest.TestCase):
    def setUp(self):
        self.raw = archive_tool.ARCHIVE.read_bytes()
        self.archive = json.loads(self.raw)

    def test_default_does_not_access_original_sources(self):
        original = Path.read_bytes
        forbidden = {Path(row['path']) for row in archive_tool.SOURCES.values()}

        def guarded(path):
            self.assertNotIn(path, forbidden)
            return original(path)

        with patch.object(Path, 'read_bytes', guarded):
            report = archive_tool.verify()
        self.assertEqual(report['mode'], 'archive-only')
        self.assertEqual(report['original_sources_reauthenticated'], 0)
        self.assertEqual((report['windows'], report['window_bytes']), (17, 1092))
        self.assertFalse(report['live_or_deployment_or_persistence_verified'])

    def test_clean_tool_and_archive_copy_needs_no_repository_imports(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tool_path = root / 'tools/verify_pet_state_alias.py'
            tool_path.parent.mkdir()
            tool_path.write_bytes(Path(spec.origin).read_bytes())
            fixture = root / 'tests/fixtures/pet-state-alias-evidence.json'
            fixture.parent.mkdir(parents=True)
            fixture.write_bytes(self.raw)
            isolated_spec = importlib.util.spec_from_file_location('isolated_alias_tool', tool_path)
            isolated = importlib.util.module_from_spec(isolated_spec)
            isolated_spec.loader.exec_module(isolated)
            self.assertEqual(isolated.verify()['status'], 'PASS')

    def test_byte_digest_budget_and_missing_archive_reject(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'archive.json'
            for raw in (self.raw[:-1], self.raw + b' ', b'0' * (archive_tool.MAX_BYTES + 1)):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    archive_tool.verify(path)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                archive_tool.verify(path)

    def test_independent_manifest_rejects_self_rehashed_or_remapped_windows(self):
        changed = copy.deepcopy(self.archive)
        changed['windows'][0]['hex'] = '00' + changed['windows'][0]['hex'][2:]
        changed['windows'][0]['sha256'] = archive_tool.sha(bytes.fromhex(changed['windows'][0]['hex']))
        missing = copy.deepcopy(self.archive)
        missing['windows'].pop()
        moved = copy.deepcopy(self.archive)
        moved['windows'][0]['file_offset'] += 1
        source = copy.deepcopy(self.archive)
        source['sources']['client']['sha256'] = '0' * 64
        for archive in (changed, missing, moved, source):
            with self.assertRaises(ValueError):
                archive_tool.verify_contents(archive)

    def test_semantics_independently_rejects_pointer_state_owner_dispatch_and_call_changes(self):
        # Bypass checksum validation deliberately: semantic checks still reject.
        original = archive_tool.reader(self.archive['windows'])
        for address in (0x41402a, 0x415092, 0x414f08, 0x41bfc5, 0x41c074,
                        0x42d3a4, 0x42ceb3, 0x40dca8, 0x40dcaf, 0x404220):
            def changed(start, length):
                raw = bytearray(original(start, length))
                if start <= address < start + length:
                    raw[address-start] ^= 1
                return bytes(raw)
            with self.subTest(address=hex(address)), self.assertRaises(ValueError):
                archive_tool.verify_semantics(changed)

    def test_full_source_missing_is_not_silently_downgraded(self):
        original = Path.read_bytes
        client = Path(archive_tool.SOURCES['client']['path'])

        def missing(path):
            if path == client:
                raise FileNotFoundError('Synthetic unavailable original')
            return original(path)

        with patch.object(Path, 'read_bytes', missing), self.assertRaises(FileNotFoundError):
            archive_tool.verify(full_source=True)


if __name__ == '__main__':
    unittest.main()
