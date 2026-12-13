"""Resource-free T169 contract tests; runnable with system Python without PIL."""
import _paths
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import build_character_creation_preview as preview


def fixture():
    layers = [dict(order=[i] * 8, frame=0, flags=32, rotation=0, raw_aux=[0, 0, 0]) for i in range(8)]
    return dict(directions=8, enabled=[0, 0, 1, 0, 1, 0, 0, 0],
                names=['', '', 'he000', '', 'hh000', '', '', ''],
                strides=[0, 999, 46, 0, 46, 0, 0, 0], banks=[0, 1, 5, 0, 5, 0, 0, 0],
                actions=[dict(id=0, direction_offsets=[0] * 8, steps=[dict(layers=layers)])])


class CreationPreviewTests(unittest.TestCase):
    def test_import_manifest_covers_every_selectable_head(self):
        from character_creation_draft import HEAD_OPTIONS

        files = json.loads((preview.ROOT / 'assets-manifest.json').read_text())['files']
        expected = {f'character-creation/type{kind}-head{head}-rgb565.png'
                    for kind, heads in enumerate(HEAD_OPTIONS) for head in heads}
        expected.add('character-name-policy/character-name-policy.json')
        expected.add('character-creation/character-creation-preview.json')
        self.assertFalse(expected.difference(files))

    def test_module_import_does_not_require_pillow_or_side_effect_modules(self):
        path = preview.ROOT / 'tools/build_character_creation_preview.py'
        with patch.dict(sys.modules, {'PIL': None, 'decode': None, 'build_avatar': None}):
            spec = importlib.util.spec_from_file_location('creation_preview_no_pillow', path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.assertEqual(module.source_color(0x7fff, 'RGB565'), 0xffdf)

    def test_injected_body_uses_layer2_timeline_but_target_order(self):
        ina = fixture()
        ina['actions'][0]['steps'][0]['layers'][1]['frame'] = -1
        _, refs = preview.creation_mapping(ina, 0)
        self.assertEqual([r['layer'] for r in refs], [1, 2, 4])
        self.assertEqual((refs[0]['timeline_layer'], refs[0]['frame'], refs[0]['stride'], refs[0]['banks']),
                         (2, 0, 46, 5))
        self.assertEqual([r['an'] for r in refs], ['data/sprite/hb000.an', 'data/sprite/he000.an',
                                                 'data/sprite/hh000.an'])

    def test_order_scan_first_match_not_sort(self):
        step = fixture()['actions'][0]['steps'][0]
        step['layers'][2]['order'][0] = 1
        self.assertEqual(preview.draw_order(step), [0, 1, None, 3, 4, 5, 6, 7])

    def test_unsupported_mapping_rejected(self):
        for field, value in [('flags', 48), ('raw_aux', [1, 0, 0]), ('frame', 1), ('rotation', 1)]:
            ina = fixture()
            ina['actions'][0]['steps'][0]['layers'][2][field] = value
            with self.assertRaises(preview.BuildError):
                preview.creation_mapping(ina, 0)
        for t in (True, -1, 4, '0'):
            with self.assertRaises(preview.BuildError):
                preview.creation_mapping(fixture(), t)

    def test_color_and_ordered_alpha_with_nonzero_anchor(self):
        body = dict(layer=1, source_xy=[-2, -3], w=3, h=1)
        skin = dict(layer=2, source_xy=[-2, -3], w=3, h=1)
        hair = dict(layer=4, source_xy=[-2, -3], w=3, h=1)
        parts = [(body, [0x7fff, 31, None]), (skin, [0, None, 0x7c00]), (hair, [None, 16, None])]
        self.assertEqual(preview.compose(parts, [-2, -3, 1, -2], 8569, 'RGB555'), [0, 4268, 0x7c00])
        self.assertEqual(preview.compose(parts, [-2, -3, 1, -2], 8569, 'RGB565'), [0, 8524, 0xf800])
        self.assertEqual(preview.source_color(0x7fff, 'RGB565'), 0xffdf)
        self.assertEqual(preview.source_color(None, 'RGB565'), None)
        self.assertEqual(preview.source_color(0, 'RGB565'), 0)
        with self.assertRaises(preview.BuildError):
            preview.compose(parts, [-1, -3, 1, -2], 8569, 'RGB565')

    def test_output_rejects_other_locations_and_symlink_escape(self):
        for path in (preview.ROOT / 'web', preview.ROOT / 'var/t169-creation-preview-other'):
            with self.assertRaises(preview.BuildError):
                preview.checked_output(path)
        preview.OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='unit-', dir=preview.OUTPUT) as temporary:
            link = Path(temporary) / 'outside'
            link.symlink_to('/tmp', target_is_directory=True)
            with self.assertRaises(preview.BuildError):
                preview.checked_output(link)

    def test_failure_invalidates_manifest_and_never_fabricates_assets(self):
        preview.OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='unit-', dir=preview.OUTPUT) as temporary:
            folder = Path(temporary)
            (folder / preview.MANIFEST).write_text('{"supported":true}')
            with patch.dict(sys.modules, {'PIL': None}):
                with self.assertRaisesRegex(preview.BuildError, 'Missing original resources'):
                    preview.build_character_creation_preview(folder / 'absent', folder)
            report = json.loads((folder / 'build-report.json').read_text())
            self.assertEqual(set(report['missing']), set(preview.SOURCE_SHA256))
            self.assertFalse(report['usable_manifest'])
            self.assertFalse((folder / preview.MANIFEST).exists())
            for name in preview.SOURCE_SHA256:
                path = folder / 'bad-client' / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'corrupt')
            with patch.dict(sys.modules, {'PIL': None}):
                with self.assertRaisesRegex(preview.BuildError, 'Fingerprint mismatch'):
                    preview.build_character_creation_preview(folder / 'bad-client', folder)
            report = json.loads((folder / 'build-report.json').read_text())
            self.assertEqual(set(report['mismatched']), set(preview.SOURCE_SHA256))
            self.assertEqual(list(folder.glob('*.png')), [])


if __name__ == '__main__':
    unittest.main()
