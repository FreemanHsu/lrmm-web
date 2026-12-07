import _paths
import json
import unittest
from types import SimpleNamespace
from entry import map_entry
from skill_effect_session import SkillEffectSession


class Harness(SkillEffectSession):
    def __init__(self, rows=()):
        self.epoch=1;self.client=SimpleNamespace(zone=object())
        self.world={'player':{'entity_id':7,'effects':list(rows)}}
        self.events=[];self.init_skill_effects();self.reset_skill_effect_entry()
    def emit(self,kind,**data):self.events.append((kind,data))


class SkillEffectSessionTests(unittest.TestCase):
    def test_actual_entry_tail_empty_and_nonempty_complete(self):
        packets=json.loads((_paths.ROOT/'tests/fixtures/entry-packets.json').read_text())
        body=next(bytes.fromhex(p['data']) for p in packets if bytes.fromhex(p['data'])[0]==0x66)
        self.assertEqual(map_entry(body,0)['player']['effects'],[])
        self.assertEqual(map_entry(body[:-1]+bytes([2,1,1,6,2]),0)['player']['effects'],
                         [{'kind':1,'slot':1},{'kind':6,'slot':2}])
        for bad in (body[:-1],body[:-1]+bytes([1,1]),body[:-1]+bytes([17])+bytes(34)):
            with self.assertRaises(ValueError):map_entry(bad,0)

    def test_delta_begin_end_and_disconnect_invalidation(self):
        h=Harness();self.assertTrue(h.world['skill_effects']['complete'])
        event=h.observe_skill_effect_state(bytes([0x45,3,7,0,0,1,1,1]))
        self.assertEqual(event['action'],0)
        self.assertEqual(h.world['skill_effects']['effects'],[{'skill':1,'effect':1}])
        h.observe_skill_effect_state(bytes([0x45,3,7,0,1,1,6,1]))
        self.assertEqual(h.world['skill_effects']['effects'],[])
        h.invalidate_skill_effects();self.assertFalse(h.world['skill_effects']['complete'])
        h.observe_skill_effect_state(bytes([0x45,3,7,0,0,1,1,1]))
        self.assertFalse(h.world['skill_effects']['complete'])
        self.assertEqual(h.events[-1][0],'skill_effects_ignored')

    def test_snapshot_is_not_delta_ack_and_replaces_previous_effects(self):
        h=Harness([{'kind':1,'slot':1}]);self.assertEqual(h.events,[])
        h.invalidate_skill_effects();h.epoch=2
        h.world={'player':{'entity_id':7,'effects':[]}};h.reset_skill_effect_entry()
        self.assertEqual(h.world['skill_effects']['effects'],[])
        self.assertTrue(h.world['skill_effects']['complete'])
        self.assertEqual(h.events,[])

    def test_partial_world_can_always_invalidate_without_inventing_owner(self):
        h=Harness();h.world={'player':{}}
        h.invalidate_skill_effects()
        self.assertIsNone(h.world['skill_effects'])

    def test_foreign_owner_old_context_and_unknown_action(self):
        for change in ('epoch','zone','world'):
            h=Harness()
            if change=='epoch':h.epoch=2
            elif change=='zone':h.client.zone=object()
            else:h.world={'player':{'entity_id':7,'effects':[]}}
            self.assertIsNone(h.observe_skill_effect_state(bytes([0x45,3,7,0,0,1,1,1])))
        h=Harness();self.assertIsNone(h.observe_skill_effect_state(bytes([0x45,3,8,0,0,1,1,1])))
        with self.assertRaises(ValueError):h.observe_skill_effect_state(bytes([0x45,3,7,0,2,0]))
        self.assertFalse(h.world['skill_effects']['complete'])


if __name__=='__main__':unittest.main()
