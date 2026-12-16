"""Entry-bound 1707 exchange. Integrate after authoritative world mutations.

No network retries. AE is fenced by a durable preimage at the actual write
guard. Only the current owner's view may receive its private offers.
"""
import asyncio
from copy import deepcopy
from pathlib import Path

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from ordinary_pickup import strict_equal
from player_trade import (Trade, LateSettlement, ITEM_LIMITS, MAX_OFFER, assets, number, parse_trade,
                          FullPocket, peer_binding, require, validate_request)
from social_party import owner_identity, private_actor
from trade_reconciliation import _validate as validate_record, _side as check_record_image, receipt_path

SETTLEMENT_TIMEOUT = 60  # UI uncertainty threshold only. Never a rejection or unlock.


def _record(value):
    # A terminal marker alone must not bypass recovery on a malformed file.
    validate_record(value)
    mine, theirs = value['mine'], value['theirs']
    require(value['owner'] != value['peer']['name']
            and any((mine['items'], theirs['items'], mine['gold'], theirs['gold']))
            and not (mine['items'] and theirs['items']
                     and mine['items'][0]['item'] == theirs['items'][0]['item']))
    image = check_record_image(value, value['after'] or value['before'], None)
    require(image['matches_offer'] if value['status'] == 'confirmed' else image['matches_before'])
    return value


def _near(own, peer):
    # 75/78 do not guarantee a final stop. Either stationary reports or all
    # endpoints of one adjacent step must be within the server's radius.
    rows = []
    for actor in (own, peer):
        require(type(actor) is dict)
        a, b = actor.get('cell'), actor.get('target', actor.get('cell'))
        require(all(type(p) in (list, tuple) and len(p) == 2
                    and all(number(n, 255) for n in p) for p in (a, b)))
        rows.append((a, b))
    points = rows[0] + rows[1]
    require(all(max(axis) - min(axis) <= 1 for axis in zip(*points)),
            '请双方靠近到相邻一格，停步后重新入图核对位置')


