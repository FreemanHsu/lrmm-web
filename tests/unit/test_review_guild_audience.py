"""Test the evidence checks without requiring a live session or account material."""
import unittest
import _paths
from review_guild_audience import Mismatch, SIZES, permissions, screen_checks, traffic


class ReviewAudience(unittest.TestCase):
    def test_unavailable_to_both_former_members(self):
        row=dict(tag='local',former=True,memberMeta=False,listed=False,canList=False,journals=True,
                 messages=0,overflow=False,other=0,controls=0,offlineRows=0,rendered=0,count=0,
                 online=0,onlineRows=0,leaders=0,matching=False,ownLeader=False,channel=False,
                 composer=False,send=False,draft=False,typed=False,enabled=False,revision=None)
        for seat in ('D','E'):
            permissions(row,seat,0)
            for key in ('channel','messages','controls','revision','typed','rendered','canList','other'):
                with self.subTest(key=key),self.assertRaises(Mismatch):
                    permissions(dict(row,**{key:1}),seat,0)

    def test_draft_clearing_requires_the_rendered_controls(self):
        row=dict(tag='redraft',former=False,memberMeta=True,listed=True,canList=False,journals=True,
                 messages=0,overflow=False,other=0,controls=3,offlineRows=2,rendered=3,count=3,
                 online=1,onlineRows=1,leaders=1,matching=True,ownLeader=True,channel=True,
                 composer=True,send=True,draft=True,typed=True,enabled=True,revision=10)
        permissions(row,'A',2)
        for change in (dict(tag='refresh'),dict(enabled=False),dict(matching=False),dict(leaders=2),
                       dict(channel=False),dict(offlineRows=1),dict(controls=2),dict(ownLeader=False)):
            with self.assertRaises(Mismatch):
                permissions(dict(row,**change),'A',2)
        permissions(dict(row,tag='refresh',enabled=False,draft=False,typed=False),'A',2)

    def test_hit_checks_must_be_inside_the_original_draft_window(self):
        checks=[dict(seat='A',epoch=9,width=w,height=h,mono=t,draft=True,hit=True)
                for t,(w,h) in enumerate(SIZES,1)]
        screen_checks(checks,9,0,5)
        for bad in (dict(seat='D'),dict(hit=False),dict(draft=False),dict(mono=6),
                    dict(width=1024),dict(epoch=10)):
            with self.assertRaises(Mismatch):
                screen_checks([dict(checks[0],**bad),*checks[1:]],9,0,5)

    def test_channel_send_cannot_be_counted_as_only_a_list_refresh(self):
        traffic(dict(packet_counts={}),0)
        counts={'zone:send:200':2,'zone:receive:200':2}
        traffic(dict(packet_counts=counts),2)
        for key in counts:
            with self.assertRaises(Mismatch):
                traffic(dict(packet_counts={**counts,key:3}),2)
