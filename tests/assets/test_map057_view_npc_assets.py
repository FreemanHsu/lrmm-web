"""T695 finite actual325/326 NPC view, original sources and existing renderer."""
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
from an_container import parse_an_container
from protocol import TABLE, crypt
from research_core_icons import an_frames, pixels

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
EVIDENCE = ROOT/'docs/evidence/t695-map057-npc-art.json'
NEW = {9,10,32,33,57,70,80,91,377,742,978,981,1152,1577}
UNSUPPORTED = {1348,1420}
VISIBLE = NEW | {28,90,201,207} | UNSUPPORTED


class CurrentViewNpcAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='lrmm-t695-', dir=os.environ.get('LRMM_ASSET_TEST_TMP'))
        cls.out = Path(cls.temp.name)
        cls.actors = npc.build_npc_assets(CLIENT, cls.out)
        cls.evidence = json.loads(EVIDENCE.read_text())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_complete_real_view_uses_resources_not_entity_slots(self):
        p = ROOT/self.evidence['report']
        self.assertEqual(npc.digest(p.read_bytes()), self.evidence['report_sha256'])
        found = {}
        for index, step in enumerate(json.loads(p.read_text())['steps']):
            world = (step.get('state') or {}).get('world') or {}
            for entity in world.get('entities', {}).values():
                if entity.get('kind') != 5:
                    continue
                self.assertEqual(world['map'], '057')
                r = entity['resource']
                found.setdefault(r, dict(entity=entity['id'], cell=entity['cell'], steps=[]))['steps'].append(index)
        self.assertEqual(set(found), VISIBLE)
        self.assertEqual(set(self.evidence['new_resources']), NEW)
        self.assertEqual({r['resource'] for r in self.evidence['unresolved']}, UNSUPPORTED)
        for r, seen in found.items():
            recorded = self.evidence['resources'][str(r)]
            self.assertEqual(seen, {k:recorded[k] for k in seen})
            self.assertNotEqual(r, seen['entity'])
            self.assertEqual(f'npc:{r}' in self.actors, r not in UNSUPPORTED)
            self.assertNotIn(str(r), self.actors)

    def test_source_mapping_all_references_and_original_timing(self):
        for r in NEW:
            with self.subTest(resource=r):
                record = self.evidence['resources'][str(r)]
                actor = self.actors[f'npc:{r}']
                self.assertEqual(actor['source_sha256'], record['source_sha256'])
                for name, sha in record['source_sha256'].items():
                    self.assertEqual(npc.digest((CLIENT/name).read_bytes()), sha)
                meta = npc.parse_npc((CLIENT/f'data/script/N{r:04d}.sct').read_bytes(), r)
                self.assertEqual(meta['raw_fields'], record['raw_header'])
                self.assertEqual((actor['source'], actor['name']), (f"np{record['sprite']:03d}", record['name']))
                ina = parse_ina_bytes((CLIENT/f"data/sprite/{actor['source']}.ina").read_bytes())
                self.assertEqual(ina['directions'], 1)
                self.assertEqual(ina['enabled'], [1]+[0]*7)
                self.assertEqual(set(actor['clips']), {'0:0'})
                self.assertEqual(npc.digest(json.dumps(actor['source_references'], sort_keys=True,
                    separators=(',', ':')).encode()), record['references_sha256'])
                action = ina['actions'][0]
                self.assertEqual(action['direction_offsets'], [0])
                self.assertEqual(len(action['steps']), record['actions']['0'])
                for step, ref in zip(action['steps'], actor['source_references']['0:0']):
                    layer = step['layers'][0]
                    self.assertEqual((step['events'], layer['flags'], layer['rotation'], layer['raw_aux']),
                                     ([-1]*5, 32, 0, [0,0,0]))
                    self.assertEqual(ref, dict(ina_step_offset=step['offset'], parts=[dict(
                        layer=0, order=0, frame=layer['frame'], mirror=False, an=actor['source'])]))
                clip = actor['clips']['0:0']
                pause = 3000 if int(record['raw_header'][3]) else 0
                self.assertEqual(clip['duration'], len(action['steps'])*50+pause)
                self.assertEqual([s['ms'] for s in clip['steps']], [50]*len(action['steps'])+([3000] if pause else []))
                self.assertFalse(actor['timing']['phase_verified'])

    def test_every_new_texture_original_pixels_transparency_and_anchor(self):
        for r in NEW:
            actor = self.actors[f'npc:{r}']
            frames = an_frames((CLIENT/f"data/sprite/{actor['source']}.an").read_bytes())
            with Image.open(self.out/actor['atlas']) as atlas:
                for tex in actor['textures']:
                    with self.subTest(resource=r, frame=tex['parts'][0]['frame']):
                        self.assertEqual(len(tex['parts']), 1)
                        frame = frames[tex['parts'][0]['frame']]
                        self.assertIsNotNone(frame)
                        expected = Image.new('RGBA', (frame['w'],frame['h']))
                        for x,y,word in pixels(frame):
                            expected.putpixel((x,y), tuple((word>>s&31)*255//31 for s in (10,5,0))+(255,))
                        actual = atlas.crop((tex['sx'],tex['sy'],tex['sx']+tex['w'],tex['sy']+tex['h']))
                        self.assertEqual(actual.tobytes(), expected.tobytes())
                        self.assertEqual([tex['dx'],tex['dy']], [frame['x'],frame['y']-7])
                        self.assertEqual(tex['anchor'], [-frame['x'],7-frame['y']])
                        self.assertEqual(tex['source_bounds'], [frame['x'],frame['y'],frame['x']+frame['w'],frame['y']+frame['h']])

    def test_old_fifteen_unchanged_and_complete_catalog_serialization(self):
        baseline = self.evidence['old_actors']
        self.assertEqual(set(self.actors), set(baseline)|{f'npc:{r}' for r in NEW}|{'npc:89','npc:271'} | {'npc:77','npc:269','npc:686','npc:256','npc:260','npc:38','npc:963'})
        for key, old in baseline.items():
            actor = self.actors[key]
            self.assertEqual(npc.digest(json.dumps(actor,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()), old['actor_sha256'])
            self.assertEqual(npc.digest((self.out/actor['atlas']).read_bytes()), old['png_sha256'])
        self.assertEqual(json.loads((self.out/'npc-assets.json').read_text()), self.actors)
        self.assertEqual((self.out/'npc-assets.js').read_text(),
            'window.NPC_ASSETS='+json.dumps(self.actors,ensure_ascii=False,separators=(',',':'))+';\n')

    def test_marked_sources_remain_explicitly_unsupported(self):
        for r in UNSUPPORTED:
            record = self.evidence['resources'][str(r)]
            for name, sha in record['source_sha256'].items():
                self.assertEqual(npc.digest((CLIENT/name).read_bytes()), sha)
            raw = (CLIENT/f"data/sprite/np{record['sprite']:03d}.an").read_bytes()
            container = parse_an_container(raw)
            self.assertEqual(container['frame_count'], 30)
            self.assertFalse(container['mixed_kinds'])
            self.assertEqual({f['kind'] for f in container['frames']}, {'marked'})
            self.assertEqual(container['tail_bytes'], 0)
            with self.assertRaisesRegex(ValueError, 'Invalid frame extent'):
                an_frames(raw)
            target = self.out/'marked-unpublished'
            with self.assertRaisesRegex(ValueError, 'Unreviewed'):
                npc.build_npc_assets(CLIENT, target, [r])
            self.assertFalse(target.exists())

    def test_exact_text_layouts_reject_identity_padding_and_body_changes(self):
        for r in NEW & set(npc.ART_TEXT_LAYOUTS):
            raw = crypt((CLIENT/f'data/script/N{r:04d}.sct').read_bytes(),123,TABLE[500]).decode('gb18030')
            head, *rows = raw.splitlines()
            fields = head.split('\t')
            variants = [head+'\r\n'+'\r\n'.join(rows[:-1]), raw+'extra\r\n',
                raw.replace(rows[0], rows[0]+'\t', 1), raw.replace(rows[-1], rows[-1]+'BAD', 1)]
            fields[-1] = str(int(fields[-1])+1)
            variants.append(raw.replace(head, '\t'.join(fields), 1))
            for changed in variants:
                with self.subTest(resource=r), self.assertRaises(ValueError):
                    npc.parse_npc(crypt(changed.encode('gb18030'),123,TABLE[500]),r)
            with self.assertRaises(ValueError):
                npc.parse_npc(crypt(raw.replace(str(r)+'\t','9999\t',1).encode('gb18030'),123,TABLE[500]),9999)

    def test_missing_changed_sources_reject_before_publication(self):
        read = Path.read_bytes
        sources = sorted({name for r in NEW for name in npc.VERIFIED[r]['files']})
        for source in sources:
            resource = next(r for r in NEW if source in npc.VERIFIED[r]['files'])
            for missing in (False, True):
                def changed(path):
                    if path == CLIENT/source:
                        if missing:
                            raise FileNotFoundError(path)
                        return read(path)+b'changed'
                    return read(path)
                target = self.out/'unpublished'
                with self.subTest(source=source, missing=missing), patch.object(Path,'read_bytes',changed):
                    with self.assertRaises(FileNotFoundError if missing else ValueError):
                        npc.build_npc_assets(CLIENT,target,[28,resource])
                self.assertFalse(target.exists())

    def test_all_actual_entities_draw_original_atlases_without_monster_alias(self):
        # Existing production drawEntity; mock canvas/images only, not browser acceptance.
        program = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
global.window={};global.GAMEPLAY_ASSETS={'742':{name:'monster collision'},'1348':{name:'monster collision'}};
vm.runInThisContext(fs.readFileSync(process.argv[1]+'/npc-assets.js','utf8'));
vm.runInThisContext(fs.readFileSync('web/gameplay-ui.js','utf8'));
const u=Object.create(window.GameplayUI.prototype),images={},draws=[],labels=[];let placeholders=0;
u.actorAssets={...GAMEPLAY_ASSETS,...window.NPC_ASSETS};
for(const [key,a] of Object.entries(u.actorAssets))images[key]={src:a.atlas,complete:true,naturalWidth:1};
Object.assign(u,{images,attacks:new Map(),v:{camera:{x:0,y:0},remoteActors:new Map()},pos:()=>({x:200,y:200}),ctx:{drawImage(...a){draws.push(a)},fillText(t){labels.push(t)},strokeText(){},beginPath(){},arc(){placeholders++},fill(){}}});
const report=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),entities=new Map();
for(const s of report.steps)for(const e of Object.values(s.state?.world?.entities||{}))if(e.kind===5)entities.set(e.resource,e);
assert.equal(entities.size,20);
for(const [resource,e] of entities){
 const before=draws.length,oldPlaceholders=placeholders;
 if([1348,1420].includes(resource)){
  assert.equal(window.NPC_ASSETS['npc:'+resource],undefined);u.drawEntity(e);
  assert.equal(draws.length,before);assert.equal(placeholders,oldPlaceholders+1);
  assert.equal(labels.at(-1),'NPC #'+e.id+' · 临时标记');continue;
 }
 u.drawEntity(e);assert.equal(draws.length,before+1);assert.equal(placeholders,oldPlaceholders);
 assert.equal(draws.at(-1)[0].src,'npc/'+resource+'.png');
 assert.equal(labels.at(-1),window.NPC_ASSETS['npc:'+resource].name);
 assert.equal(u.actorResourceKey(resource,5),'npc:'+resource);
}
console.log('All 18 supported actual resources draw source atlases/names; two marked resources remain absent; mock canvas only.');
"""
        result = subprocess.run(['node','-e',program,str(self.out),str(ROOT/self.evidence['report'])],cwd=ROOT,text=True,capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)


if __name__ == '__main__':
    unittest.main()
