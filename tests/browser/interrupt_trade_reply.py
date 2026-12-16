"""Lose one local confirmation response after dispatch. Keep zone and SSE live."""
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'gateway'))
from settings import gateway_lease
from standalone import StandaloneBridge, main


class InterruptedTradeReply(StandaloneBridge):
    fired = False

    async def api_post(self, path, obj):
        result = await super().api_post(path, obj)
        if (not self.fired and path == '/api/player-trade' and obj.get('action') == 'confirm'
                and result['player_trade']['status'] in ('confirming', 'confirmed')):
            self.fired = True
            self.emit('fault', action='test_drop_trade_http_reply')
            raise ConnectionAbortedError('Local trade reply experiment')
        return result


if __name__ == '__main__':
    try:
        with gateway_lease():
            asyncio.run(main(InterruptedTradeReply))
    except KeyboardInterrupt:
        pass
