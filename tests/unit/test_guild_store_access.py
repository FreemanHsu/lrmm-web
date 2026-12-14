"""Synthetic permission and privacy checks for the three-seat read audit."""
import _paths
import unittest

from review_client_saves import Mismatch
from review_guild_store_access import permission, probes


def sample(owner):
    rows = []
    for i,tag in enumerate(('read','refresh','final')):
        if tag=='final':
            rows.append(dict(kind='role',tag='saved',mono=19))
        rows.append(dict(kind='role',tag=tag,mono=10*i))
        for offset,key in enumerate(('catalog','vault'),1):
            projected = owner and key=='vault'
            rows.append(dict(kind='probe',tag=key,mono=10*i+offset,
                             snapshot=projected,visible=False,events=(50,50,100)[i],
                             stream_matches=(2,2,3)[i] if projected else 0))
    rows.append(dict(kind='released',mono=30))
    return rows


class AccessEvidence(unittest.TestCase):
    def test_removed_and_departed_have_no_action_or_summary(self):
        row = dict(tag='read',overflow=False,stock=False,visible=2,former=True,memberMeta=False,
                   listed=False,matching=False,ownLeader=False,hasView=False,count=0,leaders=0,
                   controls=0,empty=False,released=False,counts=None,status=None,denied=True,header=False)
        permission(row,False,2)
        for key,value in dict(header=True,denied=False,controls=1,memberMeta=True,visible=1,
                              counts=[0,0],status='closed',hasView=True,stock=True).items():
            with self.subTest(key=key),self.assertRaises(Mismatch):
                permission({**row,key:value},False,2)

    def test_owner_refresh_cannot_reopen(self):
        row = dict(tag='refresh',overflow=False,stock=False,visible=2,former=False,memberMeta=True,
                   listed=True,matching=True,ownLeader=True,hasView=True,count=3,leaders=1,
                   controls=0,empty=True,released=True,counts=[0,0],status='closed',denied=False,header=True)
        permission(row,True,2)
        for key,value in dict(controls=1,counts=None,leaders=2,count=2,released=False,empty=False).items():
            with self.subTest(key=key),self.assertRaises(Mismatch):
                permission({**row,key:value},True,2)

    def test_streams_include_owner_positive_control_and_no_private_rows(self):
        for owner in (True,False):
            probes(sample(owner),owner)
            for index,key,value in [(1,'stream_matches',1),(4,'snapshot',True),(8,'visible',True),
                                    (2,'stream_matches',0 if owner else 2),(5,'snapshot',not owner)]:
                rows = sample(owner)
                rows[index][key] = value
                with self.subTest(owner=owner,index=index),self.assertRaises(Mismatch):
                    probes(rows,owner)

    def test_empty_out_of_order_and_reused_samples_are_rejected(self):
        for index,key,value in [(1,'events',0),(1,'mono',-1),(2,'mono',10),(5,'mono',20),
                                (9,'mono',30),(9,'events',50)]:
            rows = sample(False)
            rows[index][key] = value
            with self.subTest(index=index),self.assertRaises(Mismatch):
                probes(rows,False)
        rows = sample(False)
        rows[8]['events'] = rows[9]['events'] = 50
        with self.assertRaises(Mismatch):
            probes(rows,False)
