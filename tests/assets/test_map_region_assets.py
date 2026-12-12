"""T322 original-source rebuild; explicit source root, isolated var/t322 outputs."""
import _paths
import base64
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from build_world import MAPS, build, parse_map
import map_region_assets as region
from test_map_object_build import EXPECTED

REPO = Path(__file__).resolve().parents[2]
OUT = REPO/'var/t322'


class MapRegionAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if 'LRMM_CLIENT_ROOT' not in os.environ:
            raise RuntimeError('explicit LRMM_CLIENT_ROOT required')
        cls.root=Path(os.environ['LRMM_CLIENT_ROOT'])/'data'
        OUT.mkdir(parents=True,exist_ok=True)
        os.environ['LRMM_CONFIG']=str(OUT/'config-must-not-exist.json')
        if Path(os.environ['LRMM_CONFIG']).exists():raise RuntimeError('config sentinel exists')
        paths={'script/map.sct'}
        for mid in (*EXPECTED,'176'):
            paths.add(f'map/{mid}.xmp')
            parsed=parse_map((cls.root/f'map/{mid}.xmp').read_bytes())
            paths.add(f"tile/{parsed['tile_set']}.tile")
            for obj in parsed['objects']:
                paths.update(f"objects/{obj['resource']}.{ext}" for ext in ('an','ina'))
        cls.before={p:region.sha((cls.root/p).read_bytes()) for p in sorted(paths)}
        cls.report=dict(source_sha256=cls.before,registered={},preview={})

    @classmethod
    def tearDownClass(cls):
        after={p:region.sha((cls.root/p).read_bytes()) for p in cls.before}
        cls.report['sources_unchanged']=after==cls.before
        (OUT/'assets-report.json').write_text(json.dumps(cls.report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
        if after!=cls.before:raise AssertionError('original source changed')

    def test_original_pair_and_all_input_drift_rejected(self):
        data=(self.root/'map/176.xmp').read_bytes();parsed=parse_map(data)
        sct=(self.root/'script/map.sct').read_bytes()
        metadata=region.prepare('176',data,parsed,lambda p:sct,profile=region.PROFILE)
        self.assertEqual(metadata['source_sha256'],{'map/176.xmp':region.MAP_SHA256,'script/map.sct':region.SCT_SHA256})
        self.assertEqual(metadata['static_label'],0)
        self.assertEqual(len(metadata['ordered_regions']),41)
        self.assertEqual(metadata['ordered_regions'][0],dict(label=254,xmin=210,xmax=222,ymin=44,ymax=58))
        self.assertEqual(metadata['ordered_regions'][-1],dict(label=1,xmin=157,xmax=161,ymin=115,ymax=119))
        for changed in (data[:-1],data+b'\0',data[:50]+bytes([data[50]^1])+data[51:]):
            with self.assertRaisesRegex(ValueError,'map source identity'):
                region.prepare('176',changed,parsed,lambda p:sct,profile=region.PROFILE)
        for changed in (sct[:-1],sct+b'\0',sct[:4317]+bytes([sct[4317]^1])+sct[4318:]):
            with self.assertRaisesRegex(ValueError,'SCT source identity'):
                region.prepare('176',data,parsed,lambda p:changed,profile=region.PROFILE)
        self.report['metadata']=metadata

    def test_isolated_176_rebuild_preserves_raw_grid_objects_and_atlases(self):
        spec=dict(label='T322 offline source 176',preview=dict(MAPS['130']['preview']))
        with patch.dict(MAPS,{'176':spec}),contextlib.redirect_stdout(io.StringIO()):
            strict=build('176',output_dir=OUT/'strict')
            original_read=Path.read_bytes
            reads={self.root/'map/176.xmp':0,self.root/'script/map.sct':0}
            def read_once(path):
                if path in reads:
                    reads[path]+=1
                    self.assertEqual(reads[path],1,'source re-read after validation')
                return original_read(path)
            with patch.object(Path,'read_bytes',read_once):
                world=build('176',output_dir=OUT/'preview',region_profile=region.PROFILE)
            self.assertEqual(list(reads.values()),[1,1])
        old=OUT/'strict/maps/176';folder=OUT/'preview/maps/176'
        compared=copy.deepcopy(world);metadata=compared.pop('region_metadata')
        self.assertEqual(compared,strict)
        parsed=parse_map((self.root/'map/176.xmp').read_bytes())
        self.assertEqual(len(world['objects']),180)
        self.assertEqual({o['resource'] for o in world['objects']},{'ob353'})
        for source,obj in zip(parsed['objects'],world['objects']):
            self.assertEqual({k:obj[k] for k in source},source)
        flags=bytes(c[0] for c in parsed['cells'])
        attrs=struct.pack('<65536H',*(c[1] for c in parsed['cells']))
        self.assertEqual(base64.b64decode(world['flags_b64']),flags)
        self.assertEqual(base64.b64decode(world['metadata_b64']),attrs)
        self.assertEqual(world['ground'],parsed['ground'])
        for name in ('ground-atlas.png','objects-atlas.png'):
            self.assertEqual((folder/name).read_bytes(),(old/name).read_bytes())
        report=json.loads((folder/'world-validation.json').read_text())
        self.assertEqual(report['region_metadata'],metadata)
        self.assertEqual(report['unparsed_tail_bytes'],0)
        self.assertEqual(json.loads((old/'world-validation.json').read_text())['unparsed_tail_bytes'],412)
        for p,digest in metadata['source_sha256'].items():self.assertEqual(report['source_sha256'][p],digest)
        self.assertEqual(set(MAPS),set(EXPECTED) | {'002', '003', '006', '014', '017', '023', '025', '059', '063', '113', '114'})
        self.report['preview']=dict(objects=180,regions=41,static_label=0,
            flags_sha256=region.sha(flags),attr16_sha256=region.sha(attrs),
            output_sha256={p.name:region.sha(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()})

    def test_four_original_registered_maps_keep_pinned_outputs(self):
        for mid,(world_hash,atlas_hash) in EXPECTED.items():
            with contextlib.redirect_stdout(io.StringIO()):world=build(mid,output_dir=OUT/'registered')
            folder=OUT/'registered' if mid=='057' else OUT/'registered/maps'/mid
            self.assertNotIn('region_metadata',world)
            report=json.loads((folder/'world-validation.json').read_text())
            self.assertNotIn('region_metadata',report)
            observed={p.name:region.sha(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()}
            self.assertEqual(observed['world.json'],world_hash)
            self.assertEqual(observed['objects-atlas.png'],atlas_hash)
            self.report['registered'][mid]=observed
        self.assertEqual(set(MAPS),set(EXPECTED) | {'002', '003', '006', '014', '017', '023', '025', '059', '063', '113', '114'})


if __name__=='__main__':unittest.main()
