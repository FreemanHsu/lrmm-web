"""Restart the real bridge using synthetic transport and a private temporary runtime."""
import _paths
from copy import deepcopy
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import standalone
from quest_action_journal import QuestActionJournal, digest
import test_quest_guild as fixture


class QuestRestart(unittest.IsolatedAsyncioTestCase):
    base = fixture.GuildDispatchTests
    asyncSetUp = base.asyncSetUp
    asyncTearDown = base.asyncTearDown
    prepare = base.prepare
    receive = base.receive
    read = base.read
    operation = base.operation

    @property
    def path(self):
        return standalone.RUNTIME/'quest-action-journal.json'

    def restart(self, slot=0, rename=False):
        b = standalone.StandaloneBridge()
        self.assertGreaterEqual(b.epoch,self.b.epoch)
        b.epoch += 1
        b.advance_owned_epoch()
        b.world = deepcopy(self.b.world)
        b.client = SimpleNamespace(zone=object(),character=dict(self.b.client.character,slot=slot))
        if rename:
            b.client.character['name'] = b.world['player']['name'] = 'Another'
        b.entry_generation = 1
        b.reset_shop_purchase_entry()
        return b

    async def test_crash_immediately_after_guard_never_authorizes_a_retry(self):
        obj = await self.prepare()
        async def write(body,guard):
            self.assertFalse(self.path.exists())
            self.assertTrue(guard())
            self.assertFalse(guard())
            self.assertEqual(self.path.stat().st_mode & 0o777,0o600)
            row = QuestActionJournal(self.path).slots['0']
            self.assertEqual(row['result']['expected'],obj['expected'])
            self.assertEqual(row['result']['status'],'pending')
            self.assertIs(row['result']['write_started'], True)
            b = self.restart()
            saved = b.quest_action_view()
            self.assertIsNone(saved['candidate'])
            self.assertEqual(saved['operation'],dict(row['result'],prior_session=True,status='unconfirmed'))
            for path in ('/api/quests/action','/api/player-trade','/api/shop/buy','/api/storage/item'):
                with self.assertRaises(ValueError):
                    await b.api_post(path,dict(obj,epoch=b.epoch,request_id='fresh'))
            self.frames.append(body)
        self.b.client.send_guarded = write
        await self.b.api_post('/api/quests/action',obj)
        self.assertEqual(len(self.frames),1)

    async def test_partial_award_has_no_inferred_log_or_dialog(self):
        await self.b.api_post('/api/quests/action',await self.prepare())
        await self.receive(fixture.item())
        b = self.restart()
        # A complete-looking new snapshot cannot supplement the original reply.
        b.world['quests']['138'] = 2
        b.world['player']['experience'] = '166214'
        op = b.quest_action_view()['operation']
        self.assertEqual(op['status'],'unconfirmed')
        self.assertEqual(op['observed']['item']['item'],4417)
        for key in ('quest','dialog','experience'):
            self.assertIsNone(op['observed'][key])
        with self.assertRaises(ValueError):
            b.check_quest_recovery()
        self.b.set_phase('reconnecting')
        self.assertEqual(QuestActionJournal(self.path).slots['0']['result']['status'],'unconfirmed')
        self.assertEqual(len(self.frames),1)

    async def test_old_slot_is_private_and_different_occupant_cannot_overwrite_it(self):
        await self.b.api_post('/api/quests/action',await self.prepare())
        before = self.path.read_bytes()
        other = self.restart(slot=1,rename=True)
        self.assertIsNone(other.quest_action_view()['operation'])
        self.assertEqual(other.check_quest_recovery(),[])
        replacement = self.restart(rename=True)
        self.assertIsNone(replacement.quest_action_view()['operation'])
        with self.assertRaises(ValueError):
            replacement.check_quest_recovery()
        self.assertEqual(self.path.read_bytes(),before)

    async def test_selected_role_changes_before_world_replacement(self):
        obj = await self.prepare()
        await self.b.api_post('/api/quests/action',obj)
        before = self.path.read_bytes()
        for b in (self.restart(),self.b):
            self.assertIsNotNone(b.quest_action_view()['operation'])
            b.client.character['name'] = 'Another'
            self.assertEqual(b.quest_action_view(),dict(candidate=None,operation=None))
            with self.assertRaises(ValueError):
                await b.api_post('/api/quests/action',obj)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(len(self.frames),1)

    async def test_confirmed_restores_history_but_not_a_new_confirmation(self):
        obj = await self.prepare()
        await self.b.api_post('/api/quests/action',obj)
        for packet in fixture.awards(self.player_name):
            await self.receive(packet)
        b = self.restart()
        self.assertEqual(b.quest_action_view()['operation'],dict(self.operation(),prior_session=True))
        self.assertEqual(b.check_quest_recovery()[-1]['status'],'confirmed')
        with self.assertRaises(ValueError):
            b.quest_action_journal.check_request(obj['request_id'])
        self.assertEqual(len(self.frames),1)

    async def test_no_frame_if_reservation_fails(self):
        obj = await self.prepare()
        with patch.object(self.b.quest_action_journal.store,'write',side_effect=OSError):
            result = await self.b.api_post('/api/quests/action',obj)
        self.assertFalse(result['write_started'])
        self.assertFalse(self.path.exists())
        self.assertEqual(self.frames,[])

    async def test_storage_failure_after_write_cannot_publish_success(self):
        await self.b.api_post('/api/quests/action',await self.prepare())
        with patch.object(self.b.quest_action_journal.store,'write',side_effect=OSError):
            for packet in fixture.awards(self.player_name):
                await self.receive(packet)
        self.assertEqual(self.operation()['status'],'unconfirmed')
        self.assertIsNone(self.b.quest_action_pending)
        self.assertEqual(self.restart().quest_action_view()['operation']['status'],'unconfirmed')
        self.assertEqual(len(self.frames),1)

    async def test_bad_checksum_or_inconsistent_stage_never_loads_as_empty(self):
        await self.b.api_post('/api/quests/action',await self.prepare())
        data = json.loads(self.path.read_text())
        data['slots']['0']['result']['quest'] = 139
        data['slots']['0']['history'][-1]['quest'] = 139
        for rebuild in (False,True):
            if rebuild:
                data['checksum'] = digest(data['slots'])
            self.path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                QuestActionJournal(self.path)

    async def test_partial_cannot_be_relabelled_confirmed_without_reward(self):
        await self.b.api_post('/api/quests/action',await self.prepare())
        for packet in fixture.awards(self.player_name)[1:]:
            await self.receive(packet)
        data = json.loads(self.path.read_text())
        row = data['slots']['0']
        row['result']['status'] = row['history'][-1]['status'] = 'confirmed'
        data['checksum'] = digest(data['slots'])
        self.path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            QuestActionJournal(self.path)

    async def test_bad_slot_quantity_or_recipient_even_with_recomputed_checksum(self):
        await self.b.api_post('/api/quests/action',await self.prepare())
        for packet in fixture.awards(self.player_name):
            await self.receive(packet)
        original = self.path.read_bytes()
        for section,field,value in (('item','slot',2),('item','count',2),('item','option',1),
                                    ('dialog','text','Another')):
            data = json.loads(original)
            data['slots']['0']['result']['observed'][section][field] = value
            data['checksum'] = digest(data['slots'])
            self.path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                QuestActionJournal(self.path)

    async def test_menu_replaced_before_write_has_no_reservation(self):
        obj = await self.prepare()
        async def write(body,guard):
            self.b.dialog_session.close()
            self.assertFalse(guard())
            raise OSError('interrupted')
        self.b.client.send_guarded = write
        result = await self.b.api_post('/api/quests/action',obj)
        self.assertFalse(result['write_started'])
        self.assertFalse(self.path.exists())
        self.assertEqual(self.frames,[])
