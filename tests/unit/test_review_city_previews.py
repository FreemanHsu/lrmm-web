"""Independent city receipt and local-only preview checks, without private data."""
from copy import deepcopy
import unittest

import _paths
from review_city_previews import check_quotes, check_previews, Mismatch


class CityPreviews(unittest.TestCase):
    def test_no_selection_reuse_late_packet_missing_cancel_or_implicit_confirm(self):
        rows = [dict(choice=i,epoch=1819,start=123,end=123,checked=True,closed=True,focus=True)
                for i in range(2,6)]
        check_previews(rows)
        for k,v in (('choice',6),('choice',7),('choice',2),('start',122),('end',124),
                    ('epoch',1821),('closed',False),('checked',False),('focus',False)):
            with self.subTest(field=k,value=v), self.assertRaises(Mismatch):
                check_previews([*rows[:2],dict(rows[2],**{k:v}),rows[3]])
        with self.assertRaises(Mismatch):
            check_previews(rows[1:])

    def test_historical_receipt_and_each_menu_direction_bound(self):
        old = dict(epoch=1785,resource=233,status='confirmed',after_gold=107905178,request_id='older')
        ring = dict(slot=8,item=170,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        offers = [dict(epoch=1819,entry_generation=4,npc_key='5:3',resource=229,revision=12,
                       gold=107905178,price=500,ring_slot=8,ring=ring,choice=i,destination=z,
                       layer=253,speaker_generation=82,menu_id='first')
                  for i,z in enumerate(('060','063','059','067'),2)]
        event = dict(epoch=1819,fare_candidate=offers[3],fare_alternatives=offers[:3],
                     fare_operation=deepcopy(old))
        def verify(data):
            check_quotes(data,old,3,82,'first',12)
        verify(event)
        for field,value in (('epoch',1819),('request_id','later'),('resource',229),('status','pending')):
            with self.subTest(field=field), self.assertRaises(Mismatch):
                verify(dict(event,fare_operation=dict(old,**{field:value})))
        for n in range(4):
            for k,v in (('price',0),('gold',107904678),('choice',6),('layer',101),
                        ('destination','070'),('npc_key','5:4'),('speaker_generation',83),
                        ('revision',12.0),('ring',dict(ring,duration=1)),('menu_id','other')):
                changed = deepcopy(event)
                row = changed['fare_candidate'] if n==3 else changed['fare_alternatives'][n]
                row[k] = v
                with self.subTest(n=n,key=k), self.assertRaises(Mismatch):
                    verify(changed)
        for alternatives in (offers[:2],offers[::-1],offers[2::-1]):
            with self.assertRaises(Mismatch):
                verify(dict(event,fare_alternatives=alternatives))
