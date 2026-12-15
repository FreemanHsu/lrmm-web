"""Opt-in local slow reader. Keep zone, heartbeat and all original receipts intact."""
import asyncio
from asyncio import sleep
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'gateway'))
from settings import gateway_lease
from standalone import StandaloneBridge, main


class PausedTradeRead(StandaloneBridge):
    paused_once = False

    async def on_packet(self, body, received):
        # Process the actual balance first. GameClient awaits this callback
        # before initiating another read. No synthetic or replayed packets.
        await super().on_packet(body, received)
        if self.paused_once or not body or body[0] != 0xbe:
            return
        trade = self._trade
        if (trade.status != 'confirming' or not trade.settlement or
                trade.mine != dict(gold=1, items=[]) or trade.theirs != dict(gold=0, items=[]) or
                not trade.settlement.complete(self.world) or
                not self._trade_current(self._trade_context)):
            return
        self.paused_once = True
        self.emit('fault', action='test_pause_after_trade_balance')
        await sleep(4)
        self.emit('fault', action='test_resume_after_trade_balance')


if __name__ == '__main__':
    try:
        with gateway_lease():
            asyncio.run(main(PausedTradeRead))
    except KeyboardInterrupt:
        pass
