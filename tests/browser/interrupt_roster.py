"""Drop one local read-only roster response. Never initiates gameplay."""
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'gateway'))
from settings import gateway_lease
from standalone import StandaloneBridge, main, now


class InterruptedRoster(StandaloneBridge):
    fired = False

    async def on_packet(self,b,t):
        if (not self.fired and self.phase=='online' and self.ready and self.world
                and self.world['map']=='057' and self.guild_members.pending
                and b[:4]==b'\xc8\x05\0\1' and not self.inventory_intent
                and not self.world['pickup_pending'] and not self.player_trade_snapshot()['locked']
                and not self.guild_members.departure.unresolved and not self.guild_members.admission.unresolved
                and not self.guild_members.transfer.unresolved and not self.guild_members.duty.pending):
            self.fired = True
            self.fault_until = now()+1500
            self.emit('fault',action='test_disconnect_before_member_page',outage_ms=1500)
            raise ConnectionAbortedError('Local read-only roster experiment')
        await super().on_packet(b,t)


if __name__ == '__main__':
    try:
        with gateway_lease():
            asyncio.run(main(InterruptedRoster))
    except KeyboardInterrupt:
        pass
