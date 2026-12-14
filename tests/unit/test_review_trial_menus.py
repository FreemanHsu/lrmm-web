"""Trial menu lifetimes. All request IDs and messages are synthetic."""
from copy import deepcopy
import unittest

import _paths
import review_trial_menus as review


def dialog_events():
    out=[]
    for n in (0,1,0,2,0,3):
        index=len(out)+1
        p=dict(request_id=f'q{index}',npc=4,resource=291,choice=n+1,status='pending',
               requested_revision=index-2 if n else None)
        out.append(dict(result=p,state=dict(dialog=None,pending=dict(p,closed=False),uncertain=False)))
        d=dict(request_id=p['request_id'],npc=4,resource=291,revision=index-1 if n else index,
               text='fixture',text_encoding_valid=True,items=[],
               options=[dict(id=i,text=f'test{i}',text_encoding_valid=True) for i in review.OPTIONS[n]])
        if not n:
            d['speaker_generation']=7
        out.append(dict(result=dict(p,status='received'),state=dict(dialog=d,pending=None,uncertain=False)))
        if n:
            out.append(dict(result=None,state=dict(dialog=None,pending=None,uncertain=False)))
    return out


class MenuChecks(unittest.TestCase):
    def setUp(self):
        self.events=dialog_events()
        self.pages=[deepcopy(review.content(self.events[i]['state']['dialog'],n))
                    for n,i in enumerate((1,3,8,13))]

    def verify(self,events,seen=None):
        review.check_pages(events,self.pages,291,4,7,set() if seen is None else seen)

    def test_three_different_categories_and_closed_dialog(self):
        seen=set()
        self.verify(self.events,seen)
        self.assertEqual(len(seen),6)
        with self.assertRaises(review.Mismatch):
            self.verify(self.events,seen)

    def test_changed_or_stale_reply_and_wrong_choice_stop_review(self):
        for path,value in [
            ((1,'state','dialog','speaker_generation'),8),
            ((1,'state','dialog','npc'),5),
            ((2,'result','requested_revision'),42),
            ((2,'result','choice'),12),
            ((2,'state','pending','closed'),True),
            ((3,'result','request_id'),'q1'),
            ((3,'state','dialog','resource'),294),
            ((3,'state','dialog','revision'),10),
            ((3,'state','dialog','text_encoding_valid'),False),
            ((3,'state','dialog','options',0,'text'),'different'),
            ((8,'state','dialog','options',2,'id'),29),
            ((13,'state','dialog','items'),['extra']),
            ((14,'state','uncertain'),True)
        ]:
            events=deepcopy(self.events)
            node=events
            for key in path[:-1]:
                node=node[key]
            node[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(review.Mismatch):
                self.verify(events)
        for events in (self.events[:-1], self.events+self.events[-2:],
                       self.events[:5]+self.events[:5]+self.events[10:]):
            with self.assertRaises(review.Mismatch):
                self.verify(events)

    def test_map_location_instance_and_range(self):
        speaker=dict(kind=5,resource=291,id=4,key='5:4',cell=[126,123],entry_generation=7)
        state=dict(phase='online',pending=None,world=dict(map='059',entities={'5:4':speaker}),
                   latest=[dict(slot=0,target=[122,127])])
        def anchor(s):
            return review.anchor(s,291,('059',126,123))
        self.assertEqual(anchor(state),(4,7))
        for key,value in [('map','060'),('target',[121,127]),('cell',[127,123]),('key','5:5')]:
            changed=deepcopy(state)
            if key=='map':
                changed['world'][key]=value
            elif key=='target':
                changed['latest'][0][key]=value
            else:
                changed['world']['entities']['5:4'][key]=value
            with self.subTest(key=key),self.assertRaises(review.Mismatch):
                anchor(changed)
