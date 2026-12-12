"""Offline source and install checks for 1707 HUD assets. No account or server."""
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import _paths
import build_native_hud as hud

CLIENT = Path(os.getenv('LRMM_CLIENT_ROOT', str(Path.home() / 'Documents/lrmm/client-test/猎人mm客户端')))


@unittest.skipUnless((CLIENT / 'data/interface/1024.ace').is_file(), 'Original client unavailable')
class NativeHUDTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = hud.build(CLIENT)

    def image(self, name):
        with Image.open(io.BytesIO(self.assets['native-hud/' + name + '.png'])) as original:
            return original.copy()

    def test_raised_controls_and_independent_face_gauges(self):
        self.assertEqual(len(self.assets), 30)
        self.assertEqual(len(hud.ART), 31)
        layout = hud.ace_records((CLIENT / 'data/interface/1024.ace').read_bytes())
        sheet = self.image('menu-raised')
        self.assertEqual(sheet.size, (383, 57))
        for panel, child, _, _, name, (_, _, x, y, w, h) in layout:
            if panel != 10 or not 1 <= child <= 9:
                continue
            frame, = hud.an_frames((CLIENT / f'data/interface/{name}.an').read_bytes())
            self.assertEqual(sheet.crop((x, 13+y, x+w, 13+y+h)).tobytes(),
                             hud.rgba(frame, (w, h)).tobytes())
        self.assertEqual(self.image('maindown').size, (383, 44))
        self.assertEqual(self.image('mainupfaceout').size, (58, 58))
        self.assertEqual(self.image('mainuphpbar').size, (29, 58))
        self.assertEqual(self.image('mainupmpbar').size, (29, 58))
        self.assertEqual(self.image('A_expbar').size, (55, 5))
        self.assertEqual(len({self.image(f'hero-{i}').tobytes() for i in range(4)}), 4)

    def test_transparent_empty_slots_and_both_page_states(self):
        bar = self.image('mainright')
        self.assertEqual(bar.size, (42, 354))
        self.assertTrue(all(bar.getpixel((20, 36+i*33))[3] == 0 for i in range(10)))
        pages = [self.image(f'QSlotNum{n}{state}') for n in (1, 2) for state in ('', '_up')]
        self.assertEqual({p.size for p in pages}, {(21, 16)})
        self.assertEqual(len({p.tobytes() for p in pages}), 4)

    def test_window_decoration_matches_original_pixel_bounds(self):
        crops = {
            'statuswin': {'window-crest': (0, 0, 52, 48), 'window-title': (151, 22, 159, 48),
                          'window-rim': (0, 48, 329, 334)},
            'invenwin': {'window-slot': (39, 249, 71, 281), 'window-coin': (57, 444, 88, 464)},
            'system_window_main': {'window-section': (27, 70, 35, 90)},
        }
        for stem, bounds in crops.items():
            frame, = hud.an_frames((CLIENT/'data/interface'/f'{stem}.an').read_bytes())
            source = hud.rgba(frame, (frame['w'], frame['h']))
            for name, rect in bounds.items():
                expected = source.crop(rect)
                if name == 'window-rim':
                    expected.paste((0, 0, 0, 0), (16, 16, 313, 270))
                self.assertEqual(self.image(name).tobytes(), expected.tobytes())
            self.assertNotIn('native-hud/'+stem+'.png', self.assets)

    def test_npc_dialog_frame_selection_and_thumb(self):
        for stem, size in [('npcwin', (304, 316)), ('npcselect', (235, 18)), ('A_scroll_bar1', (13, 18))]:
            frame, = hud.an_frames((CLIENT/'data/interface'/f'{stem}.an').read_bytes())
            self.assertEqual(self.image(stem).tobytes(), hud.rgba(frame, size).tobytes())

    def test_bad_source_fingerprints(self):
        for attr in ('ACE', 'PORTRAIT_INA', 'PORTRAIT_AN'):
            with patch.object(hud, attr, '0' * 64), self.assertRaisesRegex(ValueError, 'fingerprint'):
                hud.build(CLIENT)
        with patch.dict(hud.ART, {(10, 9): ('maindown_sytem', '0' * 64)}), self.assertRaisesRegex(ValueError, 'fingerprint'):
            hud.build(CLIENT)

    def test_manifest_replay_refuses_conflicts_and_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / 'assets-manifest.json'
            manifest.write_text('{"files":{}}')
            (root / 'web').mkdir()
            cache = root / 'web/native-hud'
            cache.symlink_to(root)
            with self.assertRaisesRegex(ValueError, 'symlink'):
                hud.install(root, self.assets, False)
            cache.unlink()
            hud.install(root, self.assets, False)
            hud.install(root, self.assets, True)
            saved = manifest.read_bytes()
            (cache / 'mainright.png').write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError, 'conflict'):
                hud.install(root, self.assets, False)
            self.assertEqual(manifest.read_bytes(), saved)
            self.assertEqual((cache / 'mainright.png').read_bytes(), b'invalid')
