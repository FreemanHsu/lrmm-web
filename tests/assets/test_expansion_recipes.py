"""Opt-in static replay. No SQL or network, no write eligibility from the image."""
import _paths
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import unittest

from pet_synthesis_recipes import CONFIG_REPORT_SHA256, ROUTE_REPORT_SHA256, synthesis_profile
from protocol import TABLE, crypt
from research_core_save import Ext3Snapshot, SOURCES
from research_quest_entry import PINS
from review_frontier_art import records

IMAGE = os.getenv('LRMM_SYNTHESIS_IMAGE') or os.getenv('LRMM_QUEST_IMAGE')
# Order is significant. The third value is the configured result, never an ACK.
CANDIDATES = ((2, 85, 53), (194, 213, 29), (194, 216, 29), (258, 249, 259),
              (257, 216, 259), (197, 193, 137), (236, 227, 240), (213, 215, 263),
              (121, 216, 227), (197, 57, 137), (121, 245, 227), (25, 121, 29))
# Resource -> name, race, base level, one source region (or None for result only).
SPECIES = {
    2: ('黑球球', 1, 1, (3, 1)), 25: ('ET宝宝', 0, 11, (23, 3)),
    29: ('飞天龙', 0, 20, (2, 3)),
    53: ('奶嘴鹰', 1, 5, None), 57: ('邦迪', 1, 7, (161, 2)),
    85: ('蹦蹦兔', 2, 3, (3, 4)), 121: ('扇尾鸟', 3, 7, (161, 1)),
    137: ('博士鹰', 3, 21, None), 193: ('绿叶宝宝', 5, 11, (23, 6)),
    194: ('憨豆龙', 0, 15, (6, 1)), 197: ('大头鹰', 3, 11, (23, 4)),
    208: ('变异邦迪', 1, 16, (6, 4)), 213: ('皮皮', 0, 13, (6, 3)),
    215: ('小鬼', 1, 11, (23, 5)), 216: ('幽灵狗', 1, 13, (6, 3)),
    227: ('罗基仁', 3, 25, (15, 1)), 236: ('大嘴怪', 5, 24, (15, 1)),
    240: ('节节高', 5, 33, None), 245: ('灵灵', 6, 7, (17, 4)),
    249: ('小丑怪', 6, 15, (6, 1)),
    254: ('钳子怪', 7, 7, (161, 3)), 257: ('那莎波', 7, 13, (6, 2)),
    258: ('望远镜晃晃', 7, 15, (6, 1)), 259: ('牛牛龟', 7, 25, None),
    263: ('阿莫布', 0, 26, None),
}


def pinned_rows(blob, count, bitmap):
    """Read every complete block in the two pinned files, retaining duplicates."""
    at = 0
    while at < len(blob):
        kind = blob[at]
        if kind not in (1, 3) or at + 4 > len(blob):
            raise ValueError('Unknown static record header')
        pos = at + (3 if kind == 1 else 4)
        end = pos + int.from_bytes(blob[at+1:at+3], 'big')
        pad = blob[at+3] if kind == 3 else 0
        if blob[end:end+pad] != bytes(pad) or blob[pos:pos+len(bitmap)] != bitmap:
            raise ValueError('Invalid static padding or null mask')
        pos += len(bitmap)
        fields = []
        for _ in range(count):
            if pos >= end or end > len(blob) or pos + 1 + blob[pos] > end:
                raise ValueError('Truncated static field')
            size = blob[pos]
            fields.append(blob[pos+1:pos+1+size])
            pos += size + 1
        if pos != end:
            raise ValueError('Unconsumed static record bytes')
        yield fields
        at = end + pad


