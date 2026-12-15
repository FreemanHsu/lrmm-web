"""Check the idle gateway exit that published its first empty revival snapshot after offline."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

import sys
from unittest.mock import patch
import _paths
with patch.object(sys,'path',[str(_paths.ROOT/'tests/browser'),*sys.path]):
    from multiplayer_session import offline_tail


class IdleExit(unittest.TestCase):
    def test_only_initial_empty_view(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'events.ndjson'

            def read(events):
                path.write_text(''.join(json.dumps(e)+'\n' for e in events))
                return offline_tail(path)

            prior = dict(type='phase',epoch=73,phase='offline')
            self.assertEqual(read([prior]),prior)
            events = [prior]
            for i,kind in enumerate(('storage_session','shop_session','pet_revive_service','pet_synthesis_service'),1):
                events.append(dict(type=kind,id=i,epoch=74,bridge_ms=i,state=dict(pending=None,uncertain=True),result=None))
            events[1]['state'].update(session_id=None,generation=0,npc_key=None,resource=None,
                                      state=None,quote=None,closed=True)
            events[2]['state'].update(catalog=None)
            events[3]['state'].update(service=None,quotes=[],bulk_quote=None)
            events[4]['state'].update(service=None,result=None,revision=1,candidate=None)
            events.append(dict(type='phase',id=5,epoch=74,bridge_ms=5,retry=0,phase='offline'))
            events.append(dict(type='hero_revival',id=6,epoch=74,bridge_ms=6,
                               state=dict(eligible=False,death_revision=0,operation=None)))
            self.assertEqual(read(events),events[-2])
            for seq in ([],events[1:],events+[events[-1]],events[:-2]+events[-1:]):
                with self.assertRaises(RuntimeError):
                    read(seq)
            for i,k,v in [(0,'phase','online'),(1,'epoch',73),(2,'id',1),(3,'type','protocol'),
                          (4,'result',{}),(5,'retry',1),(5,'phase','online'),(6,'bridge_ms',4),
                          (6,'id',7),(6,'epoch',75),(6,'type','inventory_delta'),(6,'pending',False)]:
                seq = deepcopy(events)
                seq[i][k] = v
                with self.assertRaises(RuntimeError):
                    read(seq)
            for i,k,v in [(1,'pending',{}),(1,'generation',False),(2,'unknown',None),
                          (2,'catalog',{}),(3,'service',1),(4,'candidate',0),
                          (6,'eligible',True),(6,'death_revision',False),(6,'death_revision',1),
                          (6,'operation',{'status':'unconfirmed'})]:
                seq = deepcopy(events)
                seq[i]['state'][k] = v
                with self.assertRaises(RuntimeError):
                    read(seq)


if __name__=='__main__':
    unittest.main()
