"""Read-only arena and lobby travel evidence. No Lua execution or account access."""
import csv
import hashlib
import json
import os
import sys
import unittest

import _paths
from npc_policy import capabilities
from research_npc_dialog import Lua51Reader, QUEST281_SHA

sys.path.insert(0, str(_paths.ROOT / 'research/s0/d'))
from scan import DIR, IMG, debug
from maps import Grid
from test_town_fare_sources import fields


def rows(path):
    with (_paths.ROOT / 'research/s0' / path).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream, delimiter='\t' if path.endswith('tsv') else ','))


def script(name, digest):
    raw = debug('cat ' + DIR + '/' + name + '.lua')
    if hashlib.sha256(raw).hexdigest() != digest:
        raise AssertionError('Unexpected travel script')
    reader = Lua51Reader(raw)
    proto = reader.prototype()
    if reader.pos != len(raw):
        raise AssertionError('Trailing travel data')
    return proto


def terrain(zone):
    key = f'{zone:03d}'
    meta, = [r for r in rows('c/maps.csv') if r['id'] == key]
    client, = [r for r in rows('h/client-maps.tsv') if r['id'] == key]
    raw = debug('cat /root/mm2/server/zs1/map/' + key + '.xmp')
    if not (meta['status'] == client['status'] == 'verified' and
            hashlib.sha256(raw).hexdigest() == meta['sha256'] == client['client_sha256']):
        raise AssertionError('Unmatched terrain ' + key)
    grid = Grid(raw)
    if {str(k): v for k, v in grid.layers.items()} != json.loads(meta['layers']):
        raise AssertionError('Unexpected layer projection')
    return grid


