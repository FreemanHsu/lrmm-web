"""Public offer checks. Synthetic catalogs never invoke real commerce."""
import struct
import sys
import unittest

import _paths
sys.path.insert(0,str(_paths.ROOT/'tests/unit'))
from test_shop_travel_ring import Shop
from shop_session import shop_capabilities
from review_market_offers import OFFERS, check_offers, offers


def rows():
    result = [dict(slot=i,kind=2,resource=5904,base_price=550) for i in range(66)]
    for item,(slot,_,price) in OFFERS.items():
        result[slot].update(resource=item,base_price=price)
    return result


class MarketCatalog(unittest.IsolatedAsyncioTestCase):
    def test_static_rows_and_replay_mismatches(self):
        offers()
        check_offers(rows())
        for pos, patch in [(19,dict(kind=1)),(20,dict(resource=80)),(19,dict(base_price=200)),
                           (0,dict(resource=386)),(20,dict(slot=21)),(21,dict(base_price=0))]:
            items = rows()
            items[pos].update(patch)
            with self.subTest(pos=pos,patch=patch), self.assertRaises(ValueError):
                check_offers(items)

    async def test_both_unavailable_even_with_active_potion_quest(self):
        caps = shop_capabilities()['57']['purchase_profiles']
        self.assertIn('8019',caps)
        self.assertFalse({'80','386'} & set(caps))
        h=Shop()
        self.addCleanup(h.cleanup)
        h.world['entities']['5:7']['resource']=57
        h.world.update(quests={'169':1},quests_snapshot_complete=True)
        h.world['player']['gold']=800000
        await h.open(expected_resource=57)
        h.observe_shop_catalog(bytes([0x9c,7,0,100,66])+b''.join(
            struct.pack('<BII',i['kind'],i['resource'],i['base_price']) for i in rows()),100)
        count=0
        for item in (80,386):
            pos,_,price=OFFERS[item]
            for slot,profile in ((pos,item),(pos,8019),(21,item)):
                count+=1
                req=h.request('market'+str(count),expected_resource=57,slot=slot,revision=1,
                              expected=dict(kind=2,resource=item,quantity=1,tax_ratio=100,total=price,
                                            base_price=price,profile_id=f'ordinary-{profile}-v1'))
                reason='商品或价格已经变化' if slot==21 else '生成规则尚未核验'
                with self.subTest(item=item,slot=slot,profile=profile), self.assertRaisesRegex(ValueError,reason):
                    await h.buy_ordinary_shop_item(req)
                self.assertEqual(len(h.client.sent),1)
        self.assertEqual(h.world['player']['gold'],800000)
        self.assertEqual(len(h.world['inventory']['pocket']),1)
