"""T434 exact original stone sprite; writes only its own isolated build directory."""
import _paths
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from build_npc_assets import build_npc_assets, digest, parse_npc, VERIFIED
from ina import parse_ina_bytes
from research_core_icons import an_frames, pixels

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
# Frozen from the unchanged baseline809ddd4 builder; only scope prose is excluded.
BASELINE_ACTORS = {
    16: 'c50dae0e1d5fa279ba257334e239271ec990b37cd592b6c87d7e66df4288401b',
    17: '0496b9b40eadeedacbcc4a03fdf7816f097af83d90d2ddecaf7570fa38ca1e20',
    28: 'aef1da557c13482f7df26fc672e98becc5608fcbe0203b6c7e8041f860ab9385',
    383: 'b21bfa7c512f048c1f176125ede5592cf63f2319b9a23e77a1a1b6bdf32a8e0c',
}
BASELINE_PNG = {
    16: 'b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c',
    17: 'b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c',
    28: 'b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c',
    383: 'ce754eb0d9924dd135d4071b95ff48c1de242f1fc1985916fdd3d8fdfe154ab1',
}


class SkillNpcAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = ROOT/'var/t434-npc-art'
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=parent)
        cls.out = Path(cls.temp.name)
        cls.actors = build_npc_assets(CLIENT, cls.out)
        cls.actor = cls.actors['npc:267']

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_original_sct_and_complete_ina_supported_fields(self):
        for path, expected in VERIFIED[267]['files'].items():
            self.assertEqual(digest((CLIENT/path).read_bytes()), expected)
        meta = parse_npc((CLIENT/'data/script/N0267.sct').read_bytes(), 267)
        self.assertEqual(meta['raw_fields'], ['267','光荣石碑','56','5','0','51','0'])
        ina = parse_ina_bytes((CLIENT/'data/sprite/np056.ina').read_bytes())
        self.assertEqual(ina['size'], 570)
        self.assertEqual(ina['enabled'], [1]+[0]*7)
        self.assertEqual(ina['names'][0], 'np056')
        self.assertEqual(ina['strides'], [1]+[0]*7)
        self.assertEqual(ina['banks'], [0]*8)
        self.assertEqual(ina['directions'], 1)
        self.assertEqual(len(ina['actions']), 1)
        action = ina['actions'][0]
        self.assertEqual((action['id'],action['offset'],action['direction_offsets']), (0,484,[0]))
        self.assertEqual(len(action['steps']), 1)
        step = action['steps'][0]
        self.assertEqual((step['offset'],step['events']), (496,[-1]*5))
        for i, layer in enumerate(step['layers']):
            self.assertEqual(layer, dict(layer=i, order=[i], frame=0 if i==0 else -1,
                                         rotation=0, raw_aux=[0]*3, flags=32 if i==0 else 0))
        self.assertEqual(self.actor['source_references'], {'0:0': [dict(
            ina_step_offset=496, parts=[dict(layer=0,order=0,frame=0,mirror=False,an='np056')])]})

    def test_every_original_pixel_and_placement(self):
        frames = an_frames((CLIENT/'data/sprite/np056.an').read_bytes())
        self.assertEqual(len(frames), 1)
        frame = frames[0]
        self.assertEqual([frame[k] for k in ('x','y','w','h')], [-59,-120,119,146])
        original = list(pixels(frame))  # Independent scanline decoder, not build_core_icons.
        self.assertEqual(len(original), 8989)
        self.assertEqual(digest(json.dumps(original,separators=(',',':')).encode()),
                         'cfddb351c5a9ec1e479cb92649c232789793d8dbc7b98c42fa4e5843cc5d2be1')
        expected = Image.new('RGBA', (119,146))
        for x,y,word in original:
            expected.putpixel((x,y), tuple((word >> s & 31)*255//31 for s in (10,5,0))+(255,))
        with Image.open(self.out/'npc/267.png') as atlas:
            self.assertEqual(atlas.size, (119,146))
            self.assertEqual(atlas.convert('RGBA').tobytes(), expected.tobytes())
        self.assertEqual(len(self.actor['textures']), 1)
        tex = self.actor['textures'][0]
        self.assertEqual([tex[k] for k in ('sx','sy','dx','dy','w','h')], [0,0,-59,-127,119,146])
        self.assertEqual(tex['source_bounds'], [-59,-120,60,26])
        self.assertEqual(tex['anchor'], [59,127])
        self.assertEqual(self.actor['placement_offset'], [0,-7])

    def test_catalog_identity_and_static_tick_model(self):
        self.assertEqual(set(self.actors), {'npc:16','npc:17','npc:201','npc:207','npc:18','npc:19','npc:28','npc:39','npc:84','npc:90','npc:210','npc:223','npc:251','npc:267','npc:383'} | {'npc:9','npc:10','npc:32','npc:33','npc:57','npc:70','npc:80','npc:91','npc:377','npc:742','npc:978','npc:981','npc:1152','npc:1577','npc:89','npc:271'} | {'npc:77','npc:269','npc:686','npc:256','npc:260','npc:38','npc:963'})
        actor = self.actor
        self.assertEqual((actor['key'],actor['resource'],actor['source'],actor['name'],actor['directions']),
                         ('npc:267',267,'np056','光荣石碑',1))
        self.assertEqual(actor['atlas'], 'npc/267.png')
        self.assertEqual(actor['clips'], {'0:0': dict(steps=[dict(texture=0,ms=50,ina_step=0),
            dict(texture=0,ms=3000,hold='loop_pause')], duration=3050,ina_steps=1,loop_delay_ms=3000)})
        self.assertFalse(actor['timing']['phase_verified'])
        self.assertEqual(json.loads((self.out/'npc-assets.json').read_text()), self.actors)
        self.assertEqual((self.out/'npc-assets.js').read_text(),
                         'window.NPC_ASSETS='+json.dumps(self.actors,ensure_ascii=False,separators=(',',':'))+';\n')

    def test_four_existing_actors_and_pngs_have_no_rendering_changes(self):
        for resource, expected in BASELINE_ACTORS.items():
            actor = dict(self.actors[f'npc:{resource}'])
            actor.pop('limitations')
            self.assertEqual(digest(json.dumps(actor,ensure_ascii=False,sort_keys=True,
                                              separators=(',',':')).encode()), expected, resource)
            self.assertEqual(digest((self.out/f'npc/{resource}.png').read_bytes()),
                             BASELINE_PNG[resource], resource)

    def test_new_source_corrupt_or_missing_publishes_nothing(self):
        read = Path.read_bytes
        for source in VERIFIED[267]['files']:
            target = CLIENT/source
            for missing in (False,True):
                def changed(path):
                    if path == target:
                        if missing:
                            raise FileNotFoundError(path)
                        return read(path)+b'bad'
                    return read(path)
                with self.subTest(source=source,missing=missing):
                    output = self.out/f'not-published-{target.name}-{missing}'
                    with patch.object(Path,'read_bytes',changed):
                        with self.assertRaises(FileNotFoundError if missing else ValueError):
                            build_npc_assets(CLIENT,output,[383,16,17,28,267])
                    self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
