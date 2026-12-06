"""T163 offline contract checks; no original resources, configuration or network."""
import _paths
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_character_heads as heads


class CharacterHeadsBuilderTests(unittest.TestCase):
    def test_candidate_values_are_tints_not_file_indices(self):
        rows = heads.check_archive()
        self.assertEqual([r['avatar_heads'] for r in rows], [
            [8569, 23017, 22176], [10719, 23938, 32736],
            [5624, 19848, 19008], [605, 21928, 24288]])
        self.assertEqual(set(heads.SOURCE_SHA256), {'MixMaster.exe'} | {
            f'data/sprite/{prefix}{t}00.{ext}' for t in range(4)
            for prefix, ext in [('hg', 'ina'), ('hh', 'an')]})

    def test_sprite_tint_masks_bit15_and_preserves_zero_alpha_distinction(self):
        # Hand-calculated I=16; 0x2179 RGB555 channels=(8,11,25), products=(4,5,12).
        self.assertEqual(heads.tint_word(16, 8569, 'RGB555'), 4268)
        self.assertEqual(heads.tint_word(16, 8569, 'RGB565'), 8524)
        self.assertEqual(heads.tint_word(31, 0x8000, 'RGB555'), 0)
        self.assertEqual(heads.tint_word(0x7c10, 8569, 'RGB555'), 4268)
        self.assertEqual(heads.rgba(None, 'RGB555'), (0, 0, 0, 0))
        self.assertEqual(heads.rgba(0, 'RGB555'), (0, 0, 0, 255))
        self.assertEqual(heads.rgba(0xffdf, 'RGB565'), (255, 250, 255, 255))
        for fmt in ('RGB555', 'RGB565'):
            for invalid in (-1, 65535, 65536, True, None):
                with self.assertRaises(heads.BuildError):
                    heads.tint_word(16, invalid, fmt)
        with self.assertRaises(heads.BuildError):
            heads.tint_word(16, 8569, 'RGB888')

    def test_invalid_type_is_rejected_before_parsing(self):
        for invalid in (-1, 4, True, '0'):
            with self.assertRaisesRegex(heads.BuildError, 'Unsupported type'):
                heads.reference(b'', b'', invalid)

    def test_output_guard_rejects_web_and_sibling_prefix(self):
        for path in (heads.ROOT / 'web', heads.ROOT / 'var/t163-character-heads-other'):
            with self.assertRaises(heads.BuildError):
                heads.checked_output(path)

    def test_missing_sources_report_all_and_invalidate_previous_success(self):
        heads.OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='unit-', dir=heads.OUTPUT) as temporary:
            output = Path(temporary)
            (output / heads.MANIFEST).write_text('{"supported":true}')
            with patch.object(heads, 'configured_client_root', side_effect=AssertionError('No config access')):
                with self.assertRaisesRegex(heads.BuildError, 'Missing original resources'):
                    heads.build_character_heads(output / 'absent-client', output)
            report = json.loads((output / 'build-report.json').read_text())
            self.assertEqual(report['status'], 'failed')
            self.assertEqual(set(report['missing']), set(heads.SOURCE_SHA256))
            self.assertFalse(report['usable_manifest'])
            self.assertFalse((output / heads.MANIFEST).exists())
            self.assertEqual(report['skipped'], [])

    def test_mismatched_source_never_creates_replacement_art(self):
        heads.OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='unit-', dir=heads.OUTPUT) as temporary:
            folder = Path(temporary)
            # Deliberately invalid files test rejection, never stand in for assets.
            for name in heads.SOURCE_SHA256:
                path = folder / 'invalid-client' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'not-original')
            output = folder / 'output'
            with self.assertRaisesRegex(heads.BuildError, 'Fingerprint mismatch'):
                heads.build_character_heads(folder / 'invalid-client', output)
            report = json.loads((output / 'build-report.json').read_text())
            self.assertEqual(set(report['mismatched']), set(heads.SOURCE_SHA256))
            self.assertFalse((output / heads.MANIFEST).exists())
            self.assertEqual(list(output.glob('*.png')), [])


if __name__ == '__main__':
    unittest.main()
