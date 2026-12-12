"""The offline WAV cache only contains pinned 1707 Sound.sct entries."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import _paths
import build_field_audio as field


CLIENT = Path(os.getenv('LRMM_CLIENT_ROOT', str(Path.home() / 'Documents/lrmm/client-test/猎人mm客户端')))


@unittest.skipUnless((CLIENT / 'data/script/Sound.sct').is_file(), '1707 source unavailable')
class FieldAudioTests(unittest.TestCase):
    def test_original_three_waveforms_and_script_rows(self):
        assets = field.files(CLIENT)
        payload = assets.pop('field-audio/field-audio-assets.js').decode()
        pack = json.loads(payload.removeprefix('window.FIELD_AUDIO_ASSETS=').removesuffix(';\n'))
        self.assertEqual(pack['profile'], 'original1707-field-audio-v1')
        self.assertEqual(set(pack['sounds']), {'16', '31', '53'})
        self.assertEqual(len(assets), 3)
        for cue, (row, frames, address, sha) in field.CUES.items():
            name = f'{cue:04}.wav'
            self.assertEqual(assets['field-audio/' + name], (CLIENT / 'data/effect' / name).read_bytes())
            self.assertEqual(pack['sounds'][str(cue)], dict(id=cue, file=name, row=row, frames=frames,
                                                           rate=22050, sha256=sha))

    def test_wrong_call_site_row_and_sample_length_are_not_substituted(self):
        source = field.CUES[31]
        for position in (0, 1, 2):
            record = list(source)
            record[position] += 1
            with patch.dict(field.CUES, {31: record}), self.assertRaises(ValueError):
                field.files(CLIENT)
        with patch.object(field, 'SCT', '0' * 64), self.assertRaises(ValueError):
            field.files(CLIENT)

    def test_install_rejects_mismatched_cache_and_noncanonical_destination(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(field, 'ROOT', Path(folder)):
            output = field.ROOT / 'web/field-audio'
            manifest = field.ROOT / 'assets-manifest.json'
            manifest.write_text('{"files":{}}')
            with self.assertRaises(ValueError):
                field.build(CLIENT, output.parent)
            field.build(CLIENT, output)
            field.build(CLIENT, output, check=True)
            before = manifest.read_bytes()
            (output / '0031.wav').write_bytes(b'different')
            with self.assertRaisesRegex(ValueError, 'Cache conflict'):
                field.build(CLIENT, output)
            self.assertEqual(manifest.read_bytes(), before)
            self.assertEqual((output / '0031.wav').read_bytes(), b'different')
