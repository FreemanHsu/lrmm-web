"""Pure owner bind10/lv1..5 receipts, without transport or world writes.

The session owns the single pending skill, epoch/world/client/zone identity,
write/RX barrier, target lifecycle, shared cooldown and recovery. It must close
unconfirmed on target removal/replacement before routing any later packets.
Same-generation death can precede the MP/99 pair without cancelling it.

Skill10 effect7 extends attack intervals; it is not skill9 effect6. Neither
nominal duration nor 99 success proves a full refresh. No 99 tail, damage, HP,
attack speed or active-effect state is projected by this receipt.
"""
from owner_weaken_intent import _OwnerDebuffIntent


class OwnerBind(_OwnerDebuffIntent):
    """Strict skill10 wrapper using the shared conservative evidence rules."""

    def __init__(self, request_id, target, before_mp, barrier, *, profile=None):
        super().__init__(request_id, target, before_mp, barrier,
                         skill=10, profile=profile)
