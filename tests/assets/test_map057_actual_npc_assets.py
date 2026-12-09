"""T680 actual entity IDs are not NPC resource IDs; original art and render wiring."""
import _paths
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import build_npc_assets as npc
from ina import parse_ina_bytes
from research_core_icons import an_frames, pixels

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
REPORT = ROOT/'docs/evidence/t676-generated-pet-actual01/report.json'
EVIDENCE = ROOT/'docs/evidence/t680-npc-resource-wiring.json'


class Actual057NpcAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='lrmm-actual057-npc-',
            dir=os.environ.get('LRMM_ASSET_TEST_TMP'))
        cls.out = Path(cls.temp.name)
        cls.actors = npc.build_npc_assets(CLIENT, cls.out)
        cls.evidence = json.loads(EVIDENCE.read_text())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_actual314_identity_and_original_source_mapping(self):
        self.assertEqual(npc.digest(REPORT.read_bytes()), self.evidence['actual_report_sha256'])
        report = json.loads(REPORT.read_text())
        world = report['steps'][3]['state']['world']
        self.assertEqual(world['map'], '057')
        self.assertEqual(report['static_sha256']['npc-assets.js'], self.evidence['actual_npc_js_sha256'])
        for entity_id, resource, name, sprite in ((18,201,'凯利克',45),(19,207,'狄默亚',1)):
            entity = world['entities'][f'5:{entity_id}']
            self.assertEqual((entity['kind'], entity['id'], entity['resource']), (5,entity_id,resource))
            meta = npc.parse_npc((CLIENT/f'data/script/N{resource:04d}.sct').read_bytes(), resource)
            self.assertEqual(meta['raw_fields'], [str(resource),name,str(sprite),'5','0','51','0'])
            actor = self.actors[f'npc:{resource}']
            self.assertEqual((actor['key'],actor['resource'],actor['name'],actor['atlas'],actor['source']),
                (f'npc:{resource}',resource,name,f'npc/{resource}.png',f'np{sprite:03d}'))
            self.assertNotEqual(actor, self.actors[f'npc:{entity_id}'])
            self.assertNotIn(str(resource), self.actors)
            for path, sha in actor['source_sha256'].items():
                self.assertEqual(npc.digest((CLIENT/path).read_bytes()), sha)

    def test_every_original_reference_pixel_mirror_and_anchor(self):
        for resource, sprite, directions, counts in ((201,45,8,{0:26,1:2}),(207,1,1,{0:24})):
            actor = self.actors[f'npc:{resource}']
            ina = parse_ina_bytes((CLIENT/f'data/sprite/np{sprite:03d}.ina').read_bytes())
            frames = an_frames((CLIENT/f'data/sprite/np{sprite:03d}.an').read_bytes())
            self.assertEqual(ina['enabled'], [1]+[0]*7)
            self.assertEqual(ina['directions'], directions)
            self.assertEqual({a['id']:len(a['steps']) for a in ina['actions']}, counts)
            self.assertEqual(set(actor['clips']), {f'{a}:{d}' for a in counts for d in range(directions)})
            for action in ina['actions']:
                for d in range(directions):
                    key = f"{action['id']}:{d}"
                    clip = actor['clips'][key]
                    self.assertEqual([s['ms'] for s in clip['steps']], [50]*counts[action['id']]+[3000])
                    for step, ref in zip(action['steps'], actor['source_references'][key]):
                        layer = step['layers'][0]
                        self.assertEqual((step['events'],layer['flags'],layer['rotation'],layer['raw_aux']),
                            ([-1]*5,32,0,[0,0,0]))
                        # Original resolve: (direction + offset + rotation) % directions,
                        # then five-bank reflection. Freeze these assets' actual bank results.
                        if resource == 201:
                            offsets = [0,7,0,5,4,3,2,1] if action['id'] == 0 else [0]*8
                            banks = [0,0,2,0,0,0,0,0] if action['id'] == 0 else [0,1,2,3,4,3,2,1]
                            self.assertEqual(action['direction_offsets'], offsets)
                            frame = layer['frame'] + banks[d]*21
                            mirror = action['id'] == 1 and d >= 5
                        else:
                            self.assertEqual(action['direction_offsets'], [0])
                            frame, mirror = layer['frame'], False
                        self.assertEqual(ref['parts'], [dict(layer=0,order=0,frame=frame,mirror=mirror,an=f'np{sprite:03d}')])
            with Image.open(self.out/actor['atlas']) as atlas:
                for tex in actor['textures']:
                    part = tex['parts'][0]
                    frame = frames[part['frame']]
                    if frame is None:  # Original AN 0x7530 absent frame.
                        self.assertEqual([tex['w'],tex['h'],tex['dx'],tex['dy'],tex['anchor']], [1,1,0,-7,[0,7]])
                        self.assertEqual(atlas.getpixel((tex['sx'],tex['sy'])), (0,0,0,0))
                        continue
                    expected = Image.new('RGBA', (frame['w'],frame['h']))
                    for x,y,word in pixels(frame):
                        expected.putpixel((x,y),tuple((word>>s&31)*255//31 for s in (10,5,0))+(255,))
                    x = frame['x']
                    if part['mirror']:
                        x = -x-frame['w']
                        expected = expected.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    self.assertEqual(atlas.crop((tex['sx'],tex['sy'],tex['sx']+tex['w'],tex['sy']+tex['h'])).tobytes(), expected.tobytes())
                    self.assertEqual([tex['dx'],tex['dy'],tex['anchor']], [x,frame['y']-7,[-x,7-frame['y']]])
            self.assertFalse(actor['timing']['phase_verified'])

    def test_all_thirteen_previous_actor_objects_and_pngs_unchanged(self):
        baseline = self.evidence['previous_actors']
        self.assertEqual(len(baseline), 13)
        self.assertEqual(set(self.actors), set(baseline)|{'npc:201','npc:207'} | {'npc:9','npc:10','npc:32','npc:33','npc:57','npc:70','npc:80','npc:91','npc:377','npc:742','npc:978','npc:981','npc:1152','npc:1577','npc:89','npc:271'} | {'npc:77','npc:269','npc:686','npc:256','npc:260','npc:38','npc:963'})
        for key, old in baseline.items():
            actor = self.actors[key]
            self.assertEqual(npc.digest(json.dumps(actor,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()), old['actor_sha256'])
            self.assertEqual(npc.digest((self.out/actor['atlas']).read_bytes()), old['png_sha256'])

    def test_actual_entities_use_original_renderer_and_asset_namespace(self):
        # Real report and generated catalog, mocked canvas/image readiness only.
        program = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
global.window={};global.GAMEPLAY_ASSETS={'201':{name:'monster collision'}};
vm.runInThisContext(fs.readFileSync(process.argv[1]+'/npc-assets.js','utf8'));
vm.runInThisContext(fs.readFileSync('web/gameplay-ui.js','utf8'));
const u=Object.create(window.GameplayUI.prototype),images={},draws=[],labels=[];
u.actorAssets={...GAMEPLAY_ASSETS,...window.NPC_ASSETS};
for(const [key,a] of Object.entries(u.actorAssets))images[key]={src:a.atlas,complete:true,naturalWidth:1};
Object.assign(u,{images,attacks:new Map(),v:{camera:{x:0,y:0},remoteActors:new Map()},pos:()=>({x:200,y:200}),ctx:{drawImage(...a){draws.push(a)},fillText(t){labels.push(t)},strokeText(){},beginPath(){},arc(){throw Error('unexpected placeholder')},fill(){}}});
const report=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
for(const id of [18,19])u.drawEntity(report.steps[3].state.world.entities['5:'+id]);
assert.deepEqual(draws.map(a=>a[0].src),['npc/201.png','npc/207.png']);
assert.deepEqual(labels,['凯利克','狄默亚']);
assert.equal(u.actorResourceKey(201,5),'npc:201');assert.equal(u.actorResourceKey(201,4),'201');
console.log('Actual314 entities draw original201/207 atlases and names; no placeholder or monster alias.');
"""
        result = subprocess.run(['node','-e',program,str(self.out),str(REPORT)],cwd=ROOT,text=True,capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def test_missing_or_changed_sources_do_not_publish_partial_output(self):
        read = Path.read_bytes
        for source in sorted(set(npc.VERIFIED[201]['files'])|set(npc.VERIFIED[207]['files'])):
            for missing in (False, True):
                def changed(path):
                    if path == CLIENT/source:
                        if missing:
                            raise FileNotFoundError(path)
                        return read(path)+b'changed'
                    return read(path)
                target = self.out/'unpublished'
                with self.subTest(source=source,missing=missing), patch.object(Path,'read_bytes',changed):
                    with self.assertRaises(FileNotFoundError if missing else ValueError):
                        npc.build_npc_assets(CLIENT,target,[201,207])
                self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
