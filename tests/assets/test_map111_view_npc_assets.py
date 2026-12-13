"""T721 finite actual338/339 map111 NPC view, original sources and existing renderer."""
import _paths
from _npc_catalog import ORDINARY_KEYS, LATER_RESOURCES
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
EVIDENCE = ROOT/'docs/evidence/t721-map111-npc-art.json'
NEW = {89,271}


class Map111ViewNpcAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='lrmm-t721-', dir=os.environ.get('LRMM_ASSET_TEST_TMP'))
        cls.out = Path(cls.temp.name)
        cls.actors = npc.build_npc_assets(CLIENT, cls.out)
        cls.evidence = json.loads(EVIDENCE.read_text())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_actual_identity_in_cast_and_recovery_is_resource_not_entity_slot(self):
        p = ROOT/self.evidence['report']
        self.assertEqual(npc.digest(p.read_bytes()), self.evidence['report_sha256'])
        report = json.loads(p.read_text())
        found = []
        for step in report['steps']:
            if step['step'] not in self.evidence['steps']:
                continue
            found.append(step['step'])
            world = step['state']['world']
            self.assertEqual(world['map'], '111')
            entities = {k:v for k,v in world['entities'].items() if v.get('kind') == 5}
            self.assertEqual(entities, self.evidence['entities'][step['step']])
            self.assertEqual({(e['id'],e['resource'],tuple(e['cell'])) for e in entities.values()},
                             {(5,271,(154,106)), (4,89,(134,137))})
            for entity in entities.values():
                self.assertNotEqual(entity['id'], entity['resource'])
                self.assertIn(f"npc:{entity['resource']}", self.actors)
                self.assertNotIn(str(entity['resource']), self.actors)
        self.assertEqual(found, ['before_cast','cast_result','recovered'])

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
                self.assertEqual([s['layers'][0]['frame'] for s in action['steps']], [f for f in range(8) for _ in range(4)])
                self.assertEqual(len(action['steps']), 32)
                self.assertEqual(actor['placement_offset'], [0,-7])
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

    def test_old_twenty_nine_actors_and_pngs_unchanged_and_new_catalog_exact(self):
        baseline = self.evidence['old_actors']
        self.assertEqual(len(baseline), 29)
        self.assertEqual(set(self.actors), ORDINARY_KEYS)
        for key, previous in baseline.items():
            actor = self.actors[key]
            self.assertEqual(npc.digest(json.dumps(actor,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()), previous['actor_sha256'])
            self.assertEqual(npc.digest((self.out/actor['atlas']).read_bytes()), previous['png_sha256'])
        self.assertEqual(json.loads((self.out/'npc-assets.json').read_text()), self.actors)
        files = {str(p.relative_to(self.out)):dict(bytes=p.stat().st_size,sha256=npc.digest(p.read_bytes()))
                 for p in self.out.rglob('*') if p.is_file()}
        self.assertEqual(len(files), len({v['atlas'] for v in self.actors.values()}) + 3)
        # Remove only later explicit additions before comparing historical
        # output bytes; original actor/PNG assertions stay unchanged.
        normalized=dict(files)
        additions = LATER_RESOURCES
        for resource in additions:
            if 'atlasResource' not in self.actors[f'npc:{resource}']:
                del normalized[f'npc/{resource}.png']
        actors={k:v for k,v in self.actors.items() if v['resource'] not in additions}
        payload=json.dumps(actors,ensure_ascii=False,separators=(',',':'))
        validation=json.loads((self.out/'npc-assets-validation.json').read_text())
        for resource in additions:
            validation['resources'].remove(resource)
        remaining_sources = {name for resource in validation['resources']
                             for name in npc.VERIFIED[resource]['files']}
        validation['source_sha256'] = {name: sha for name, sha in validation['source_sha256'].items()
                                       if name == 'MixMaster.exe' or name in remaining_sources}
        #77 shares np044 with90 but introduces that hash earlier in insertion
        #order. Restore the original31-resource order, not any source value.
        ordered=['MixMaster.exe']
        for resource in validation['resources']:
            for name in npc.VERIFIED[resource]['files']:
                if name not in ordered:ordered.append(name)
        self.assertEqual(set(ordered),set(validation['source_sha256']))
        validation['source_sha256']={name:validation['source_sha256'][name] for name in ordered}
        restored={'npc-assets.json':payload+'\n','npc-assets.js':'window.NPC_ASSETS='+payload+';\n',
                  'npc-assets-validation.json':json.dumps(validation,ensure_ascii=False,indent=2)+'\n'}
        for name,text in restored.items():
            raw=text.encode();normalized[name]={'bytes':len(raw),'sha256':npc.digest(raw)}
        self.assertEqual(normalized,self.evidence['output_files'])
        self.assertEqual(len(normalized),34)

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

    def test_actual_entities_use_existing_renderer_with_original_names_and_namespace(self):
        # Actual snapshots, generated assets; Canvas and image readiness mocked.
        program = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
global.window={};global.GAMEPLAY_ASSETS={'89':{name:'monster collision'},'271':{name:'monster collision'}};
vm.runInThisContext(fs.readFileSync(process.argv[1]+'/npc-assets.js','utf8'));
vm.runInThisContext(fs.readFileSync('web/gameplay-ui.js','utf8'));
const u=Object.create(window.GameplayUI.prototype),images={},draws=[],labels=[];
u.actorAssets={...GAMEPLAY_ASSETS,...window.NPC_ASSETS};
for(const [key,a] of Object.entries(u.actorAssets))images[key]={src:a.atlas,complete:true,naturalWidth:1};
Object.assign(u,{images,attacks:new Map(),v:{camera:{x:0,y:0},remoteActors:new Map()},pos:()=>({x:200,y:200}),ctx:{drawImage(...a){draws.push(a)},fillText(t){labels.push(t)},strokeText(){},beginPath(){},arc(){throw Error('unexpected placeholder')},fill(){}}});
const report=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
for(const step of report.steps){
 if(!['before_cast','cast_result','recovered'].includes(step.step))continue;
 for(const e of Object.values(step.state.world.entities)){
  if(e.kind!==5)continue;
  const before=draws.length;u.drawEntity(e);
  assert.equal(draws.length,before+1);
  assert.equal(draws.at(-1)[0].src,'npc/'+e.resource+'.png');
  assert.equal(labels.at(-1),e.resource===89?'仓库管理员':'沃普');
  assert.equal(u.actorResourceKey(e.resource,5),'npc:'+e.resource);
  assert.equal(u.actorResourceKey(e.resource,4),String(e.resource));
 }
}
assert.equal(draws.length,6);
console.log('Three actual snapshots use original89/271 resources and names; mock Canvas only.');
"""
        result = subprocess.run(['node','-e',program,str(self.out),str(ROOT/self.evidence['report'])],cwd=ROOT,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__ == '__main__':
    unittest.main()
