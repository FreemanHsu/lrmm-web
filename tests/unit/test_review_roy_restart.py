"""Small offline counterexamples. No runtime or user data required."""
import _paths
from copy import deepcopy
import unittest

from review_client_saves import Mismatch
from review_roy_restart import REPLIES, verify_receipts, verify_processes


class RoyRestart(unittest.TestCase):
    def test_history_needs_one_complete_receipt_and_the_same_request(self):
        observed = dict(quest=dict(quest=143,state=1),consumed=[],item=None,experience=None,
                        dialog=dict(npc=12,text_encoding_valid=True,text=REPLIES[143,'accept']))
        op = dict(kind='quest_action',epoch=201,write_started=True,action='accept',quest=143,
                  status='confirmed',revision=3,request_id='test',observed=observed,npc=12)
        pending = dict(op,status='pending',observed=None)
        progress = [dict(pending,write_started=False), pending, dict(pending,observed=dict(observed,dialog=None)),
                    op, dict(op,prior_session=True)]
        events = [dict(epoch=204 if n==58 else 201,id=n,state=dict(operation=deepcopy(value)))
                  for n,value in zip((286,290,292,297,58),progress)]
        verify_receipts(events,op)
        for i,patch in [(0,dict(write_started=True)),(2,dict(observed=observed)),(3,dict(status='pending')),
                        (4,dict(prior_session=1)),(4,dict(request_id='new'))]:
            changed = deepcopy(events)
            changed[i]['state']['operation'].update(patch)
            with self.assertRaises(Mismatch):
                verify_receipts(changed,op)
        for chain in (events[1:],events[:-1],events+[events[-1]]):
            with self.assertRaises(Mismatch):
                verify_receipts(chain,op)

    def test_restart_cannot_reuse_the_process_or_send_again(self):
        def session(base, pid):
            extra = ['move']*14+['npc/open','npc/select','npc/select','quests/action','npc/close'] if base==200 else []
            paths = ['login','characters/select',*extra,'logout']
            rows = [dict(kind='start',mono=base,epoch=base,pid=pid,entry_script='gateway/standalone.py',
                         entry_sha='x',web={},gateway={})]
            for path in paths:
                rows.extend(dict(kind=k,path='api/'+path,mono=base+1,status=200) for k in ('request','response'))
            if extra:
                rows.extend(dict(kind='menu',step=s,revision=i) for i,s in enumerate([1,2,12],1))
                rows.extend([dict(kind='audit',tag='cancel',mono=base+.9),dict(kind='audit',tag='receipt',mono=base+1.1)])
            for tag in (['initial','first','refreshbook'] if extra else ['final']):
                rows.append(dict(kind='book',tag=tag,entries=3 if tag=='initial' else 4,
                                 routes=2 if tag=='initial' else 3,prior=not extra))
            rows.append(dict(kind='released',mono=base+2,epoch=base+2))
            return [dict(r,seat='D') for r in rows]
        a,b = session(200,1),session(203,2)
        verify_processes(a,b)
        for invalid in (session(203,1),[dict(b[0],web={'x':'y'}),*b[1:]],
                        b+[dict(kind='request',seat='D',path='api/quests/action')]):
            with self.assertRaises(Mismatch):
                verify_processes(a,invalid)
