"""Delay one incoming empty listing. Do not initiate, replace or repeat requests."""
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'gateway'))
from settings import gateway_lease
from standalone import StandaloneBridge, main


class DelayedStoreListing(StandaloneBridge):
    fired = False

    async def on_packet(self, body, timestamp):
        if (not self.fired and body == b'\xc8\x16\0\0\0' and self.phase == 'online'
                and self.ready and self.world and self.world['map'] == '057'
                and self.guild_members.vault.waiter):
            self.fired = True
            self.emit('fault', action='test_delay_empty_store_listing', delay_ms=1500)
            await asyncio.sleep(1.5)
        await super().on_packet(body, timestamp)


if __name__ == '__main__':
    try:
        with gateway_lease():
            asyncio.run(main(DelayedStoreListing))
    except KeyboardInterrupt:
        pass
