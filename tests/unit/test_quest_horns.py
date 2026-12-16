"""Synthetic evidence for the journal. Never load private game data."""
import _paths
import unittest

from review_client_saves import Mismatch
from review_quest_horns import pickup


def pair():
    d = dict(id=2,kind=0,item=4432,count=1,cell=[4,9],generation=8)
    row = dict(slot=13,item=4432,count=4)
    op = dict(request_id='a',kind='pickup_item',slot=13,status='confirmed',own_pickup_observed=True,
              drop=d.copy(),item_observed=row.copy(),recovery_required=False)
    before = dict(epoch=3,entry_generation=5,packet_counts={},world=dict(
        drops={'2':d},inventory=dict(pocket={'13':dict(row,count=3)})))
    after = dict(epoch=3,entry_generation=5,packet_counts={'zone:send:129':1,
        'zone:receive:133':1,'zone:receive:135':1},world=dict(drops={},inventory_operation=op,
        inventory=dict(pocket={'13':row})))
    return before,after


class HornReceipts(unittest.TestCase):
    def test_confirmed(self):
        self.assertEqual(pickup(*pair(),4),'a')

    def test_ground_disappearance_or_other_player_not_enough(self):
        for changes in [dict(own_pickup_observed=False),dict(status='pending'),
                        dict(recovery_required=True),dict(slot=12),dict(item_observed=None)]:
            a,b = pair()
            b['world']['inventory_operation'].update(changes)
            with self.subTest(changes=changes),self.assertRaises(Mismatch):
                pickup(a,b,4)

    def test_id_reused_or_world_replaced(self):
        for changes in [dict(generation=7),dict(id=1),dict(cell=[4,8]),dict(item=4431),dict(kind=1)]:
            a,b = pair()
            b['world']['inventory_operation']['drop'].update(changes)
            with self.subTest(changes=changes),self.assertRaises(Mismatch):
                pickup(a,b,4)
        for changes in [dict(epoch=4),dict(entry_generation=6)]:
            a,b = pair()
            with self.assertRaises(Mismatch):
                pickup(a,{**b,**changes},4)

    def test_missing_or_repeated_packet(self):
        for key in ('zone:send:129','zone:receive:133','zone:receive:135'):
            for count in (0,2):
                a,b = pair()
                b['packet_counts'][key] = count
                with self.subTest(key=key,count=count),self.assertRaises(Mismatch):
                    pickup(a,b,4)

    def test_wrong_stack_totals_or_lingering_drop(self):
        for count in (3,5):
            a,b = pair()
            b['world']['inventory']['pocket']['13']['count'] = count
            with self.assertRaises(Mismatch):
                pickup(a,b,4)
        a,b = pair()
        b['world']['drops'] = a['world']['drops']
        with self.assertRaises(Mismatch):
            pickup(a,b,4)
