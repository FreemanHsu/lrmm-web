"""Explicit output isolation and the exact supported dye cache keys."""
import _paths
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import build_supported_avatars as supported
from test_avatar_empty_profile import actor

OUTPUT = Path(__file__).resolve().parents[2] / 'var/t787-build/unit'


class DyeOutputTests(unittest.TestCase):
    def test_explicit_output_never_writes_default_web_root(self):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUTPUT) as temp:
            root = Path(temp)
            fixtures = root / 'tests/fixtures'
            fixtures.mkdir(parents=True)
            (fixtures / 'entry-packets.json').write_text('["66"]')
            (fixtures / 'gameplay-fixture.json').write_text('["68"]')
            calls = []
            def render(client, output, kind, weapon, armor, color):
                calls.append((kind, weapon, armor, color))
                self.assertEqual(client, root / 'client')
                self.assertTrue(Path(output).is_relative_to(root / 'explicit/appearance'))
                value = actor(color)
                value['character_type'] = kind
                value['equipment'] = {'weapon': {'item': weapon}, 'armor': {'item': armor}}
                value['key'] = f'type{kind}-a{armor}-w{weapon}' + (f'-c{color}-hair-layer4-v2' if color != 65535 else '')
                value['atlas'] = f'appearance/{value["key"]}/atlas.png'
                return value
            with patch.object(supported, 'PROJECT', root), patch.object(supported, 'OUT', root / 'forbidden'), \
                 patch.object(supported, 'map_entry', return_value={'player': {'type': 0, 'color': 8569}}), \
                 patch.object(supported, 'inventory_entry', return_value={'equipment': {'1': {'item': 9315}, '3': {'item': 9001}}}), \
                 patch.object(supported, 'build_avatar', side_effect=render):
                catalog = supported.build(root / 'client', str(root / 'explicit'))
            expected = {(0, 9315, 9001, c) for c in (65535, 8569, 23017, 22176)} | {
                (kind, weapon, 0, color) for kind, colors in enumerate(supported.HEAD_OPTIONS)
                for color in colors for weapon in (0, 5911 + kind, (192, 202, 222, 212)[kind], 6108 + kind)}
            self.assertEqual(set(calls), expected)
            self.assertEqual(len(calls), 52)
            self.assertEqual(set(catalog), {':'.join(map(str, row)) for row in expected})
            self.assertFalse((root / 'forbidden').exists())
            self.assertTrue((root / 'explicit/avatar-assets.js').is_file())


if __name__ == '__main__':
    unittest.main()
