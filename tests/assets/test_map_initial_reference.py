"""T307 original-source integration; all generated output remains in var/t307."""
import _paths
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import unittest
from unittest.mock import patch

from an_container import parse_an_container
from audit_map_references import Auditor
from build_world import MAPS, build, parse_map
from ina_enabled_projection import PROFILE as INA_PROFILE
import map_initial_reference as ref
from map_object_assets import decode_map_an, map_texture, static_bounds_texture
from ina import parse_ina_bytes
from verify_ob138_projection import reference_rgba
from test_map_object_build import EXPECTED

REPO = Path(__file__).resolve().parents[2]
OUT = REPO/'var/t307'
sha = lambda b: hashlib.sha256(b).hexdigest()


class InitialReferenceAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if 'LRMM_CLIENT_ROOT' not in os.environ:
            raise RuntimeError('explicit LRMM_CLIENT_ROOT required')
        cls.root = Path(os.environ['LRMM_CLIENT_ROOT'])/'data'
        OUT.mkdir(parents=True, exist_ok=True)
        os.environ['LRMM_CONFIG'] = str(OUT/'config-must-not-exist.json')
        if Path(os.environ['LRMM_CONFIG']).exists(): raise RuntimeError('config sentinel exists')
        cls.m = ref.manifest()
        paths = {f"map/{i['map_id']}.xmp" for i in cls.m['maps']}
        for mid in ref.TARGET_MAPS: paths.update(ref.diagnostic(cls.m, mid)['source_sha256'])
        cls.before = {p: sha((cls.root/p).read_bytes()) for p in sorted(paths)}
        cls.report = dict(sources=cls.before, projections={}, builds={}, ordinary_pixels=[], registered={}, audits={})

    @classmethod
    def tearDownClass(cls):
        after = {p: sha((cls.root/p).read_bytes()) for p in cls.before}
        cls.report['sources_unchanged'] = after == cls.before
        (OUT/'assets-report.json').write_text(json.dumps(cls.report, ensure_ascii=False, sort_keys=True, indent=2)+'\n')
        if after != cls.before: raise AssertionError('source changed')

    def prepare(self, mid, parsed=None, read=None):
        data = (self.root/'map'/f'{mid}.xmp').read_bytes()
        return ref.prepare(mid, data, parsed if parsed is not None else parse_map(data),
                           read or (lambda p: (self.root/p).read_bytes()), profile=ref.PROFILE)

    def test_complete_provenance_and_all_seventy_source_pixels(self):
        seen, no_write = 0, 0
        for mid in ref.TARGET_MAPS:
            result = self.prepare(mid)
            self.report['projections'][mid] = result['diagnostic']
            for oid, obj in result['objects'].items():
                row = result['rows'][oid]; name = obj['resource']
                ina = parse_ina_bytes(result['source_bytes'][f'objects/{name}.ina'])
                data = result['source_bytes'][f'objects/{name}.an']
                if not row['frame_in_bounds']:
                    texture = static_bounds_texture(obj, row, ina, row['frame'], False)
                    self.assertEqual((texture['w'], texture['h'], texture['dx'], texture['dy']), (22,21,-10,-11))
                    self.assertNotIn('image', texture); no_write += 1; continue
                frame = parse_an_container(data)['frames'][row['frame']]
                texture = map_texture(decode_map_an(data)[row['frame']], name, row['frame'], False, obj, ina)
                rgba = reference_rgba(data[frame['payload_offset']:frame['next_offset']], *frame['dimensions'])
                self.assertEqual(texture['image'].tobytes(), rgba)
                self.assertEqual([texture['dx'], texture['dy']], frame['anchor'])
                self.report['ordinary_pixels'].append(dict(map=mid, object_id=oid, frame=row['frame'], rgba_sha256=sha(rgba)))
                seen += 1
        self.assertEqual((seen, no_write), (68,2))

    def test_complete_record_source_and_predecessor_drift_rejected(self):
        for mid in ref.TARGET_MAPS:
            data = (self.root/'map'/f'{mid}.xmp').read_bytes()
            parsed = parse_map(data)
            with self.assertRaisesRegex(ValueError, 'map source identity'):
                ref.prepare(mid, data[:-1]+bytes([data[-1]^1]), parsed, lambda _: b'', profile=ref.PROFILE)
            ids = ref.diagnostic(self.m, mid)['object_ids']
            for oid in ids:
                for key,value in [('step',1),('direction',1),('category',3),('x',0)]:
                    changed=copy.deepcopy(parsed);changed['objects'][oid][key]=value
                    with self.assertRaisesRegex(ValueError, 'complete object record'):
                        self.prepare(mid, parsed=changed)
                changed=copy.deepcopy(parsed);changed['objects'][oid]['raw'][26]=1
                with self.assertRaisesRegex(ValueError, 'complete object record'):
                    self.prepare(mid, parsed=changed)
            for relative in ref.diagnostic(self.m, mid)['source_sha256']:
                def read(p):
                    raw=(self.root/p).read_bytes()
                    return raw[:-1]+bytes([raw[-1]^1]) if p == relative else raw
                with self.assertRaisesRegex(ValueError, 'source identity'):
                    self.prepare(mid, read=read)
        # Repin only this test's predecessor bytes to reach the count guard.
        m=copy.deepcopy(self.m);name='ob302';relative='objects/ob302.ina'
        changed=bytearray((self.root/relative).read_bytes());struct.pack_into('<I',changed,444,0);changed=bytes(changed)
        m['predecessors']['resources'][name].update(sha256=sha(changed),header_hex=changed[:484].hex(),declared_count=0,strict_parsed_actions=0)
        with patch.object(ref,'manifest',return_value=m):
            with self.assertRaisesRegex(ValueError, 'predecessor positive count'):
                self.prepare('025',read=lambda p:changed if p==relative else (self.root/p).read_bytes())

    def test_selected_audit_retains_raw_diagnostics_and_profiles_compose(self):
        strict, compat = Auditor(self.root), Auditor(self.root, reference_profile=ref.PROFILE)
        for mid in (*ref.TARGET_MAPS, '009','029','072','180','101'):
            old=strict.map(self.root/'map'/f'{mid}.xmp');new=compat.map(self.root/'map'/f'{mid}.xmp')
            self.assertEqual(old['objects'],new['objects'])
            if mid in ref.TARGET_MAPS:
                projection=new.pop('initial_reference_projection')
                self.assertEqual(projection['status'],'compat_initial_reference_projection')
                self.report['audits'][mid]=projection
                self.assertEqual(sum(len(g['object_ids']) for g in old['objects'] if g['status']=='missing_action'),len(projection['objects']))
            self.assertEqual(old,new)
        both=Auditor(self.root,ina_profile=INA_PROFILE,reference_profile=ref.PROFILE)
        one=Auditor(self.root,ina_profile=INA_PROFILE)
        for mid in ('025','072','180'):
            a=both.map(self.root/'map'/f'{mid}.xmp');b=one.map(self.root/'map'/f'{mid}.xmp')
            a.pop('initial_reference_projection',None);self.assertEqual(a,b)

    def test_five_isolated_builds_and_strict_rejection(self):
        for mid in ref.TARGET_MAPS:
            spec=dict(label='T307 offline source '+mid,preview=dict(MAPS['130']['preview']))
            with patch.dict(MAPS,{mid:spec}),contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(StopIteration): build(mid,output_dir=OUT/'strict-rejected')
                world=build(mid,output_dir=OUT/'preview',reference_profile=ref.PROFILE)
            folder=OUT/'preview/maps'/mid
            self.assertEqual(world['initial_reference_projection'],ref.diagnostic(self.m,mid))
            self.assertEqual([o['id'] for o in world['objects']],list(range(len(world['objects']))))
            parsed=parse_map((self.root/'map'/f'{mid}.xmp').read_bytes())
            for source,obj in zip(parsed['objects'],world['objects']):
                for key,value in source.items(): self.assertEqual(obj[key],value)
            from PIL import Image
            atlas=Image.open(folder/'objects-atlas.png')
            for row in (r for r in self.m['outcomes'] if r['map_id']==mid):
                obj=world['objects'][row['object_id']];t=world['textures'][obj['texture']]
                if not row['frame_in_bounds']:
                    self.assertEqual(t,ref.texture_contract(row));continue
                data=(self.root/'objects'/t['source']).read_bytes();frame=parse_an_container(data)['frames'][t['frame']]
                rgba=reference_rgba(data[frame['payload_offset']:frame['next_offset']],*frame['dimensions'])
                crop=atlas.crop((t['sx'],t['sy'],t['sx']+t['w'],t['sy']+t['h']))
                self.assertEqual(crop.tobytes(),rgba)
            # Accept complete exported worlds through the unchanged renderer API.
            command="const fs=require('fs'),vm=require('vm');global.window={};vm.runInThisContext(fs.readFileSync('web/map-object-renderer.js','utf8'));window.MapObjectRenderer.validateWorld(JSON.parse(fs.readFileSync(process.argv[1],'utf8')));"
            subprocess.run(['node','-e',command,str(folder/'world.json')],cwd=REPO,check=True,capture_output=True,text=True)
            self.report['builds'][mid]=dict(objects=len(world['objects']),textures=len(world['textures']),
                tail_bytes=json.loads((folder/'world-validation.json').read_text())['unparsed_tail_bytes'],
                output_sha256={p.name:sha(p.read_bytes()) for p in folder.iterdir() if p.is_file()})
        self.assertEqual(set(MAPS),set(EXPECTED) | {'002', '003', '006', '014', '017', '023', '025', '059', '063', '113', '114'})

    def test_four_registered_maps_default_bytes_unchanged(self):
        for mid,(world_hash,atlas_hash) in EXPECTED.items():
            with contextlib.redirect_stdout(io.StringIO()): build(mid,output_dir=OUT/'registered')
            folder=OUT/'registered' if mid=='057' else OUT/'registered/maps'/mid
            observed={name:sha((folder/name).read_bytes()) for name in ('world.json','objects-atlas.png')}
            self.assertEqual(observed,{'world.json':world_hash,'objects-atlas.png':atlas_hash})
            self.report['registered'][mid]=observed


if __name__=='__main__':unittest.main()
