"""002 field and 063 town. Original map cells, atlases, region suffix and two-way gates."""
import _paths
import json
import os
from pathlib import Path
import struct
import unittest

from build_world import parse_map
from decode import ROOT, OUT
from map_collision import load_collision
import map_registered_regions as regions
from test_quest2_maps_export import RouteMapChecks


class HellsMapChecks(RouteMapChecks):
    @classmethod
    def setUpClass(cls):
        cls.output = Path(os.environ.get('LRMM_HELLS_EXPORT_ROOT', str(OUT)))
        cls.folder = cls.output/'maps'/cls.MID
        cls.world = json.loads((cls.folder/'world.json').read_bytes())
        cls.report = json.loads((cls.folder/'world-validation.json').read_bytes())
        evidence = json.loads((_paths.ROOT/'tests/fixtures/map-hells.json').read_bytes())
        cls.evidence = evidence['maps'][cls.MID]
        cls.raw = (ROOT/f'map/{cls.MID}.xmp').read_bytes()
        cls.original = parse_map(cls.raw)
        rects = cls.evidence['ordered_regions']
        suffix = cls.raw[-cls.SUFFIX_BYTES:] if cls.SUFFIX_BYTES else b''
        cls.evidence['tail_hex'] = (bytes([len(rects)]) + b''.join(
            struct.pack('<5h', *(r[k] for k in regions.REGION_FIELDS)) for r in rects)
            + bytes([cls.BACKGROUND_BYTE]) + suffix).hex()

    def test_verified_cache_files_and_collision(self):
        _, flags, source = load_collision(self.world, self.MID)
        self.assertEqual(source, self.evidence['source']['sha256'])
        self.assertEqual(flags, bytes(cell[0] for cell in self.original['cells']))
        self.assertEqual(self.world['region_metadata']['tail']['suffix_sha256'],
                         self.evidence['source']['suffix_sha256'])
        for name, digest in self.evidence['output_sha256'].items():
            self.assertEqual(regions.sha((self.folder/name).read_bytes()), digest, name)


class Map002ExportTest(HellsMapChecks, unittest.TestCase):
    MID = '002'


class Map063ExportTest(HellsMapChecks, unittest.TestCase):
    MID = '063'
    BACKGROUND_BYTE = 9
    SUFFIX_BYTES = 108


class HellsGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        evidence = json.loads((_paths.ROOT/'tests/fixtures/map-hells.json').read_bytes())
        cls.gates = evidence['gates']

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE'), 'optional pinned offline static data image')
    def test_pinned_gate_npc_and_dragon_rows(self):
        from research_quest_entry import RawExt, member, row
        fs = RawExt(Path(os.environ['LRMM_QUEST_IMAGE']))
        try:
            gate, npc, mob = [member(fs, 's_'+table+'.MYD') for table in ('gate', 'npc', 'mob')]
        finally:
            fs.f.close()
        for g in self.gates:
            self.assertEqual(struct.unpack_from('<B4H', gate, g['offset']),
                             (255, int(g['origin']), g['attr'], int(g['destination']), g['layer']))
        self.assertEqual(row(npc, 5378, 10, 217)['fields'][2:6], ['52','2','134','121'])
        self.assertEqual(row(npc, 2818, 10, 60)['fields'][2:6], ['2','63','145','174'])
        dragon = row(mob, 1040, 61, 91)['fields']
        self.assertEqual((dragon[1], dragon[7], dragon[14], dragon[15]), ('2','3','29','飞天龙'))

    def test_all_arrival_cells_reach_return_without_other_exits(self):
        maps = {mid: parse_map((ROOT/f'map/{mid}.xmp').read_bytes())
                for mid in ('002', '006', '025', '063')}
        pairs = {(g['origin'], g['attr'], g['destination'], g['layer']) for g in self.gates}
        self.assertEqual(len(pairs), 6)
        for g in self.gates:
            origin, attr, dest, layer = g['origin'], g['attr'], g['destination'], g['layer']
            self.assertIn((dest, layer, origin, attr), pairs)
            cells = maps[origin]['cells']
            trigger = {divmod(i, 256) for i, (_, code, _) in enumerate(cells) if code == attr}
            self.assertEqual(len(trigger), g['count'])
            self.assertEqual([fn(p[axis] for p in trigger) for axis in (0,1) for fn in (min,max)], g['bbox'])
            reachable = {(x,y) for x,y in trigger if not cells[256*x+y][0] & 1}
            self.assertEqual(len(reachable), g['walkable'])
            # Flood fill the return approach with all other gate cells excluded.
            todo = list(reachable)
            for x,y in todo:
                for u,v in ((x-1,y), (x+1,y), (x,y-1), (x,y+1)):
                    if not (0 <= u < 256 and 0 <= v < 256) or (u,v) in reachable:
                        continue
                    flags, code, _ = cells[256*u+v]
                    if not flags & 1 and code == 0:
                        reachable.add((u,v))
                        todo.append((u,v))
            tail = maps[origin]['tail']
            rects = list(struct.iter_unpack('<5h', tail[1:1+tail[0]*10]))
            arrivals = {(x,y) for label,l,r,t,b in rects if label == attr
                        for x in range(l,r+1) for y in range(t,b+1)}
            self.assertTrue(arrivals and arrivals <= reachable and not arrivals & trigger)
            if origin == '002':
                self.assertIn((179,203), reachable)
                self.assertTrue(any(k == 3 and l <= 179 <= r and t <= 203 <= b for k,l,r,t,b in rects))
