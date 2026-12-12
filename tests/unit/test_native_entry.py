"""Original 1707 static entry assets. No gateway, profile or login."""
import io
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from PIL import Image

import _paths
import build_native_entry as entry

CLIENT = Path(os.getenv('LRMM_CLIENT_ROOT', str(Path.home() / 'Documents/lrmm/client-test/猎人mm客户端')))


@unittest.skipUnless((CLIENT / 'data/interface/selectchr.ace').is_file(), 'Original client unavailable')
class NativeEntryTests(unittest.TestCase):
    def test_selected_surfaces_and_deletion_exclusion(self):
        art = entry.build(CLIENT)
        sizes = {name: Image.open(io.BytesIO(data)).size for name, data in art.items()}
        self.assertEqual(sizes, {
            'native-entry/sky.png': (1024, 768),
            'native-entry/workshop.png': (1024, 637),
            'native-entry/plaque.png': (108, 40),
            'native-entry/server.png': (261, 344),
        })
        # P0.5 is the baked delete action, which must not appear in the scene.
        layout = entry.ace_records((CLIENT / 'data/interface/selectchr.ace').read_bytes())
        delete_top, = [84 + bounds[3] for panel, child, _, uid, _, bounds in layout
                       if panel == 0 and child == 5 and uid == 'ID_C_DELETEPUSH']
        self.assertLessEqual(sizes['native-entry/workshop.png'][1], delete_top)

    def test_reject_unknown_ace_and_background(self):
        with patch.object(entry, 'SERVER', '0' * 64), self.assertRaisesRegex(ValueError, 'fingerprint'):
            entry.build(CLIENT)
        with patch.dict(entry.BACKGROUNDS, {'et019': ('0' * 64, '0' * 64, 4)}):
            with self.assertRaisesRegex(ValueError, 'fingerprint'):
                entry.background(CLIENT / 'data/sprite', 'et019')
