"""T604 original gate cells, resource197 source guards and old byte preservation."""
import _paths
from _map_catalog import check_export
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import build_gameplay_assets as gameplay
from ina import parse_ina
from map_region_assets import sha
from build_world import parse_map
from record_t604_route_assets_evidence import packs

REPO=Path(__file__).resolve().parents[2]


class Quest2RouteAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(os.environ.get('LRMM_ROUTE_EXPORT_ROOT',str(gameplay.OUT)))
        cls.evidence=json.loads((REPO/'docs/evidence/t604-route-assets-source.json').read_text())
        # T604 hashes describe its historical nineteen-actor set, not future defaults.
        parent=Path(os.environ.get('LRMM_ASSET_TEST_TMP',str(REPO/'var/t604-assets/tests')))
        parent.mkdir(parents=True,exist_ok=True)
        cls.temp=tempfile.TemporaryDirectory(dir=parent)
        cls.actor_out=Path(cls.temp.name)
        cls.historical=gameplay.LEGACY_ACTORS+gameplay.BEGINNER_ACTORS+gameplay.QUEST_ROUTE_ACTORS+gameplay.QUEST2_ROUTE_ACTORS
        with contextlib.redirect_stdout(io.StringIO()):
            cls.report=gameplay.build(cls.historical,cls.actor_out)
        cls.packs=packs(cls.actor_out/'gameplay-assets.js')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_original_197_mapping_sources_and_default_selection(self):
        row=next(r for r in gameplay.rows('monster') if r[0]=='197')
        self.assertEqual(row,self.evidence['monster']['row'])
        self.assertEqual(row[:3],['197','大头鹰','59'])
        self.assertEqual(gameplay.QUEST2_ROUTE_ACTORS,(197,))
        self.assertEqual(len(self.historical),19)
        self.assertEqual(gameplay.DEFAULT_ACTORS,self.historical+gameplay.MAP023_ACTORS+gameplay.SYNTHESIS_PARTNER_ACTORS+gameplay.SYNTHESIS_RESULT_ACTORS+gameplay.MAP114_ACTORS+gameplay.FOREST_ACTORS+gameplay.PET_TARGET_ACTORS+gameplay.CURRENT_PET_ACTORS+gameplay.MAP014_ACTORS+gameplay.HUNTING_MAP_ACTORS+gameplay.FRONTIER_ACTORS)
        self.assertEqual(set(self.packs),{str(r) for r in self.historical})
        self.assertEqual(self.packs['197']['source'],'mh059')
        self.assertEqual(self.report['actor_coverage']['197'],self.evidence['monster']['coverage'])
        self.assertEqual(self.report['quest_route_selection_sources']['197'],gameplay.QUEST2_ROUTE_SOURCE)
        for name,digest in self.evidence['monster']['source_sha256'].items():
            self.assertEqual(sha((gameplay.ROOT/name).read_bytes()),digest)
        self.assertEqual(sha((gameplay.ROOT/'script/monster.sct').read_bytes()),self.evidence['monster']['monster_sct_sha256'])

    def test_old_eighteen_actor_bytes_shared_outputs_and_all_output_hashes(self):
        self.assertEqual(len(self.evidence['old_actors']),18)
        for key,expected in self.evidence['old_actors'].items():
            actor=self.packs[key]
            self.assertEqual(sha(json.dumps(actor,sort_keys=True,separators=(',',':')).encode()),expected['actor_sha256'])
            self.assertEqual(sha((self.actor_out/actor['atlas']).read_bytes()),expected['png_sha256'])
        for name,digest in self.evidence['unchanged_shared_outputs'].items():
            self.assertEqual(sha((self.actor_out/name).read_bytes()),digest)
        for name,digest in self.evidence['output_sha256'].items():
            if name.startswith('maps/'):
                check_export(self, name, (self.out/name).read_bytes(), digest,
                             '99048f23cf19191583ebeb90f5aa6055babd0590',
                             archived='LRMM_ROUTE_EXPORT_ROOT' in os.environ)
            else:
                self.assertEqual(sha((self.actor_out/name).read_bytes()), digest, name)

    def test_all_original_exit_cells_and_arrival_regions(self):
        for key,expected in self.evidence['gates'].items():
            mid,attr=key.split(':');raw=(gameplay.ROOT/f'map/{mid}.xmp').read_bytes()
            self.assertEqual(sha(raw),expected['source_sha256'])
            cells=list(struct.iter_unpack('<BHH',raw[21:327701]))
            pts=[(x,y) for x in range(256) for y in range(256) if cells[x*256+y][1]==int(attr)]
            self.assertEqual(len(pts),expected['count'])
            self.assertEqual([min(x for x,y in pts),max(x for x,y in pts),min(y for x,y in pts),max(y for x,y in pts)],expected['bounds'])
            self.assertEqual(sum(not cells[x*256+y][0]&1 for x,y in pts),expected['channel0_walkable'])
            self.assertEqual(sha(b''.join(struct.pack('<2H',*p) for p in pts)),expected['cells_sha256'])
            original=parse_map(raw);tail=original['tail']
            regions=[dict(zip(('label','xmin','xmax','ymin','ymax'),struct.unpack_from('<5h',tail,p))) for p in range(1,1+10*tail[0],10)]
            self.assertTrue(any(r['label']==int(attr) for r in regions),key)
            if mid in ('059','023'):
                world=json.loads((self.out/f'maps/{mid}/world.json').read_text())
                self.assertEqual(world['region_metadata']['ordered_regions'],regions)
        self.assertEqual([r['values'] for r in self.evidence['gate_pairing']['rows']],[[17,101,59,102],[59,102,17,101],[59,101,23,101],[23,101,59,101]])

    def test_missing_changed_sprite_and_invalid_reference_publish_nothing(self):
        parent=Path(os.environ.get('LRMM_ASSET_TEST_TMP',str(REPO/'var/t604-assets/tests')));parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            target=Path(tmp)/'never';read=Path.read_bytes
            for name in ('script/monster.sct','sprite/mh059.ina','sprite/mh059.an'):
                for missing in (True,False):
                    def changed(path):
                        if path==gameplay.ROOT/name:
                            if missing:raise FileNotFoundError(path)
                            return read(path)+b'bad'
                        return read(path)
                    with patch.object(Path,'read_bytes',changed),self.assertRaises((ValueError,FileNotFoundError)):
                        gameplay.build([197],target)
                    self.assertFalse(target.exists())
            def invalid(path):
                ina=parse_ina(path);layer=next(i for i,v in enumerate(ina['enabled']) if v)
                ina['actions'][0]['steps'][0]['layers'][layer]['frame']=999999
                return ina
            with patch.object(gameplay,'parse_ina',invalid),self.assertRaisesRegex(ValueError,'invalid AN frame'):
                gameplay.build([197],target)
            self.assertFalse(target.exists())
