"""T326 explicit originals, isolated outputs; no game or shared cache writes."""
import _paths
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from build_world import MAPS, build, parse_map
import map_registered_regions as regions

REPO=Path(__file__).resolve().parents[2]
OUT=REPO/'var/t326'


class RegisteredRegionAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if 'LRMM_CLIENT_ROOT' not in os.environ:raise RuntimeError('explicit LRMM_CLIENT_ROOT required')
        cls.root=Path(os.environ['LRMM_CLIENT_ROOT'])/'data'
        if Path(os.environ.get('LRMM_CONFIG','config.local.json')).exists():
            raise RuntimeError('use explicit absent config sentinel')

    def test_four_real_builds_preserve_grids_objects_and_default_outputs(self):
        manifest=json.loads(regions.MANIFEST.read_bytes())
        evidence=json.loads((REPO/'tests/fixtures/registered-map-regions/evidence.json').read_text())
        baseline=json.loads((REPO/'docs/evidence/t322-root-verification/report.json').read_text())['baseline_outputs']
        paths={'script/map.sct'}
        for mid in ('057', '111', '112', '130'):
            paths.add(f'map/{mid}.xmp')
            m=parse_map((self.root/f'map/{mid}.xmp').read_bytes())
            paths.add(f"tile/{m['tile_set']}.tile")
            for obj in m['objects']:
                paths.update(f"objects/{obj['resource']}.{ext}" for ext in ('an','ina'))
        before={p:regions.sha((self.root/p).read_bytes()) for p in sorted(paths)}
        report={'scope':'offline original registered map region prefixes only','source_sha256':before,'maps':{}}
        for mid in ('057', '111', '112', '130'):
            with contextlib.redirect_stdout(io.StringIO()):
                strict=build(mid,output_dir=OUT/'default')
                raw_read=Path.read_bytes;reads={self.root/f'map/{mid}.xmp':0,self.root/'script/map.sct':0}
                def read_once(path):
                    if path in reads:
                        reads[path]+=1
                        self.assertEqual(reads[path],1,'validated source read twice')
                    return raw_read(path)
                with patch.object(Path,'read_bytes',read_once):
                    world=build(mid,output_dir=OUT/'regions',region_profile=regions.PROFILE)
            self.assertEqual(list(reads.values()),[1,1])
            compared=copy.deepcopy(world);metadata=compared.pop('region_metadata')
            self.assertEqual(compared,strict)
            expected=evidence['maps'][mid]['inspection']['tail']
            self.assertEqual(metadata['ordered_regions'],[
                {k:r[k] for k in regions.REGION_FIELDS} for r in expected['regions']])
            self.assertEqual(metadata['static_label'],0)
            self.assertEqual(metadata['tail']['suffix_hex'],expected['opaque_suffix']['hex'])
            rel=Path('.') if mid=='057' else Path('maps')/mid
            old=OUT/'default'/rel;new=OUT/'regions'/rel
            defaults={p.name:regions.sha(p.read_bytes()) for p in sorted(old.iterdir()) if p.is_file()}
            self.assertEqual(defaults,baseline[mid])
            for name in ('ground-atlas.png','objects-atlas.png'):
                self.assertEqual((old/name).read_bytes(),(new/name).read_bytes())
            validation=json.loads((new/'world-validation.json').read_text())
            self.assertEqual(validation['unparsed_tail_bytes'],108 if mid=='057' else 0)
            self.assertEqual(validation['region_metadata'],metadata)
            self.assertEqual(metadata['source_sha256'][f'map/{mid}.xmp'],manifest['maps'][mid]['sha256'])
            report['maps'][mid]={'regions':len(metadata['ordered_regions']),
                'opaque_suffix_bytes':metadata['tail']['suffix_bytes'],'default_output_sha256':defaults,
                'output_sha256':{p.name:regions.sha(p.read_bytes()) for p in sorted(new.iterdir()) if p.is_file()}}
        self.assertEqual(set(MAPS),set(regions.MAP_IDS))
        after={p:regions.sha((self.root/p).read_bytes()) for p in before}
        self.assertEqual(before,after);report['sources_unchanged']=True
        (OUT/'assets-report.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':unittest.main()
