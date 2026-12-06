"""Root integration checks: archived entry plus clearly synthetic quest updates."""
import _paths
import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch
import standalone
import test_pet_entry_session as fixtures


class QuestDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.PetEntrySession.asyncSetUp(self)

    async def asyncTearDown(self):
        await fixtures.PetEntrySession.asyncTearDown(self)

    async def enter(self):
        for body in self.packets:
            await self.b.on_packet(body,100)

    async def test_ready_is_not_a_quest_snapshot_and_actual_43_completes_it(self):
        await self.enter()
        self.assertTrue(self.b.ready)
        self.assertFalse(self.b.world['quests_snapshot_complete'])
        await self.b.on_packet(b'\x42\xa1\0\x01',101)
        self.assertEqual(self.b.world['quests'],{'161':1})
        self.assertFalse(self.b.world['quests_snapshot_complete'])
        await self.b.on_packet(b'\x43\0\0',102)
        self.assertEqual(self.b.world['quests'],{})
        self.assertTrue(self.b.world['quests_snapshot_complete'])
        await self.b.on_packet(b'\x42\xff\xff\xff',103)
        await self.b.on_packet(b'\x57\x34\x12',104)
        self.assertEqual(self.b.state()['world']['quests'],{'65535':255})
        self.assertEqual(self.b.state()['world']['player']['nickname'],0x1234)
        self.assertEqual(self.sent,[b'\x69'])
        self.assertEqual(list(self.b.events)[-1]['type'],'nickname')

    async def test_malformed_snapshot_neither_completes_seen_nor_captures(self):
        await self.b.on_packet(self.packets[0],100)
        before=copy.deepcopy((self.b.world,list(self.b.events),self.b.seen))
        self.b.capture_packets=True
        with patch.object(standalone,'RUNTIME',Path(self.tmp.name)):
            for body in (b'\x43\x01\0', b'\x43\x02\0\xa1\0\x01\xa1\0\x02', b'\x57\x01'):
                with self.assertRaises(ValueError):await self.b.on_packet(body,101)
                self.assertEqual((self.b.world,list(self.b.events),self.b.seen),before)
            path=Path(self.tmp.name)/'transition-packets.ndjson'
            self.assertFalse(path.exists())
            await self.b.on_packet(b'\x43\0\0',102)
            self.assertEqual(json.loads(path.read_text())['data'],'430000')
        self.assertIn(0x43,self.b.seen)

    async def test_nononline_latch_and_new_entry_replace_old_state(self):
        await self.enter()
        await self.b.on_packet(b'\x43\x01\0\xa1\0\x01',101)
        await self.b.on_packet(b'\x57\x01\0',102)
        old=self.b.world
        self.b.set_phase('reconnecting')
        self.assertFalse(old['quests_snapshot_complete'])
        before=copy.deepcopy((old,self.b.seen,list(self.b.events)))
        for body in (b'\x42\xa1\0\x02',b'\x43\0\0',b'\x57\x02\0'):
            await self.b.on_packet(body,103)
        self.assertEqual((old,self.b.seen,list(self.b.events)),before)
        entry=bytearray(self.packets[0]);entry[111:113]=b'\xff\xff'
        await self.b.on_packet(entry,104)
        self.assertIsNot(self.b.world,old)
        self.assertEqual(self.b.world['player']['nickname'],65535)
        self.assertEqual(self.b.world['quests'],{})
        self.assertFalse(self.b.world['quests_snapshot_complete'])
        await self.b.on_packet(b'\x43\0\0',105)
        self.assertTrue(self.b.world['quests_snapshot_complete'])
        self.assertEqual(old['quests'],{'161':1})

if __name__=='__main__':unittest.main()
