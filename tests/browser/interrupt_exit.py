"""Diagnostic gateway for one authenticated 057 walking-departure disconnect.

This is a test entry point only. It never initiates a login or travel request.
The real departure is consumed before the regular session runner handles the
connection loss, closes its own sockets and reads the next entry from scratch.
"""
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'gateway'))
from settings import gateway_lease
from standalone import StandaloneBridge, main, now


class InterruptedExit(StandaloneBridge):
    fired = False

    async def on_packet(self, b, t):
        eligible = (not self.fired and b[:1] in (b'\xb0', b'\xb1') and self.ready
                    and self.phase == 'online' and self.world and self.world['map']=='057'
                    and not self.inventory_intent and not self.world['pickup_pending']
                    and not self.dialog_session.pending and not self.dialog_session.uncertain
                    and not self.player_trade_snapshot()['locked'])
        await super().on_packet(b,t)
        if eligible and self.phase == 'transitioning' and self.world is None:
            self.fired = True
            self.emit('fault',action='test_disconnect_after_map_leave',outage_ms=1500)
            self.fault_until = now()+1500
            raise ConnectionAbortedError('Local departure experiment')


if __name__ == '__main__':
    try:
        with gateway_lease():
            asyncio.run(main(InterruptedExit))
    except KeyboardInterrupt:
        pass