class PlayerTradeSession:
    def init_player_trade(self, path):
        path = Path(path)
        self._trade_path = path.parent.resolve(strict=True) / path.name
        self._trade_store = AtomicJSONStore(self._trade_path, _record)
        self._trade_previous = self._trade_store.value
        self._trade_timer = None
        self._late_trade = None
        self._trade_revision = 0
        self._trade_ids = set()
        self._trade_peers = {}
        self._trade = Trade()
        self._trade_context = None

    def _trade_current(self, context):
        if context is None or context is not self._trade_context:
            return False
        try:
            if owner_identity(context[3]) != context[8]:
                return False
        except ValueError:
            return False
        return (context[0] == self.epoch and context[1] is self.client
                and context[2] is self.world and context[3] is getattr(self.client, 'zone', None)
                and context[4] == self.entry_generation and context[5] == self.world['map']
                and context[6] == self.world['player'].get('name')
                and context[7] == self.world['player'].get('entity_id'))

    def reset_player_trade_entry(self):
        self.invalidate_player_trade()
        zone = getattr(self.client, 'zone', None)
        if zone is None or not self.world:
            return
        try:
            identity = owner_identity(zone)
        except ValueError:
            return
        player = self.world['player']
        self._trade_context = (self.epoch, self.client, self.world, zone, self.entry_generation,
                               self.world['map'], player.get('name'), player.get('entity_id'), identity)
        if self._trade_blocked():
            self._trade = self._trade_pending_view(player.get('name'))

    def _trade_blocked(self):
        # Directory fsync can fail after replacement. Never rely on the stale
        # cached value, even when no AE actually followed the failed write.
        return (getattr(getattr(self, '_trade_store', None), 'faulted', False)
                or (getattr(self, '_trade_previous', None) or {}).get('status') == 'unconfirmed')

    def _trade_pending_view(self, owner=None):
        view = Trade()
        view.status = 'unconfirmed'
        if self._trade_store.faulted:
            view.reason = '交易记录待核对，已停止相关操作'
        else:
            view.reason = '上次交易结果未明，请先核对双方独立存档'
            if owner == self._trade_previous['owner']:
                view.request_id = self._trade_previous['request_id']
        return view

    def _cancel_trade_timer(self):
        if self._trade_timer is not None:
            self._trade_timer.cancel()
            self._trade_timer = None

    def _trade_expire(self, context, flow):
        if (self._trade_current(context) and self._trade is flow and flow.status == 'confirming'):
            self._trade_uncertain(flow, '尚未收到完整交易回执，请核对双方独立存档，不能重发')

    def _trade_uncertain(self, flow, reason):
        # Only a timeout or send failure *after* the write guard can leave
        # a clean prefix. Never revive an invalid receipt or a store failure.
        if flow.status == 'confirming':
            try:
                self._late_trade = LateSettlement(flow, self.world)
            except ValueError:
                self._late_trade = None
        flow.status, flow.reason = 'unconfirmed', reason
        self._trade_publish()

    def _observe_late_trade(self, t, body):
        audit = self._late_trade
        if not audit or audit.evidence == 'conflict':
            return
        previous = audit.evidence
        try:
            entity, _ = self._trade_peer(t.peer['key'])
            require(t.peer == peer_binding(entity))
            if body[0] in (0xaa, 0xac, 0x68, 0x85, 0xbe, 0x8a, 0x8b):
                audit.observe(body, self.world)
        except ValueError:
            audit.evidence = 'conflict'
        if previous != audit.evidence:
            self._trade_publish()

    def invalidate_player_trade(self):
        self._cancel_trade_timer()
        self._late_trade = None
        self._trade_context = None
        self._trade_revision += 1
        self._trade_peers.clear()
        self._trade_ids.clear()
        self._trade = Trade()

    def remember_trade_peer(self, e, body):
        if e.get('kind') != 3 or not self._trade_current(self._trade_context):
            return
        self._trade_peers.pop(e['key'], None)
        try:
            self._trade_peers[e['key']] = (peer_binding(e), private_actor(body, e))
        except ValueError:
            return

    def _trade_peer(self, key):
        row = self.world['entities'].get(key)
        binding = peer_binding(row)
        known = self._trade_peers.get(key)
        names = getattr(self, 'social_allowed_names', frozenset())
        require(type(names) in (frozenset, set) and known and known[0] == binding
                and known[1][0] != self._trade_context[8][0]
                and number(self.world['player']['entity_id'], 1023)
                and self.world['player']['entity_id'] != row['id']
                and row['name'] in names and self.world['player']['name'] in names
                and self.world['player']['name'] != row['name'], '仅支持当前可见的授权测试角色')
        return row, known[1]

    def check_player_trade_idle(self):
        if (getattr(self, '_trade', None) and self._trade.locked) or self._trade_blocked():
            raise ValueError('请先结束交易并核对交易结果')

    def player_trade_snapshot(self):
        current = self._trade_current(self._trade_context)
        t = self._trade if current else Trade()
        if not current and self._trade_blocked():
            t = self._trade_pending_view()
        names = getattr(self, 'social_allowed_names', None)
        enabled = (current and self.ready is True and self.phase == 'online'
                   and type(names) in (frozenset, set) and self.world['player'].get('name') in names)
        # A fresh entry can have a pending receipt but no visible peer. Recheck
        # both authorized names before exposing even its request id or comparison.
        peer = t.peer
        if not peer and t.status == 'unconfirmed' and self._trade_previous:
            peer = self._trade_previous['peer']
        if not enabled or (peer and peer['name'] not in names):
            if t.locked:
                t = Trade()
                t.status = 'unconfirmed'
                t.reason = '交易状态待核，请勿重发'
                enabled = False
            else:
                t = Trade()
        result = dict(epoch=self.epoch, entry_generation=self.entry_generation,
                      revision=self._trade_revision, status=t.status, peer=t.peer,
                      locked=t.locked, allowed=t.allowed() if enabled else [],
                      reason=t.reason, request_id=t.request_id, mine=t.mine, theirs=t.theirs,
                      item_limits={str(k): v for k, v in ITEM_LIMITS.items()}, max_gold=MAX_OFFER)
        if (enabled and t.status == 'unconfirmed' and t.peer and self._late_trade
                and t.peer['name'] in names and self._late_trade.evidence):
            result['late_evidence'] = self._late_trade.evidence
        # Only fresh entry views may compare a saved preimage. Mid-settlement
        # snapshots can contain an arbitrary prefix of 85/BE updates.
        if (enabled and t.status == 'unconfirmed' and t.peer is None and not self._trade_store.faulted
                and self._trade_previous and self._trade_previous['status'] == 'unconfirmed'
                and self._trade_previous['request_id'] == t.request_id
                and self._trade_previous['owner'] == self.world['player']['name']
                and self.world.get('pets_snapshot_complete') is True):
            # Show only the owner's current difference. A matching offer
            # cannot attest a terminal receipt or the other side's save.
            diff = check_record_image(self._trade_previous, assets(self.world), None)
            result['matches_preimage'] = diff['matches_before']
            result['asset_changes'] = {k: diff[k] for k in (
                'gold_delta', 'pocket_changes', 'equipment_changes')}
        return deepcopy(result)

    def _trade_publish(self):
        if self._trade.status != 'confirming':
            self._cancel_trade_timer()
        self._trade_revision += 1
        self.emit('player_trade', player_trade=self.player_trade_snapshot())

    def _trade_mark(self, t):
        # An unresolved record is never overwritten, including after a restart.
        require(not self._trade_previous or self._trade_previous['status'] != 'unconfirmed')
        # Preserve the previous terminal before replacing the recovery journal.
        # A crash between the two writes leaves the old journal authoritative.
        previous = self._trade_previous
        if previous is not None:
            receipt = AtomicJSONStore(receipt_path(self._trade_path, previous), _record)
            saved = receipt.value
            if saved is None:
                receipt.write(previous)
            else:
                require(strict_equal(saved, previous))
        record = dict(version='trade-1', owner=self.world['player']['name'], peer=t.peer,
                      entry=self.entry_generation, epoch=self.epoch, request_id=t.request_id,
                      before=t.before, mine=t.mine, theirs=t.theirs, slot=t.slot,
                      status='unconfirmed', after=None)
        self._trade_store.write(record)
        self._trade_previous = deepcopy(record)

    def _trade_finish(self, t):
        if t.settlement and t.status in ('confirmed', 'rejected', 'cancelled'):
            record = self._trade_previous
            require(record and record['request_id'] == t.request_id and record['status'] == 'unconfirmed')
            result = dict(record, status=t.status, after=deepcopy(assets(self.world)))
            self._trade_store.write(result)
            self._trade_previous = result

    def _trade_check(self, obj):
        require(self.ready is True and self.phase == 'online'
                and self._trade_current(self._trade_context), '交易会话未就绪')
        validate_request(obj, self.epoch, self.entry_generation, self._trade_revision)
        action = obj['action']
        require(action in self._trade.allowed(), '交易状态已变化，请重新选择')
        entity, private = self._trade_peer(obj['peer']['key'])
        if action not in ('cancel', 'reject'):
            self.check_storage_shared_idle(trade_owner=self._trade)
            self.check_storage_idle()
            self.check_hero_revival_idle()
            require(self.world.get('pets_snapshot_complete') is True
                    and self.world['player'].get('hp', 0) > 0
                    and self.world['player'].get('status', 0) == 0 and entity.get('status') == 0,
                    '请等待双方恢复并完整同步')
            motion = self.latest.get(0)
            require(motion and motion.get('position_valid') is True
                    and not motion.get('position_requires_resync')
                    and self.motion_proof is True and not self.motion_attack_tainted,
                    '请重新入图核对位置')
            _near(motion, entity)
        flow = Trade(peer_binding(entity)) if action == 'invite' else self._trade
        return flow, flow.payload(obj, self.world, entity, private)

    async def player_trade(self, obj):
        context = self._trade_context
        obj = deepcopy(obj)
        async with self.request_lock:
            require(self._trade_current(context))
            flow, payload = self._trade_check(obj)
            request_id = obj['request_id']
            require(request_id not in self._trade_ids and len(self._trade_ids) < 512,
                    '请勿重复提交交易请求')
            self._trade_ids.add(request_id)
            started = False

            def guard():
                nonlocal started
                if started or not self._trade_current(context):
                    return False
                _, current = self._trade_check(obj)
                require(current == payload)
                flow.start(obj)
                self._trade = flow
                if obj['action'] == 'confirm':
                    try:
                        self._trade_mark(flow)
                    except (OSError, ValueError):
                        flow.status, flow.reason = 'unconfirmed', '无法保存交易凭据，已阻止发送'
                        self._trade_publish()
                        return False
                    self._trade_timer = asyncio.get_running_loop().call_later(
                        SETTLEMENT_TIMEOUT, self._trade_expire, context, flow)
                started = True
                self._trade_publish()
                return True

            try:
                await asyncio.wait_for(context[1].send_guarded(payload, guard), timeout=3)
            except (Exception, asyncio.CancelledError) as error:
                # A matching receipt received during drain wins over a late failure.
                if (started and self._trade_current(context) and self._trade is flow
                        and flow.status in ('requesting', 'accepting', 'rejecting', 'cancelling',
                                            'offering', 'ready', 'confirming')):
                    self._trade_uncertain(flow, '发送结果未明，请核对双方状态，不能重发')
                if not started or not isinstance(error, (OSError, ProtocolError, TimeoutError)):
                    raise
            require(started and self._trade_current(context), '会话已变化，交易请求不会重发')
            if self._trade is flow and flow.status in ('rejecting', 'cancelling'):
                flow.status = 'reject_sent' if flow.status == 'rejecting' else 'cancel_sent'
                flow.reason = '已发送，请由对方核对通知'
                self._trade_publish()
            return {'player_trade': self.player_trade_snapshot()}

    def observe_player_trade(self, body):
        """After the host's ordinary 85/BE reducers. No mutations to gameplay state."""
        if (not self._trade_current(self._trade_context) or not self.ready
                or self.phase != 'online' or not body):
            return
        t = self._trade
        op = body[0]
        was_locked = t.locked
        if not was_locked and op != 0xaa:
            return
        if t.status == 'unconfirmed':
            self._observe_late_trade(t, body)
            return
        try:
            if not t.locked:
                kind, actor, _ = parse_trade(body)
                if kind != 'incoming':
                    return
                entity, _ = self._trade_peer('3:' + str(actor))
                self._trade = Trade(peer_binding(entity))
                self._trade.status = 'incoming'
                self._trade_publish()
                return
            entity, _ = self._trade_peer(t.peer['key'])
            require(t.peer == peer_binding(entity), '交易对象已离场或换代，请重新入图核对')
            if op in (0xaa, 0xac):
                t.receive(parse_trade(body), self.world)
                self._trade_finish(t)
            elif t.status == 'confirming' and op in (0x85, 0xbe):
                t.settlement.observe(body, self.world)
            elif t.before and op in (0x68, 0x85, 0xbe, 0x8a, 0x8b):
                expected = t.settlement.expected if t.settlement else t.before
                require(strict_equal(assets(self.world), expected), '交易期间资产已变动，请核对')
                return
            else:
                return
        except (ValueError, OSError) as error:
            if not was_locked:
                return
            current = self._trade_peers.get(t.peer['key'])
            if (t.settlement or t.peer['key'] not in self.world['entities']
                    or not current or current[0] != t.peer):
                t.status, t.reason = 'unconfirmed', '交易对象或结果未明，请核对双方存档'
            elif t.status == 'conflict':
                return
            elif isinstance(error, FullPocket):
                t.status, t.reason = 'conflict', str(error)
            else:
                t.status, t.reason = 'conflict', '报价、资产或对象已变化，请取消后重开'
        self._trade_publish()
