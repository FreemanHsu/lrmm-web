"""Synthetic counterexamples for the 10w privacy audit, without client data."""
import unittest

import _paths
from review_dispersed_sessions import Mismatch, visible, guild


def view():
    return dict(slot=2,rank=12,outsider=False,former=False,canList=True,memberMeta=True,
                status='available',channel=False,composer=False,send=False,controls=0,messages=0,
                typed=False,draft=False,warning=False,warnUI=False,listOffline=0,mode='member',
                roster=[['A',True,True],['B',False,True],['C',False,True]],
                count=3,rendered=3,listOnline=3)


class DispersedChecks(unittest.TestCase):
    def test_leader_and_stale_controls(self):
        state=view()
        guild(state,'A',True)
        for k,v in [('slot',0),('send',True),('messages',1),('channel',True),('rendered',2),
                    ('listOnline',1),('former',True),('rank',10),('warning',True)]:
            with self.subTest(k=k),self.assertRaises(Mismatch):
                guild(dict(state,**{k:v}),'A',True)
        state['roster'][1][1]=True
        with self.assertRaises(Mismatch):
            guild(state,'A',True)

    def test_unaffiliated_character_has_no_cached_roster(self):
        state=dict(view(),slot=1,rank=0,outsider=True,canList=False,memberMeta=False,
                   status=None,mode=None,count=0,listOnline=0,rendered=0,roster=[])
        guild(state,'Cf',False)
        for k,v in [('slot',0),('canList',True),('controls',1),('roster',view()['roster'])]:
            with self.subTest(k=k),self.assertRaises(Mismatch):
                guild(dict(state,**{k:v}),'Cf',False)

    def test_visibility_uses_characters_and_does_not_merge_groups(self):
        worlds={s:dict(player=dict(name=s),entities={k:dict(kind=3,name=k) for k in group if k!=s})
                for group in ('ABC','DE') for s in group}
        worlds['A']['entities']['pet']=dict(kind=2,name='E')
        visible(worlds)
        for name in ('A','B','D','outsider'):
            worlds['A']['entities']['C']['name']=name
            with self.subTest(name=name),self.assertRaises(Mismatch):
                visible(worlds)