@unittest.skipUnless(IMAGE, 'set LRMM_SYNTHESIS_IMAGE to the local original ext partition')
class OriginalRecipes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fs = Ext3Snapshot(Path(IMAGE))
        cls.addClassCleanup(fs.handle.close)
        def read(name, digest):
            blob = fs.file('/var/lib/mysql/S_Data/' + name)
            if hashlib.sha256(blob).hexdigest() != digest:
                raise ValueError('Changed static file ' + name)
            return blob
        mix = read('s_mix.MYD', '66c2587a3ccc857316d53fb45e53d2e404e76ed95e5caa413ff3d4bf85c5492e')
        cls.form = read('s_mix.frm', 'adca805b6624e7401177dcdf404b89806cfc0b65445231636af29a9d30c7ccff')
        cls.monster_form = read('s_monster.frm', 'f260585d30d2ddaaf92c3bb94a01938cc3a7468cd61f76d5a9ad979e69391bbc')
        monsters = read('s_monster.MYD', SOURCES['/var/lib/mysql/S_Data/s_monster.MYD']['sha256'])
        cls.mobs = list(records(read('s_mob.MYD', PINS['s_mob.MYD']), 61, 15))
        cls.rows = [tuple(int(x) for x in row) for row in pinned_rows(mix, 6, b'\xc0')]
        cls.species = {}
        for row in pinned_rows(monsters, 31, bytes(3)+b'\x80'):
            resource = int(row[0])
            if resource in cls.species:
                raise ValueError('Duplicate monster ID')
            cls.species[resource] = tuple(int(row[n]) for n in (2, 3, 28, 11))

    def test_original_tables_and_every_t655_anchor(self):
        self.assertTrue(self.form.endswith(b'\xffmode\xffmainnum\xffmaingrade\xffsubnum\xffsubgrade\xffresult\xff\0'))
        self.assertTrue(self.monster_form.endswith(b'\xffmix_restrict\xffduration\xffduration_type\xff\0'))
        self.assertEqual(Counter(r[0] for r in self.rows), {2: 720})
        self.assertEqual((len(self.species), len(self.mobs)), (1418, 889))
        raw = (_paths.ROOT / 'docs/evidence/t655-synthesis-partners-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), CONFIG_REPORT_SHA256)
        report = json.loads(raw)
        anchors = {208, 278, 327, 341}
        selected = [r for r in self.rows if r[1] in anchors or r[3] in anchors]
        columns = ('type', 'main', 'main_mixnum', 'sub', 'sub_mixnum', 'result')
        self.assertCountEqual(selected, [tuple(r[k] for k in columns) for r in report['recipes']])
        for s in report['related_monsters']:
            self.assertEqual(self.species[s['resource']][:3], (s['race'], s['baselevel'], s['forbid']))

    def test_deployment_proof_and_static_selection_match_including_forbid_and_levels(self):
        raw = (_paths.ROOT / 'docs/evidence/t1802-world/recipe-proof.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), ROUTE_REPORT_SHA256)
        rows = json.loads(raw)['rows']
        species = sorted({i for triple in CANDIDATES for i in triple})
        self.assertEqual(rows[25:-2], [[i, *self.species[i][:3]] for i in species])
        self.assertEqual(rows[13:25], sorted([2, m, 0, s, 0, r] for m, s, r in CANDIDATES))
        for main, sub, result in CANDIDATES:
            self.assertEqual([r for r in self.rows if (r[1], r[3]) == (main, sub)], [(2, main, 0, sub, 0, result)])
            profile = synthesis_profile({'resource': main}, {'resource': sub}, {})
            self.assertEqual((profile['main_base_level'], profile['sub_base_level'], profile['result_resource']),
                             (self.species[main][1], self.species[sub][1], result))
            self.assertIsNone(synthesis_profile({'resource': sub}, {'resource': main}, {}))
        focus = {215, 216, 254}
        self.assertCountEqual([(r[1], r[3], r[5]) for r in self.rows if focus.intersection((r[1], r[3]))],
                              [r for r in CANDIDATES if focus.intersection(r[:2])])
        self.assertIn((2, 193, 0, 197, 0, 235), self.rows)
        self.assertEqual(sum(r[1:4:2] == (287, 299) for r in self.rows), 2)

    def test_east_route_intersection_includes_both_material_directions(self):
        def resources(maps):
            return {r[14] for _, r in self.mobs for i, zone in enumerate(r[1:7])
                    if zone in maps and r[19+i] > 0}
        east = resources({160, 161, 17})
        common = east | resources({6, 15, 23})
        self.assertCountEqual([(m, s, result) for _, m, _, s, _, result in self.rows
                               if {m, s} <= common and east.intersection((m, s))],
                              [c for c in CANDIDATES if east.intersection(c[:2])])

    def test_materials_results_and_source_regions(self):
        self.assertTrue({x for triple in CANDIDATES for x in triple} <= set(SPECIES))
        for resource, (_, race, level, source) in SPECIES.items():
            self.assertEqual(self.species[resource][:3], (race, level, 0))
            if source:
                self.assertGreater(self.species[resource][3], 0)
                self.assertTrue(any(r[14] == resource and (zone, r[7+i]) == source and r[19+i] > 0
                                    for _, r in self.mobs for i, zone in enumerate(r[1:7])), resource)


@unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT'), 'set LRMM_CLIENT_ROOT to the 1707 client')
class ClientNames(unittest.TestCase):
    def test_1707_display_names(self):
        raw = (Path(os.environ['LRMM_CLIENT_ROOT'])/'data/script/monster.sct').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820')
        names = {int(row[0]): row[1] for row in (line.split('\t') for line in
                 crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines()) if row[0].isdigit()}
        for resource, (name, *_) in SPECIES.items():
            self.assertEqual(names[resource], name)
