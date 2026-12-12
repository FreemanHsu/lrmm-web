"""Map 025 ground/objects, exact bounded T306 projection and 014 return route."""
import _paths
import json
import os
from pathlib import Path
import struct
import unittest

from build_world import parse_map
from decode import ROOT, OUT
from ina import parse_ina, resolve
import map_initial_reference as initial
import map_registered_regions as regions
from map_collision import load_collision
from test_quest2_maps_export import RouteMapChecks


class Map025ExportTest(RouteMapChecks, unittest.TestCase):
    MID = '025'

    @classmethod
    def setUpClass(cls):
        cls.output = Path(os.environ.get('LRMM_MAP025_EXPORT_ROOT', str(OUT)))
        cls.folder = cls.output/'maps/025'
        cls.world = json.loads((cls.folder/'world.json').read_text())
        cls.report = json.loads((cls.folder/'world-validation.json').read_text())
        cls.evidence = json.loads((_paths.ROOT/'tests/fixtures/map025.json').read_text())
        cls.raw = (ROOT/'map/025.xmp').read_bytes()
        cls.original = parse_map(cls.raw)
        rects = cls.evidence['ordered_regions']
        cls.evidence['tail_hex'] = (bytes([len(rects)]) + b''.join(
            struct.pack('<5h', *(r[k] for k in regions.REGION_FIELDS)) for r in rects) + b'\0').hex()

    def test_all_placements_resolve_to_original_initial_frames(self):
        world = self.world
        projection = initial.diagnostic(initial.manifest(), '025')
        self.assertEqual(world['initial_reference_projection'], projection)
        self.assertEqual(self.report['initial_reference_projection'], projection)
        self.assertEqual(len(world['objects']), 1600)
        self.assertEqual(len(world['textures']), 75)
        resources = {name: parse_ina(ROOT/f'objects/{name}.ina') for name in self.evidence['actual_resources']}
        projected = []
        for source, obj in zip(self.original['objects'], world['objects'], strict=True):
            self.assertEqual({k: obj[k] for k in source}, source)
            ina = resources[source['resource']]
            actions = ina['actions']
            index = min(source['action'], len(actions)-1)
            if index != source['action']:
                projected.append(obj['id'])
                self.assertEqual((obj['resource'], obj['effective_action'], obj['step']), ('ob303', 7, 0))
                self.assertEqual(obj['reference_profile'], initial.PROFILE)
            else:
                self.assertNotIn('effective_action', obj)
            action = actions[index]
            frame, mirror = resolve(ina, action, action['steps'][source['step']], 0, 0)
            texture = world['textures'][obj['texture']]
            self.assertEqual((texture['frame'], texture['mirror'], texture['source']),
                             (frame, mirror, source['resource']+'.an'))
        self.assertEqual(projected, projection['object_ids'])
        self.assertEqual(len(projected), 21)

    def test_manifest_outputs_and_gate_cells(self):
        for name, digest in self.evidence['output_sha256'].items():
            raw = (self.folder/name).read_bytes()
            if name in ('world.json', 'world-data.js', 'world-validation.json'):
                current = regions.MANIFEST_SHA256.encode()
                historical = self.evidence['manifest_sha256'].encode()
                self.assertEqual(raw.count(current), 1)
                raw = raw.replace(current, historical, 1)
            self.assertEqual(regions.sha(raw), digest, name)
        _, flags, identity = load_collision(self.world, '025')
        self.assertEqual(identity, self.evidence['source']['sha256'])
        trigger = {divmod(i, 256) for i, (_, attr, _) in enumerate(self.original['cells']) if attr == 103}
        self.assertEqual(trigger, {(x,y) for x in range(151,173) for y in range(227,232)})
        self.assertTrue(all(not flags[x*256+y] & 1 for x, y in trigger))
        self.assertTrue(any(r['label']==1 and r['xmin']<=78<=r['xmax'] and r['ymin']<=208<=r['ymax']
                            for r in self.world['region_metadata']['ordered_regions']))