class ArenaAccess(unittest.TestCase):
    def test_return_sources_are_not_general_dialog_permissions(self):
        actors = {int(r['id']): r for r in rows('d/npcs.tsv')}
        for npc, zone, x, y, script_id in [(274,70,136,88,'D025.0.7'),
                                          (275,71,110,88,'D031.0.5'),
                                          (276,71,161,153,'D031.0.6')]:
            row = actors[npc]
            self.assertEqual(tuple(int(row[k]) for k in ('zone','x','y')), (zone,x,y))
            self.assertEqual((row['functions'],row['status']), (script_id,'verified'))
            self.assertNotIn(str(npc), capabilities())
        for npc in range(229,234):
            self.assertEqual(capabilities()[str(npc)]['choices'], [])


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Requires the pinned S0-D snapshot')
class ArenaSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.city = script('quest41_传送猪和GP场传送', QUEST281_SHA)
        cls.lobby = script('quest47', '0139a828ad60eb3321dd96dc7fa3b18a26bab3807b50bb64bb2dfec3108ccd57')

    def test_five_city_sixth_requests_skip_the_town_payment_helper(self):
        top = self.city
        self.assertEqual(top['constants'][5], 'PK场')
        for i, npc in enumerate((229,231,232,230,233), 1):
            start = 17 + 10*(i-1)
            block = list(map(fields, top['code'][start:start+10]))
            self.assertEqual(block[0], (36,13,0,i))
            self.assertEqual(block[6], (0,0,5,0))
            self.assertEqual(top['constants'][block[-1][3]], 'NPC_QUEST_' + str(npc))
            f = top['children'][i]
            self.assertEqual(f['constants'][9], 6)
            self.assertEqual(f['constants'][14:17], ['MoveZone',70,101])
            self.assertEqual(list(map(fields,f['code'][27:31])),
                             [(1,16,0,9),(1,17,0,5),(4,18,5,0),(21,17,17,18)])
            # Compare request 6, call MoveZone(cnum,70,101), return immediately.
            self.assertEqual(list(map(fields,f['code'][53:62])), [
                (23,0,2,265),(22,0,256,7),(5,5,0,14),(0,6,0,0),(1,7,0,15),
                (1,8,0,16),(28,5,4,1),(1,5,0,2),(30,5,2,0)])

    def test_arena_lists_three_fixed_returns(self):
        top = self.city
        self.assertEqual(list(map(fields,top['code'][67:72])), [
            (36,13,0,6),(0,0,8,0),(0,0,3,0),(0,0,2,0),(7,13,0,18)])
        self.assertEqual(top['constants'][18], 'NPC_QUEST_274')
        f = top['children'][6]
        k, ops = f['constants'], list(map(fields,f['code']))
        self.assertIn('传送是免费的', k[4])
        self.assertEqual([k[i] for i in (5,7,1,8,10)], [2,3,4,'MoveZone',253])
        self.assertEqual([top['constants'][i] for i in (8,3,2)], ['马吉利塔','米格瑞塔','黑尔斯波'])
        self.assertEqual([i for i,op in enumerate(ops,1) if op[0] in (28,29)], [8,31,39,47])
        for i, (choice, dest, zone, count) in enumerate([(5,9,57,24),(7,11,59,36),(1,12,63,32)]):
            self.assertEqual(k[dest], zone)
            self.assertEqual(ops[10+i*4:14+i*4], [
                (1,6+2*i,0,choice),(1,7+2*i,0,6),(4,8+2*i,i,0),(21,7+2*i,7+2*i,8+2*i)])
            block = ops[24+8*i:31+8*i]
            self.assertEqual(block[0], (23,0,2,256+choice))
            self.assertEqual(block[2:], [(5,3,0,8),(0,4,0,0),(1,5,0,dest),(1,6,0,10),(28,3,4,1)])
            grid = terrain(zone)
            cells = grid.layer(253)
            self.assertEqual(len(cells), count)
            self.assertTrue(all(grid.open[c] == 1 for c in cells))

    def test_lobby_uses_dynamic_revive_destination(self):
        for i, npc in [(4,275),(5,276)]:
            self.assertEqual(self.lobby['constants'][i], 'NPC_QUEST_' + str(npc))
            self.assertEqual(list(map(fields,self.lobby['code'][2*i:2*i+2])),
                             [(36,0,0,i),(7,0,0,i)])
            f = self.lobby['children'][i]
            self.assertIn('复活点', f['constants'][4])
            self.assertEqual(f['constants'][5:], ['ZoneIdx','GetZone',255,'ZoneLayer','GetReviveLayer','MoveZone'])
            self.assertEqual(list(map(fields,f['code'][12:32])), [
                (5,3,0,6),(0,4,0,0),(1,5,0,0),(28,3,3,2),(7,3,0,5),
                (5,3,0,5),(24,0,258,3),(22,0,256,11),(5,3,0,5),(25,0,3,263),
                (22,0,256,8),(5,3,0,9),(5,4,0,5),(28,3,2,2),(7,3,0,8),
                (5,3,0,10),(0,4,0,0),(5,5,0,5),(5,6,0,8),(28,3,4,1)])

    def test_all_entry_cells_and_return_speaker_in_layer_44(self):
        zones = {int(r['idx']):r for r in rows('c/zone.csv')}
        for z, restriction in [(70,2),(71,98)]:
            self.assertEqual([int(zones[z][k]) for k in
                              ('PkZoneFlag','nonPkZoneLayernum','revive_zone_layernum','restriction')],
                             [1,44,254,restriction])
        arena = terrain(70)
        arrivals = arena.layer(101)
        band = arena.layer(44)
        self.assertEqual(arrivals, arena.layer(254))
        self.assertEqual(len(arrivals), 144)
        self.assertTrue(arrivals <= band)
        # Block each NPC's 3x3 footprint. No assumption about a running PvP rule.
        speakers = [(int(r['birth_zone_x']),int(r['birth_zone_y'])) for r in rows('c/npc.csv')
                    if r['birth_zone_idx']=='70']
        self.assertCountEqual(speakers, [(129,88),(136,88)])
        blocked = {(x+i)*arena.h+y+j for x,y in speakers for i in (-1,0,1) for j in (-1,0,1)}
        self.assertTrue(blocked <= band)
        self.assertFalse(blocked & arrivals)
        clear = band - blocked
        distances = []
        for c in arrivals:
            self.assertEqual(arena.open[c], 1)
            x,y = divmod(c,arena.h)
            distances.append(max(abs(x-136),abs(y-88)))
            # Witness a route to the near side, without crossing a blocked square.
            path = [(x, j) for j in range(y,87)]
            step = 1 if x <= 136 else -1
            path.extend((i,86) for i in range(x+step,136+step,step))
            self.assertEqual(path[-1], (136,86))
            self.assertTrue(all(a*arena.h+b in clear and arena.open[a*arena.h+b]==1
                                for a,b in path))
        self.assertEqual((min(distances),max(distances)), (3,11))
        lobby = terrain(71)
        self.assertTrue(lobby.layer(254).isdisjoint(lobby.layer(44)))
        self.assertNotIn(101, lobby.layers)
