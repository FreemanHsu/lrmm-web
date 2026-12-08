"""Same-owner client item delay, independent of authoritative economic receipts."""
import math
import time
from consumable_delay import ConsumableDelayGate

PROFILE='same-item-client-delay-v1'

class StatItemDelaySession:
    def init_stat_item_delays(self):
        self._stat_delay_clock=lambda: time.monotonic_ns()//1_000_000
        self._stat_delay_owners={}

    def _stat_delay_owner(self):
        owner=self.inventory_history_owner()
        if owner is None or not self.ready:return None
        if owner not in self._stat_delay_owners:
            # A new process cannot recover the original millisecond delay table.
            # This bounded cold-start hold is local conservative policy, not ACK.
            self._stat_delay_owners[owner]=(ConsumableDelayGate(self._stat_delay_clock),self._stat_delay_clock()+966)
        return self._stat_delay_owners[owner]

    def stat_item_delay_state(self):
        row=self._stat_delay_owner()
        if row is None:return None
        gate,deadline=row
        return dict(profile_id=PROFILE,epoch=self.epoch,
                    blocked_ms=max(0,math.floor(deadline-self._stat_delay_clock())+1),**gate.snapshot())

    def publish_stat_item_delay(self):
        if not self.world or not self.ready:return
        state=self.stat_item_delay_state()
        self.world['consumable_delay_state']=state
        self.emit('consumable_delay_state',state=state)

    def prepare_stat_item_delay(self,operation):
        profile=operation._profile
        if profile['client_delay_ms']==0:return
        row=self._stat_delay_owner()
        if row is None:raise ValueError('请等待角色身份与物品使用间隔同步')
        state=self.stat_item_delay_state();gate,deadline=row
        if state['blocked_ms'] or not gate.allows(profile['item']):
            self.publish_stat_item_delay()
            raise ValueError('同种物品使用间隔尚未结束，请稍后再试')
        operation._stat_delay_context=(gate,deadline,profile['item'],profile['client_delay_ms'])
        operation._stat_delay_recorded=False

    def stat_delay_writable(self,operation):
        if operation._profile['client_delay_ms']==0:return True
        context=getattr(operation,'_stat_delay_context',None)
        row=self._stat_delay_owner()
        if not context or row is None or context[0] is not row[0]:return False
        gate,deadline,item,_=context
        return self._stat_delay_clock()>deadline and gate.allows(item)

    def mark_stat_delay_write(self,operation):
        context=getattr(operation,'_stat_delay_context',None)
        if context:
            gate,_,item,delay=context
            gate.record(item,delay);operation._stat_delay_recorded=True
            self.publish_stat_item_delay()

    def finish_stat_delay_send(self,operation):
        # Capture belongs to the original owner even if an entry changed while
        # draining. Never remove it on timeout/cancellation or touch new assets.
        if not getattr(operation,'_stat_delay_recorded',False):return
        gate,_,item,delay=operation._stat_delay_context
        gate.record(item,delay)
        row=self._stat_delay_owner()
        if row is not None and row[0] is gate:self.publish_stat_item_delay()
