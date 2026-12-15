"""Phase 10C. Synthetic gateway only. Re-check the provenance lists in events.md."""
import csv
import unittest
from copy import deepcopy

import _paths
import test_gameplay
from gameplay import attack_request
from npc_policy import capabilities, SPECIAL_READS
from region_travel import DIRECTIONS
from shop_session import shop_capabilities


def rows(table):
    with (_paths.ROOT / 'research/s0/c' / (table + '.csv')).open(encoding='utf-8') as source:
        return list(csv.DictReader(source))


def special_resources():
    values = {int(r['idx']) for r in rows('npc') if r['type'] in {'5','7','8','9','10','11'}}
    values.update({64,65,128,1697,1147,1197,1582,1583,1800,1128,742,981,531})
    for first, last in ((229,233),(290,294),(351,354),(543,556),(726,730),
                        (849,852),(858,861),(1621,1623)):
        values.update(range(first, last+1))
    return values


class SpecialEntry(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_gameplay.GameplaySession.asyncSetUp(self)
        self.b.world['map'] = '057'
        self.b.reset_shop_entry()

    async def asyncTearDown(self):
        await test_gameplay.GameplaySession.asyncTearDown(self)

    async def test_stone_journal_never_enables_an_npc_or_shop(self):
        # Read-only task sheets grant no permissions, even at the recorded site.
        for rid in range(1129,1137):
            self.assertNotIn(str(rid),capabilities())
            self.assertNotIn(str(rid),shop_capabilities())
            self.b.world['map']=str(103+rid-1129)
            self.b.world['entities']['5:3']=dict(kind=5,id=3,key='5:3',cell=[124,123],
                                                resource=rid,entry_generation=9)
            obj=dict(epoch=1,request_id='stone-'+str(rid),npc_key='5:3',expected_resource=rid)
            with self.assertRaisesRegex(ValueError,'NPC服务'):
                await self.b.api_post('/api/npc/open',obj)
            with self.assertRaisesRegex(ValueError,'商店尚未'):
                await self.b.api_post('/api/shop/open',obj)
        self.assertEqual(self.sent,[])
        self.assertIsNone(self.b.dialog_session.pending)

    async def test_special_services_cannot_inherit_ordinary_permissions(self):
        inventory = deepcopy(self.b.world['inventory'])
        restricted = special_resources()
        restricted.update({225,721,722,723,724,725,741})
        self.assertEqual(len(restricted), 87)
        shops = shop_capabilities()
        self.assertEqual(restricted.intersection(map(int, capabilities())), {229,230,231,232,233,290,291,292,293,294})
        self.assertEqual(set(SPECIAL_READS), {229,230,231,232,233,290,291,292,293,294})
        for rid in range(230,234):
            self.assertEqual(capabilities()[str(rid)], dict(open=True,choices=[]))
        self.assertEqual(capabilities()['229'], dict(open=True,choices=[]))
        for rid in range(290,295):
            self.assertEqual(capabilities()[str(rid)], dict(open=True,choices=[2,3,4]))
        self.assertFalse(restricted.intersection(map(int, shops)))
        for shop in shops.values():
            self.assertFalse({80, 386}.intersection(map(int, shop['purchase_profiles'])))
        for resource in sorted(restricted):
            with self.subTest(resource=resource):
                self.b.world['entities']['5:3'] = dict(kind=5, id=3, key='5:3', cell=[11,11], resource=resource)
                obj = dict(epoch=1, request_id='service-'+str(resource),
                           npc_key='5:3', expected_resource=resource)
                with self.assertRaisesRegex(ValueError, '重新选择' if resource in SPECIAL_READS else 'NPC服务'):
                    await self.b.api_post('/api/npc/open', obj)
                with self.assertRaisesRegex(ValueError, '商店尚未'):
                    await self.b.api_post('/api/shop/open', obj)
        self.assertEqual(self.sent, [])
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertIsNone(self.b.shop_session.pending)
        self.assertEqual(inventory, self.b.world['inventory'])

    def test_pk_zones_and_travel_are_disjoint(self):
        pk = {int(r['idx']) for r in rows('zone') if r['PkZoneFlag']=='1'}
        self.assertEqual(pk, {70,71,101,102,171,172,174,175,176})
        for r in rows('gates'):
            self.assertFalse({int(r['origin']), int(r['destination'])} & pk)
        for d in DIRECTIONS:
            self.assertFalse({int(d.source), int(d.destination)} & pk)

    def test_ordinary_attacks_never_encode_player_targets(self):
        for actor in range(4):
            for target in range(1024):
                body = attack_request(target, actor)
                encoded = int.from_bytes(body[1:3], 'little')
                self.assertEqual((encoded >> 13, (encoded >> 10) & 7, encoded & 1023), (actor, 4, target))
