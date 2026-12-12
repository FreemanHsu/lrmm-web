"""T795 map113 registration, old eight specs and strict source guards."""
import _paths
import copy
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch, call
import build_playable_maps
from build_world import MAPS
import map_registered_regions as regions

REPO=Path(__file__).resolve().parents[2]


class Map113RegistrationTest(unittest.TestCase):
    def setUp(self):
        self.evidence=json.loads((REPO/'docs/evidence/t795-map113-source.json').read_text())
        self.manifest=json.loads(regions.MANIFEST.read_text())

    def test_exact_registry_original_names_and_old_specs(self):
        self.assertEqual(set(MAPS), {'002','003','006','014','017','023','025','057','059','063','111','112','113','114','130'})
        self.assertEqual(set(MAPS),set(regions.MAP_IDS))
        self.assertEqual(set(self.evidence['old_map_specs']),set(MAPS)-{'006','014','002','025','063','113','114'})
        self.assertEqual(set(self.evidence['old_map_previews']),set(MAPS)-{'006','014','002','025','063','113','114'})
        current=json.loads((REPO/'docs/evidence/t803-map114-source.json').read_text())
        self.assertEqual(current['previous_manifest_sha256'],self.evidence['manifest_sha256'])
        added = json.loads((REPO/'docs/evidence/t925-map006-source.json').read_text())
        self.assertEqual(added['previous_manifest_sha256'], current['manifest_sha256'])
        next_map = json.loads((REPO/'docs/evidence/t942-map014-source.json').read_text())
        self.assertEqual(next_map['previous_manifest_sha256'], added['manifest_sha256'])
        successor = json.loads((REPO/'tests/fixtures/map025.json').read_text())
        self.assertEqual(successor['previous_manifest_sha256'], next_map['manifest_sha256'])
        hells = json.loads((REPO/'tests/fixtures/map-hells.json').read_text())
        self.assertEqual(hells['previous_manifest_sha256'], successor['manifest_sha256'])
        self.assertEqual(regions.sha(regions.MANIFEST.read_bytes()), hells['manifest_sha256'])
        for mid,spec in self.evidence['old_map_specs'].items():
            self.assertEqual(self.manifest['maps'][mid],spec)
        for mid,spec in self.evidence['old_map_previews'].items():
            self.assertEqual(MAPS[mid],spec)
        self.assertEqual(self.evidence['previous_manifest_sha256'],
                         'd50c9836ab5a168cab26bcb8a771b119ba201f04287cc25abebcc1e726c3fe0d')
        self.assertEqual(self.evidence['t791_frontier_sha256'],
                         '54263e4c87e5ae7b928587651368e1e76c0435f426ac3f5710134f6ebf6bccda')
        for mid,tile,second in [('113',12,0)]:
            spec=self.manifest['maps'][mid]
            self.assertEqual(spec,self.evidence['source'])
            self.assertEqual((spec['tile_set'],spec['second_set']),(tile,second))
            row=bytes.fromhex(spec['sct_row']['hex']).decode('gb18030').rstrip().split('\t')
            self.assertEqual((int(row[0]),row[1],row[5]),(int(mid),MAPS[mid]['label'],'0'))
            self.assertEqual(MAPS[mid]['preview'],MAPS['017']['preview'])
            self.assertNotIn('spawn',MAPS[mid])

    def test_targeted_and_default_cli_selection(self):
        for mid in ('113',):
            with patch.object(build_playable_maps,'build') as build:
                build_playable_maps.main(['--map',mid,'--output-dir','isolated'])
            build.assert_called_once_with(mid,output_dir='isolated',region_profile=regions.PROFILE)
        with patch.object(build_playable_maps,'build') as build:
            build_playable_maps.main(['--output-dir','isolated'])
        self.assertEqual(build.call_args_list,[call(mid,output_dir='isolated',region_profile=regions.PROFILE) for mid in MAPS])

    def synthetic(self,mid,mutate=None):
        spec=self.manifest['maps'][mid];tail=bytes.fromhex(self.evidence['tail_hex'])
        data=(struct.pack('<B4I2H',spec['header_flag'],0,0,256,256,spec['tile_set'],spec['second_set'])+
            bytes(256*256*5)+struct.pack('<I',spec['name_count'])+bytes(spec['name_count']*16)+
            struct.pack('<I',spec['object_count'])+bytes(spec['object_count']*34)+tail)
        parsed={k:spec[k] for k in ('header_flag','width','height','tile_set','second_set','tail_offset')}
        parsed.update(objects=[{}]*spec['object_count'],tail=tail)
        row=spec['sct_row'];prefix=b'x\n'*(row['line']-2)
        plain=prefix+b'x'*(row['offset']-len(prefix)-1)+b'\n'+bytes.fromhex(row['hex'])
        manifest=copy.deepcopy(self.manifest);manifest['maps'][mid]['sha256']=regions.sha(data)
        if mutate:data,parsed,plain=mutate(data,parsed,plain)
        raw=json.dumps(manifest).encode()
        with patch.object(Path,'read_bytes',return_value=raw),patch.object(regions,'MANIFEST_SHA256',regions.sha(raw)),patch.object(regions,'decode_static_sct',return_value=plain):
            return regions.prepare(mid,data,parsed,lambda _:b'synthetic SCT',profile=regions.PROFILE)

    def test_all_ordered_regions_and_complete_tail(self):
        for mid in ('113',):
            result=self.synthetic(mid)
            self.assertEqual(result['ordered_regions'],self.evidence['ordered_regions'])
            self.assertEqual((result['tail']['background_byte'],result['tail']['suffix_bytes'],result['static_label']),(0,0,0))

    def test_original_identity_parsed_geometry_and_sct_drift_rejected(self):
        for mid in ('113',):
            for at in (0,19,21,self.manifest['maps'][mid]['tail_offset'],-1):
                def changed(d,p,s):
                    b=bytearray(d);b[at]^=1;return bytes(b),p,s
                with self.subTest(mid=mid,at=at),self.assertRaisesRegex(ValueError,'source identity'):self.synthetic(mid,changed)
            for key,value in [('second_set',1),('width',True),('objects',[]),('tail',b'')]:
                with self.subTest(mid=mid,key=key),self.assertRaisesRegex(ValueError,'parsed registered'):
                    self.synthetic(mid,lambda d,p,s:(d,{**p,key:value},s))
            row=bytes.fromhex(self.manifest['maps'][mid]['sct_row']['hex'])
            for alter in (lambda s:s+row,lambda s:s.replace(row,row.replace(b'\t0\t',b'\t1\t',1))):
                with self.assertRaisesRegex(ValueError,'SCT row'):self.synthetic(mid,lambda d,p,s:(d,p,alter(s)))
