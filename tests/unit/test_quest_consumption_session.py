"""Synthetic adapter integration; no server, account, browser or SQL actions."""
import _paths
from copy import deepcopy
from unittest.mock import patch
import unittest
from test_quest_action_session import Host, dialog
from test_quest_consumption import expected, receipts, apply, update, SAMPLES
from npc import npc_dialog
from quest_state import parse_quest_snapshot,parse_quest_update
from quest_action_profile import menu_allowed
from skill_learning_session import SkillLearningSession

class TreeHost(Host):
    def __init__(self,action='accept'):
        super().__init__();self.world['map']='017';self.world['entities']['5:3']['resource']=251
        self.world['entities']['5:3']['cell']=[125,87]
        self.latest[0]=dict(cell=[124,87],target=[124,87])
        before=expected(action);self.world.update(quests=before['quests'],inventory=before['inventory'])
        self.world['player']['gold']=before['gold']
    def menu(self,action='accept',request_id='tree-read'):
        self.dialog_session.close();choice=2 if action=='accept' else 1
        pending,_=self.dialog_session.request(request_id,3,251)
        self.publish_dialog(pending)
        if choice==2:
            result=self.dialog_session.receive(npc_dialog(dialog(choices=(2,))),251);self.publish_dialog(result)
            pending,_=self.dialog_session.request(request_id+'-2',3,251,2,self.dialog_session.revision);self.publish_dialog(pending)
        result=self.dialog_session.receive(npc_dialog(dialog(choices=(101 if action=='accept' else 32,))),251)
        self.publish_dialog(result)
    def receive(self,body,*,notify=True,project=True):
        self.skill_rx_seq+=1
        if project and body[0]==0x42:
            row=parse_quest_update(body);self.world['quests'][str(row['quest'])]=row['state']
        elif project and body[0]==0x43:self.world['quests']=parse_quest_snapshot(body)
        elif project and body[0]==0x85:self.world['inventory']=apply(self.world['inventory'],body)
        elif body[0]==0xa7:
            result=self.dialog_session.receive(npc_dialog(body),251)
            if notify and result is not None:self.publish_dialog(result)
        self.observe_skill_learning(body,self.skill_rx_seq);self.check_skill_learning_continuity()

class ConsumptionSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.patches=[patch.object(SkillLearningSession,n) for n in ('init_shop_purchase','reset_shop_purchase_entry','invalidate_shop_purchase','check_shop_purchase_idle','observe_skill_learning_dialog','observe_skill_learning','check_skill_learning_continuity')]
        for p in self.patches:p.start()
        self.hosts=[]
    async def asyncTearDown(self):
        for h in self.hosts:
            for t in h.timers:t.close()
        for p in reversed(self.patches):p.stop()
    def host(self,action='accept'):
        h=TreeHost(action);h.menu(action);self.hosts.append(h);return h
    async def test_complete_both_actions_no_prediction_and_one_send(self):
        for action in ('accept','submit'):
            for order in ('normal','reverse'):
                h=self.host(action);body=h.envelope();before=deepcopy(h.world)
                self.assertEqual((await h.quest_action(body))['status'],'pending');self.assertEqual(h.world,before)
                self.assertEqual(h.client.sent,[bytes((0xa6,3,0,101 if action=='accept' else 32,0))])
                packets=receipts(action)
                if order=='reverse':packets=packets[::-1]
                for i,p in enumerate(packets):
                    h.receive(p);self.assertEqual(h.quest_action_view()['operation']['status'],'confirmed' if i==len(packets)-1 else 'pending')
                final=h.quest_action_view()['operation'];self.assertEqual(final['quest'],2)
                self.assertEqual(await h.quest_action(body),final);self.assertEqual(len(h.client.sent),1)
    async def test_missing_each_evidence_times_out_and_recovery_never_fills_old_ack(self):
        for omit in range(5):
            h=self.host();await h.quest_action(h.envelope())
            for i,p in enumerate(receipts()):
                if i!=omit:h.receive(p)
            self.assertEqual(h.quest_action_view()['operation']['status'],'pending')
            with patch('quest_action_session.REPLY_TIMEOUT',0):await h.timers.pop()
            self.assertEqual(h.client.zone.writer.transport.aborts,1)
            h.reenter();history=h.quest_action_view()['operation'];self.assertEqual(history['status'],'unconfirmed');self.assertTrue(history['prior_session'])
            h.receive(update(1));self.assertEqual(h.quest_action_view()['operation'],history)
    async def test_non_target_gold_pet_or_item_change_cannot_confirm(self):
        for change in (lambda h:h.world['player'].__setitem__('gold',1),lambda h:h.pets['0'].__setitem__('generation',9),lambda h:h.world['inventory']['pocket']['4'].__setitem__('count',7)):
            h=self.host();await h.quest_action(h.envelope());change(h);h.receive(receipts()[0])
            self.assertEqual(h.quest_action_view()['operation']['status'],'conflict');self.assertEqual(h.client.zone.writer.transport.aborts,1)
    async def test_server_missing_leaf_refusal_is_not_inventory_prediction(self):
        h=self.host('submit');del h.world['inventory']['pocket']['16'];h.menu('submit','fresh')
        await h.quest_action(h.envelope());h.receive(SAMPLES['refusal'])
        self.assertEqual(h.quest_action_view()['operation']['status'],'rejected');self.assertEqual(h.client.zone.writer.transport.aborts,0)
    async def test_unattributed_dialog_and_unprojected85_conflict(self):
        for attribution in (True,False):
            h=self.host();await h.quest_action(h.envelope())
            if attribution:h.receive(receipts()[1],notify=False)
            else:h.receive(receipts()[2],project=False)
            self.assertEqual(h.quest_action_view()['operation']['status'],'conflict');self.assertEqual(h.client.zone.writer.transport.aborts,1)
    async def test_current_menu_and_stage_guards(self):
        h=self.host();self.assertTrue(menu_allowed(251,h.world))
        for patcher in (lambda w:w['quests'].__setitem__('2',2),lambda w:w['quests'].__setitem__('1',1),lambda w:w.__setitem__('map','003'),lambda w:w.__setitem__('quests_snapshot_complete',False)):
            w=deepcopy(h.world);patcher(w);self.assertFalse(menu_allowed(251,w))
        for later in ('3','9','12'):
            self.assertFalse(menu_allowed(251,dict(h.world,quests={'1':2,later:1})))
            self.assertFalse(menu_allowed(251,dict(h.world,quests={'1':2,'2':1,later:2})))
        h.world['quests']['2']=2;self.assertIsNone(h.quest_action_view()['candidate'])
        with self.assertRaises(TypeError):h.envelope()
        self.assertEqual(h.client.sent,[])
    async def test_guard_rechecks_assets_before_write(self):
        h=self.host();obj=h.envelope()
        async def change():h.world['inventory']['pocket']['13']['count']=2
        h.client.before=change
        result=await h.quest_action(obj);self.assertEqual(result['status'],'unconfirmed');self.assertFalse(result['write_started']);self.assertEqual(h.client.sent,[])
    async def test_late_contradictory_log_seals_receipt_and_recovers(self):
        h=self.host('submit');await h.quest_action(h.envelope())
        for b in receipts('submit'):h.receive(b)
        op=h.quest_action_view()['operation'];h.receive(update(1));self.assertEqual(h.quest_action_view()['operation'],op);self.assertEqual(h.client.zone.writer.transport.aborts,1)

if __name__=='__main__':unittest.main()
