"""Isolated two-gateway settlement with a third spectator. Never contacts a server."""
import asyncio
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'unit'))
import test_player_trade as cases
from pause_trade_read import PausedTradeRead


class PausedReader(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.pair = pair = cases.StandalonePair()
        # The fixture borrows this test's running asyncio context and cleanup stack.
        pair.enterContext = self.enterContext
        await pair.asyncSetUp()
        pair.a = await pair.enter(0,gateway=PausedTradeRead)
        pair.b = await pair.enter(1,gateway=PausedTradeRead)

    async def awaiting(self, amount):
        pair = self.pair
        await pair.open()
        await pair.send(pair.a,'gold',gold=amount,expected_gold=400)
        await pair.broadcast(cases.gold(4,amount))
        for host in (pair.a,pair.b):
            await pair.send(host,'ready')
        await pair.a.on_packet(cases.notice(4,7),111)
        await pair.b.on_packet(cases.notice(4,4),111)
        await pair.send(pair.b,'confirm')
        stale = pair.command(pair.a,'confirm')
        await pair.a.api_post('/api/player-trade',stale)
        return stale

    async def test_waiting_lock_and_order(self):
        pair = self.pair
        stale = await self.awaiting(1)
        a,b = pair.a,pair.b
        entered, release = asyncio.Event(), asyncio.Event()

        async def wait(seconds):
            self.assertEqual(seconds,4)
            entered.set()
            await release.wait()

        async def stream():
            await a.on_packet(cases.balance(399),112)
            await a.on_packet(cases.notice(9,7),113)

        with patch('pause_trade_read.sleep',side_effect=wait) as delay:
            task = asyncio.create_task(stream())
            try:
                await asyncio.wait_for(entered.wait(),2)
                await b.on_packet(cases.balance(401),112)
                await b.on_packet(cases.notice(9,4),113)
                self.assertFalse(b.paused_once)
                self.assertEqual(b._trade_store.value['status'],'confirmed')
                self.assertEqual(a.world['player']['gold'],399)
                self.assertEqual(a._trade_store.value['status'],'unconfirmed')
                view = a.state()['player_trade']
                self.assertEqual(view['status'],'confirming')
                self.assertTrue(view['locked'])
                self.assertFalse(view['allowed'])
                await pair.check_blocked(a)
                with self.assertRaises(ValueError):
                    await a.api_post('/api/player-trade',stale)
                await pair.check_third_party()
            finally:
                release.set()
                await task
            await a.on_packet(cases.balance(399),114)
            delay.assert_awaited_once_with(4)
        for host in (a,b):
            self.assertEqual(host.client.sent.count(b'\xae'),1)
            self.assertEqual(host._trade_store.value['status'],'confirmed')
            self.assertIsNone(host._trade_timer)

    async def test_other_amounts_and_disputes_are_not_delayed(self):
        await self.awaiting(2)
        await self.pair.a.on_packet(cases.balance(398),112)
        self.assertFalse(self.pair.a.paused_once)
        await self.pair.a.on_packet(cases.notice(9,7),113)
        self.assertEqual(self.pair.a._trade_store.value['status'],'confirmed')

    async def test_wrong_balance_remains_unresolved(self):
        await self.awaiting(1)
        await self.pair.a.on_packet(cases.balance(398),112)
        self.assertFalse(self.pair.a.paused_once)
        self.assertEqual(self.pair.a._trade_store.value['status'],'unconfirmed')
        self.assertTrue(self.pair.a.state()['player_trade']['locked'])


if __name__=='__main__':
    unittest.main()
