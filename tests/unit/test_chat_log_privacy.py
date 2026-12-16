"""Private live chat survives SSE but never reaches permanent event diagnostics."""
import _paths
import asyncio
import copy
import json
from pathlib import Path
import tempfile
import unittest
from bridge import Bridge


class ChatLogPrivacyTests(unittest.TestCase):
    def test_direct_and_wrapped_chat_stay_only_in_memory_and_sse(self):
        with tempfile.TemporaryDirectory() as directory:
            # Exercise actual production emitter without creating gateway files.
            bridge = object.__new__(Bridge)
            bridge.serial=0;bridge.events=[];queue=asyncio.Queue(maxsize=10)
            bridge.listeners={queue};bridge.log=Path(directory)/'events.ndjson'
            chat={'epoch':1,'messages':[{'sender':'SYNTHETIC','text':'PRIVATE-SYNTHETIC-T689'}]}
            state={'epoch':1,'world':{'map':'057'},'chat':copy.deepcopy(chat),'party':chat,'player_trade':chat}
            original=copy.deepcopy(state)
            direct=bridge.emit('chat_state',epoch=1,chat=chat)
            for kind in ('party_state','player_trade'):
                bridge.emit(kind,private=chat)
            self.assertFalse(bridge.log.exists())
            wrapped=bridge.emit('snapshot',state=state)
            stored=json.loads(bridge.log.read_text())
            self.assertNotIn('chat',stored['state'])
            self.assertNotIn('PRIVATE-SYNTHETIC',bridge.log.read_text())
            self.assertEqual(stored['state']['world'],{'map':'057'})
            self.assertIs(queue.get_nowait(),direct)
            self.assertEqual(queue.get_nowait()['type'],'party_state')
            self.assertEqual(queue.get_nowait()['type'],'player_trade')
            self.assertIs(queue.get_nowait(),wrapped)
            self.assertEqual(bridge.events[-1]['state']['chat'],chat)
            self.assertEqual(state,original,'logging must not mutate SSE or source state')
            bridge.emit('chat_diagnostic',reason='invalid_chat_packet',opcode=126,bytes=4)
            self.assertEqual(json.loads(bridge.log.read_text().splitlines()[-1])['reason'],'invalid_chat_packet')


if __name__=='__main__':unittest.main()
