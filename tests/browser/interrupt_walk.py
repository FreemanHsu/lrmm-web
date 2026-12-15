"""Single local dropout between the 057 owner echo and three companion echoes.

No movement or login is initiated here. Only a fresh entry at the town
meeting point with an outstanding four-member move is eligible.
"""
import asyncio
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'gateway'))
from settings import gateway_lease
from standalone import StandaloneBridge, main, now


class InterruptedWalk(StandaloneBridge):
    fired = False

    async def authoritative_update(self, u, received):
        pending, world, epoch, entry = self.pending, self.world, self.epoch, self.entry_generation
        await super().authoritative_update(u,received)
        if (self.fired or not pending or pending is not self.pending or world is not self.world
                or not self.ready or self.phase!='online' or epoch!=self.epoch or entry!=self.entry_generation
                or not world or world['map']!='057' or world['player']['cell']!=[117,99]
                or self.latest.get(0) is not u or u.get('slot')!=0 or u.get('motion_revision')!=1
                or u.get('cell')!=[117,99] or u.get('position_valid') is not True
                or u.get('request_id')!=pending['id'] or pending['slots']!=[0,1,2,3]
                or pending['received']!=[0] or pending.get('sending') or u['target']!=pending['targets'][0]
                or not all(108<=x<=128 and 89<=y<=109 for x,y in pending['targets'])
                or world['combat']['target'] or world['pickup_pending'] or self.inventory_intent
                or self.dialog_session.pending or self.dialog_session.uncertain or self.player_trade_snapshot()['locked']):
            return
        self.fired = True
        self.emit('fault',action='test_disconnect_after_owner_echo',outage_ms=1500,
                  request_id=pending['id'],entry_generation=entry,waiting_slots=[1,2,3])
        self.fault_until = now()+1500
        raise ConnectionAbortedError('Local party movement experiment')


if __name__ == '__main__':
    try:
        with gateway_lease():
            asyncio.run(main(InterruptedWalk))
    except KeyboardInterrupt:
        pass
