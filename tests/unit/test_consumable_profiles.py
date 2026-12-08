"""Synthetic T683 static-profile boundaries; no server or real consumption."""
import _paths
import copy
import unittest
from consumable_profiles import (consumable_profile, consumable_profiles,
                                 ordinary_consumable, consumption_state)


def item(number=3705, count=2):
    return dict(slot=3, item=number, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


class ConsumableProfileTests(unittest.TestCase):
    def test_family_stat_amount_and_source_provenance(self):
        expected = {3704:(10,65535), 3705:(11,65535), 8101:(10,350),
                    8127:(10,600), 8143:(10,1000), 8144:(11,1000),
                    8205:(10,600), 8344:(10,50000), 8345:(11,50000), 9391:(10,5000)}
        profiles = [p for p in consumable_profiles() if p['profile_id']=='ordinary-character-stat-zero-delay-v1']
        self.assertEqual({p['item']:(p['stat_index'],p['amount']) for p in profiles}, expected)
        for p in profiles:
            with self.subTest(item=p['item']):
                self.assertEqual(p['target'],3)
                self.assertEqual(p['quantity'],1)
                self.assertEqual(p['client_delay_ms'],0)
                self.assertEqual(p['effect']['effective_sub_type'],p['stat_index'])
                self.assertEqual(p['configuration']['restrict_type'] & 144,0)
                self.assertEqual(p['evidence']['current_server_row_verified'],p['item']==3704)
                self.assertEqual(p['evidence']['live_use_verified'],p['item']==3704)

    def test_profile_and_catalog_are_isolated(self):
        p = consumable_profile(3705)
        p['configuration']['type']=10
        p['effect']['effective_value']=1
        consumable_profiles().clear()
        self.assertEqual(consumable_profile(3705)['configuration']['type'],2)
        self.assertEqual(consumable_profile(3705)['amount'],65535)

    def test_unknown_timed_pet_items_not_inferred(self):
        for value in (None,True,3705.0,'3705',{},[],77,8939,8940,8326,0):
            with self.subTest(value=value):
                self.assertIsNone(consumable_profile(value))

    def test_reviewed_delayed_family_is_explicitly_enabled(self):
        self.assertEqual(consumable_profile(167)['client_delay_ms'],357)
        self.assertEqual(consumable_profile(167)['stat'],'mp')
        self.assertTrue(consumable_profile(167)['evidence']['current_server_row_verified'])

    def test_source_record_exact_integer_schema(self):
        base=item()
        invalid=[None, [], {}, dict(base,extra=0)]
        for key in base:
            invalid.append({k:v for k,v in base.items() if k!=key})
            invalid.extend(dict(base,**{key:value}) for value in (True,float(base[key]),str(base[key]),None))
        invalid.extend(dict(base,**{key:1}) for key in ('duration','option','option_level','synergy','synergy_level'))
        invalid.extend(dict(base,count=n) for n in (0,-1,1000))
        for record in invalid:
            with self.subTest(record=record):self.assertIsNone(ordinary_consumable(record,3))
        for slot in (True,3.0,'3',-1,80):self.assertIsNone(ordinary_consumable(base,slot))
        for profile in consumable_profiles():
            for count in (1,999):
                self.assertEqual(ordinary_consumable(item(profile['item'],count),3),profile)

    def test_preview_uses_unsigned_saturation_then_maximum(self):
        for number,before,maximum,after in ((3705,0,300,300),(3705,300,300,300),
                 (8345,1,65535,50001),(8144,65000,65535,65535),(8101,2,1000,352)):
            player=dict(hp=2,max_hp=1000,mp=before,max_mp=maximum)
            if number==8101:player.update(hp=before,max_hp=maximum)
            original=copy.deepcopy(player)
            self.assertEqual(consumption_state(consumable_profile(number),player),
                             dict(before=before,maximum=maximum,expected_after=after))
            self.assertEqual(player,original)

    def test_dead_or_incomplete_character_state_denied(self):
        player=dict(hp=5,max_hp=10,mp=0,max_mp=20)
        for patch in ({'hp':0},{'hp':None},{'hp':True},{'max_hp':4},{'max_hp':65536},
                      {'mp':None},{'mp':-1},{'mp':21},{'max_mp':False},{'max_mp':65536}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                consumption_state(consumable_profile(3705),dict(player,**patch))
        with self.assertRaises(ValueError):
            consumption_state(dict(consumable_profile(3705),amount=3),player)
        self.assertEqual(consumption_state(consumable_profile(3705),dict(player,max_mp=0))['expected_after'],0)


if __name__=='__main__':unittest.main()
