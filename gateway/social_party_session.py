"""Entry-scoped 1707 party adapter. See docs/evidence/client-phase-7/party.md."""
import asyncio
import copy
from dataclasses import dataclass, field
from time import monotonic

from client import ProtocolError
from social_party import PARTY_CAPACITY, owner_identity, party_event, party_request, private_actor

_ACTIONS = ('invite', 'accept', 'decline', 'transfer', 'leave', 'kick')
_PUBLIC = ('name', 'entity_id', 'level', 'map', 'leader', 'hp', 'max_hp', 'cell')
_WAITING = ('sending', 'sent_unconfirmed', 'unconfirmed')
# Local answer window only. C9 carries neither a deadline nor a cancel receipt.
_ANSWER_SECONDS = 30
_UNBOUND_NOTICE = '组队结果待核，原服提示无法对应本次操作。请勿重发。'


@dataclass(eq=False, repr=False)
class _Entry:
    epoch: int
    generation: int
    client: object
    zone: object
    world: dict
    owner: tuple
    name: str
    actor: int
    peers: dict = field(default_factory=dict)
    members: dict = field(default_factory=dict)
    awaiting_hp: set = field(default_factory=set)
    requests: dict = field(default_factory=dict)
    number: int | None = None
    invitation: dict | None = None
    answer_timer: asyncio.TimerHandle | None = None
    operation: dict | None = None
    notice: str | None = None
    revision: int = 1
    uncertain: bool = False
    # 1707 can deliver the full roster to a late joiner without updating
    # that player's zone membership. Never infer send permission from it.
    late_join: bool = False
    # The first verified roster consumes this guard even if drain failed.
    awaiting_join_roster: bool = False
    notice_during_send: bool = False
    write_started: bool = False

    def clear_invitation(self):
        if self.answer_timer is not None:
            self.answer_timer.cancel()
            self.answer_timer = None
        self.invitation = None

    def pending(self):
        op = self.operation
        return bool(op and op['status'] in _WAITING
                    and (op['action'] != 'decline' or op['status'] != 'sent_unconfirmed'))

    def writing_answer(self):
        return (self.write_started and self.operation['status'] == 'sending'
                and self.operation['action'] in ('accept', 'decline'))


class SocialPartySession:
    def init_social_party(self):
        self.party_context = None
        self._party_recheck = None

    def invalidate_party_context(self):
        p = self.party_context
        self.party_context = None
        if p is not None:
            p.clear_invitation()
            # No prior roster grants permission in a new map. Only a fresh
            # list or native departure clears the need to recheck this client.
            self._party_recheck = ((p.client, p.owner) if p.members or p.pending()
                                   or p.uncertain else None)

    def reset_party_entry(self):
        self.invalidate_party_context()
        zone = getattr(self.client, 'zone', None)
        try:
            owner = owner_identity(zone)
        except ValueError:
            return
        player = self.world['player']
        p = _Entry(self.epoch, self.entry_generation, self.client, zone, self.world,
                   owner, player['name'], player['entity_id'])
        prior = self._party_recheck
        self._party_recheck = None
        if prior and prior[0] is self.client and prior[1] == owner:
            p.uncertain = True
            p.notice = '切换地图后等待原服重新发送队伍名单。'
        self.party_context = p

    def _party_current(self, p):
        if (p is None or p is not self.party_context or self.client is not p.client
                or self.world is not p.world or self.epoch != p.epoch
                or self.entry_generation != p.generation or self.client.zone is not p.zone):
            return False
        try:
            return (owner_identity(p.zone) == p.owner and p.world['player']['name'] == p.name
                    and p.world['player']['entity_id'] == p.actor)
        except (KeyError, ValueError):
            return False

    def _party_allowed(self, p):
        names = getattr(self, 'social_allowed_names', None)
        return (self._party_current(p) and isinstance(names, (set, frozenset))
                and p.name in names and all(row['name'] in names for row in p.members.values()))

    def _party_chat_roster(self):
        p = getattr(self, 'party_context', None)
        if (self._party_allowed(p) and self.ready is True and self.phase == 'online'
                and not p.uncertain and len(p.members) >= 2
                and sum(row['leader'] for row in p.members.values()) == 1
                and not p.pending()):
            return p

    def party_chat_guard(self):
        p = self._party_chat_roster()
        if p and not p.late_join:
            return p.number, p.revision

    def party_chat_member(self, name):
        p = self._party_chat_roster()
        return bool(p and any(row['name'] == name for row in p.members.values()))

    def _party_publish(self, p, *, structural=True):
        if self._party_current(p):
            if structural:
                p.revision += 1
            self.emit('party_state', party=self.party_snapshot())
            if structural and hasattr(self, '_publish_chat'):
                self._publish_chat()

    def _check_answer_window(self, p, ticket):
        if not self._party_current(p) or p.invitation is not ticket:
            return
        remaining = ticket['deadline'] - monotonic()
        if remaining > 0:
            p.answer_timer = asyncio.get_running_loop().call_later(
                remaining, self._check_answer_window, p, ticket)
            return
        # An answer already in drain must keep its own outcome.
        if p.writing_answer():
            return
        p.clear_invitation()
        p.notice = '本地组队邀请已过期，未自动答复。原服截止时间未知。'
        self._party_publish(p)

    def remove_party_entity(self, key):
        p = self.party_context
        if not self._party_current(p):
            return
        p.peers.pop(key, None)
        if p.invitation and p.invitation['key'] == key:
            p.clear_invitation()
            # Once the answer has entered the writer, loss of sight only
            # retires the buttons. It cannot cancel or reject that answer.
            if not p.writing_answer():
                p.notice = '邀请人已离开视野，原邀请失效。'
            self._party_publish(p)

    def bind_party_entity(self, body, entity):
        p = self.party_context
        if not self._party_current(p) or entity.get('kind') != 3:
            return
        key = entity['key']
        self.remove_party_entity(key)
        try:
            identity = private_actor(body, entity)
        except ValueError:
            return
        if identity[0] != p.owner[0] and p.world['entities'].get(key) is entity:
            p.peers[key] = (entity, identity, entity['entry_generation'], entity['name'])

    def _party_peer(self, p, key):
        peer = p.peers.get(key)
        if peer:
            entity, identity, generation, name = peer
            if (p.world['entities'].get(key) is entity and entity['name'] == name
                    and entity['entry_generation'] == generation and entity['kind'] == 3
                    and key == f"3:{entity['id']}" and entity['id'] != p.actor
                    and name != p.name and name in self.social_allowed_names):
                return entity, identity

    def _invitation_current(self, p):
        ticket = p.invitation
        peer = self._party_peer(p, ticket['key'])
        generation = ticket['peer_entry_generation']
        return (peer is not None and peer[1] == ticket['identity']
                and type(generation) is int and generation > 0
                and peer[0]['entry_generation'] == generation
                and peer[0]['name'] == ticket['name'] and peer[0]['id'] == ticket['entity_id'])

    def _party_capabilities(self, p, *, writing=None):
        caps = dict.fromkeys(_ACTIONS, False)
        if (not self._party_allowed(p) or p.uncertain or p.late_join or (p.pending() and p.operation is not writing)
                or not self.ready or self.phase != 'online'):
            return caps
        if p.invitation:
            if self._invitation_current(p) and monotonic() < p.invitation['deadline']:
                caps.update(accept=True, decline=True)
        elif not p.members:
            caps['invite'] = True
        elif len(p.members) >= 2 and sum(m['leader'] for m in p.members.values()) == 1:
            leader = any(m['leader'] and m['identity'] == p.owner for m in p.members.values())
            caps.update(invite=leader and len(p.members) < PARTY_CAPACITY, transfer=leader, leave=True)
        return caps

    def party_snapshot(self):
        p = self.party_context
        active = self._party_allowed(p)
        members = []
        invitation = None
        if active:
            for index in sorted(p.members):
                row = p.members[index]
                members.append({k: copy.deepcopy(row[k]) for k in _PUBLIC})
                if index in p.awaiting_hp:
                    members[-1]['hp_pending'] = True
            if p.invitation and self._invitation_current(p):
                invitation = {k: p.invitation[k] for k in ('id', 'name', 'entity_id','peer_entry_generation')}
                # Same monotonic domain as bridge_ms. Repeated snapshots never
                # grant a new window. The actual deadline stays in the writer.
                invitation['local_answer_until_ms'] = int(p.invitation['deadline'] * 1000)
        notice = p.notice if active else None
        if active and p.invitation and not invitation and not p.writing_answer():
            notice = '邀请人已变化，原邀请失效。'
        if members and p.late_join:
            notice = '已加入现有队伍，暂时只能收取队聊和查看名单。请正常退出并重新登录，核对名单后再操作。'
        return dict(epoch=self.epoch, entry_generation=self.entry_generation,
                    revision=p.revision if active else 0, active=active, capacity=PARTY_CAPACITY,
                    members=members, leader=next((m['name'] for m in members if m['leader']), None),
                    invitation=invitation, notice=notice,
                    operation=copy.copy(p.operation) if active else None,
                    capabilities=self._party_capabilities(p))

    @staticmethod
    def _party_observed(p):
        op = p.operation
        if not p.pending() or not p.write_started or op['action'] == 'decline':
            return
        if op['action'] == 'leave':
            observed = not p.members
        else:
            peer = p.requests[op['request_id']][2]
            observed = any(m['identity'] == peer and
                           (op['action'] != 'transfer' or m['leader']) for m in p.members.values())
        if observed:
            op['status'] = 'observed'

    def _party_roster(self, p, event):
        if event['number'] >= 1500 or not 2 <= event['count'] <= PARTY_CAPACITY:
            raise ValueError('Invalid party roster')
        if event['op'] == 9:
            rows = event['rows']
        else:
            if p.uncertain or p.number != event['number']:
                return False
            row = event['row']
            if p.members.get(row['index']) == row:
                return False
            rows = [*p.members.values(), row]
        members = {r['index']: r for r in rows}
        if (len(rows) != event['count'] or len(members) != len(rows)
                or len({r['name'] for r in rows}) != len(rows)
                or len({r['identity'][0] for r in rows}) != len(rows)
                or sum(r['leader'] for r in rows) != 1
                or not all(r['name'] in self.social_allowed_names for r in rows)
                or not any(r['identity'] == p.owner and r['name'] == p.name
                           and r['entity_id'] == p.actor for r in rows)):
            raise ValueError('Unverified party membership')
        if (p.number == event['number'] and p.members == members and not p.uncertain
                and not (event['op'] == 9 and p.awaiting_hp)):
            return False
        if event['op'] == 9:
            p.awaiting_hp.clear()
            # A roster received on re-entry, or an increment for an
            # established member, is not a local accept. A shorter list
            # or leader transfer in this same entry is not a repair.
            if not p.members and len(members) >= 3 and p.awaiting_join_roster:
                p.late_join = True
            p.awaiting_join_roster = False
        p.number, p.members, p.uncertain = event['number'], members, False
        p.clear_invitation()
        p.notice = '原服已更新队伍名单。'
        self._party_observed(p)
        return True

    def observe_party(self, body, context=None):
        p = self.party_context if context is None else context
        if not self._party_allowed(p) or type(body) is not bytes or body[:1] != b'\xc9':
            return False
        if body[:2] == b'\xc9\x0a':
            return False
        try:
            event = party_event(body)
            op = event['op']
            if op == 1:
                key = f"3:{event['entity_id']}"
                peer = self._party_peer(p, key)
                if (not peer or peer[0]['name'] != event['name'] or peer[1][0] != event['uid']
                        or p.members or p.invitation or p.pending() or p.uncertain):
                    return False
                p.invitation = dict(id=p.revision+1, key=key, identity=peer[1],
                                    peer_entry_generation=peer[0]['entry_generation'],
                                    deadline=monotonic()+_ANSWER_SECONDS,
                                    name=event['name'], entity_id=event['entity_id'])
                p.notice = f'收到组队邀请。本地答复时限 {_ANSWER_SECONDS} 秒，到期不会自动答复。'
                self._check_answer_window(p, p.invitation)
            elif op in (2, 3):
                if not p.members and not p.uncertain:
                    return False
                p.clear_invitation()
                p.members, p.number, p.uncertain = {}, None, False
                p.late_join = False
                p.awaiting_join_roster = False
                p.awaiting_hp.clear()
                p.notice = '已离开队伍。' if op == 2 else '队伍已解散。'
                self._party_observed(p)
                if p.pending():
                    p.operation['status'] = 'invalidated'
            elif op in (4, 9):
                if not self._party_roster(p, event):
                    return False
            elif op == 11:
                pending = p.operation if p.pending() else None
                # An unrelated notice must not overwrite an incoming answer
                # window or the outcome of a decline currently in drain().
                if pending and pending['status'] == 'unconfirmed':
                    p.notice = _UNBOUND_NOTICE
                elif pending and p.write_started and pending['action'] == 'accept':
                    # 0B has neither a target nor an invitation id. In particular
                    # a rejection reaches the inviter, not the accepting player.
                    # Never reopen outbound invitations before the first roster.
                    prefix = '原服提示队伍人数已满。' if event['code'] == 2 else ''
                    p.notice = prefix + '入队结果待核，请等候名单或重新登录核对，勿重发。'
                elif (p.write_started and p.operation['action'] == 'decline'
                      and p.operation['status'] in ('sending', 'sent_unconfirmed')):
                    # A targetless reply to an inviter says nothing about
                    # delivery of our refusal, even if that inviter just left.
                    return True
                elif not p.invitation:
                    p.notice = {0: '组队邀请被拒绝。', 1: '对方已在队伍中。', 2: '队伍人数已满。'}.get(
                        event['code'], '原服返回组队提示，结果待核。')
                # This notice has no target or request id. Keep the lock
                # through drain in case a roster or transport error follows.
                if (event['code'] in (0, 1, 2) and pending and pending['action'] == 'invite'
                        and pending['status'] != 'unconfirmed'):
                    if pending['status'] == 'sending' and p.write_started:
                        p.notice_during_send = True
                    else:
                        pending['status'] = 'invalidated'
            else:
                index = event['index']
                row = p.members.get(index)
                if not row or p.uncertain or event.get('uid', row['identity'][0]) != row['identity'][0]:
                    return False
                if op == 5:
                    if row['identity'] == p.owner or event['count'] != len(p.members)-1:
                        raise ValueError('Inconsistent party removal')
                    del p.members[index]
                    p.awaiting_hp.discard(index)
                    p.notice = '队员已离开。'
                elif op == 6:
                    if row['leader']:
                        return False
                    for member in p.members.values():
                        member['leader'] = member is row
                    p.notice = '原服已更新队长。'
                    self._party_observed(p)
                else:
                    # A zone change does not carry HP. On revival the previous
                    # zero may outlive the transfer. A new 07 counts even if
                    # both numbers happen to equal those from the prior map.
                    if op == 7 and index in p.awaiting_hp:
                        p.awaiting_hp.remove(index)
                    elif all(row[k] == v for k, v in event['update'].items()):
                        return False
                    if event['update'].get('map', row['map']) != row['map']:
                        p.awaiting_hp.add(index)
                    row.update(event['update'])
        except ValueError:
            # No packet bytes, account keys or malformed names in diagnostics.
            self.emit('party_diagnostic', reason='unverified_party_packet', bytes=len(body),
                      subcommand=body[1] if len(body) > 1 else None)
            if len(body) > 1 and body[1] in (2, 3, 4, 5, 6, 9):
                p.uncertain = True
                p.clear_invitation()
                p.members, p.number = {}, None
                p.awaiting_hp.clear()
                p.notice = '队伍信息不完整，等待原服名单。'
                self._party_publish(p)
            return False
        self._party_publish(p, structural=op not in (7, 8, 17))
        return True

    @staticmethod
    def _party_intent(obj):
        if type(obj) is not dict or obj.get('action') not in _ACTIONS[:-1]:
            raise ValueError('不支持此队伍操作')
        action = obj['action']
        fields = {'action', 'request_id', 'epoch', 'entry_generation', 'revision'}
        if action in ('invite', 'transfer'):
            fields.add('target')
            target = obj.get('target')
            if (type(target) is not dict or set(target) != {'key', 'name', 'entry_generation'}
                    or type(target['key']) is not str or type(target['name']) is not str
                    or type(target['entry_generation']) is not int):
                raise ValueError('请重新选择可见角色')
        if action in ('accept', 'decline'):
            fields.add('invitation_id')
            if type(obj.get('invitation_id')) is not int:
                raise ValueError('请核对邀请')
        if (set(obj) != fields or type(obj['request_id']) is not str
                or not 1 <= len(obj['request_id']) <= 128
                or not all('!' <= ch <= '~' for ch in obj['request_id'])
                or any(type(obj[field]) is not int for field in ('epoch', 'entry_generation', 'revision'))):
            raise ValueError('队伍请求格式无效')

    def _party_prepare(self, p, obj, *, writing=None):
        action = obj['action']
        if not self._party_capabilities(p, writing=writing)[action]:
            raise ValueError('当前无法执行此队伍操作')
        index = actor = identity = None
        if action != 'leave':
            target = obj.get('target') or p.invitation
            peer = self._party_peer(p, target['key'])
            if not peer or peer[0]['name'] != target['name']:
                raise ValueError('队伍目标已变化')
            entity, identity = peer
            actor = entity['id']
            if action in ('invite', 'transfer'):
                if entity['entry_generation'] != target['entry_generation']:
                    raise ValueError('队伍目标已重新进入')
                member = next((m for m in p.members.values() if m['identity'] == identity), None)
                if action == 'invite' and (member or any(m['name'] == target['name'] for m in p.members.values())):
                    raise ValueError('队员已在队伍中')
                if action == 'transfer':
                    if (not member or member['leader'] or member['name'] != target['name']
                            or member['entity_id'] != actor or member['map'] != self.world['map']):
                        raise ValueError('请核对同图队员')
                    index = member['index']
            elif obj['invitation_id'] != target['id'] or target['identity'] != identity:
                raise ValueError('队伍邀请已变化')
        return (party_request(action, p.owner[0], p.number, actor,
                              identity[0] if identity else None, index), identity)

    async def party_action(self, obj):
        self._party_intent(obj)
        obj = copy.deepcopy(obj)
        p = self.party_context
        async with self.request_lock:
            if (not self._party_allowed(p) or self.ready is not True or self.phase != 'online'
                    or (obj['epoch'], obj['entry_generation']) != (p.epoch, p.generation)):
                raise ValueError('队伍会话已变化')
            request_id = obj['request_id']
            old = p.requests.get(request_id)
            if old:
                if old[0] != obj:
                    raise ValueError('本次请求编号已经使用')
                return dict(party=self.party_snapshot(), operation=old[1].copy())
            if len(p.requests) >= 256 or obj['revision'] != p.revision:
                raise ValueError('队伍状态已变化，请重新核对')
            payload, identity = self._party_prepare(p, obj)
            op = dict(request_id=request_id, action=obj['action'], status='sending')
            p.requests[request_id] = obj, op, identity
            # A previous rejection or roster notice must not describe a new
            # outbound action. Keep an incoming invitation's answer window.
            if not p.invitation:
                p.notice = None
            p.operation = op
            p.write_started = False
            p.notice_during_send = False
            self._party_publish(p)
            revision = p.revision
            checked = False

            def guard():
                nonlocal checked
                if (checked or not self._party_allowed(p) or p.revision != revision
                        or p.operation is not op or op['status'] != 'sending'):
                    return False
                # Re-evaluate the entire current intent under the writer lock,
                # ignoring only this request's own busy marker.
                try:
                    checked = self._party_prepare(p, obj, writing=op) == (payload, identity)
                except ValueError:
                    checked = False
                p.write_started = checked
                if p.writing_answer():
                    # Retire only the initial prompt. Later server feedback
                    # can arrive before the inviter leaves the visible area.
                    p.notice = None
                if checked and op['action'] == 'accept':
                    p.awaiting_join_roster = True
                return checked

            try:
                await asyncio.wait_for(p.client.send_guarded(payload, guard), 3)
            except (Exception, asyncio.CancelledError) as error:
                if op['status'] == 'sending':
                    op['status'] = 'unconfirmed' if checked else 'invalidated'
                    if checked and p.notice_during_send:
                        p.notice = _UNBOUND_NOTICE
                if not isinstance(error, (OSError, ProtocolError, TimeoutError)):
                    raise
            else:
                if op['status'] == 'sending':
                    op['status'] = 'sent_unconfirmed' if checked and not p.notice_during_send else 'invalidated'
            finally:
                if checked and op['action'] in ('accept', 'decline'):
                    if p.invitation and p.invitation['id'] == obj['invitation_id']:
                        p.clear_invitation()
                    # Removing a peer increments the revision without giving
                    # us a result. Preserve any actual roster or newer notice.
                    if (p.operation is op and not p.invitation and (p.revision == revision or p.notice is None)
                            and op['status'] in ('sent_unconfirmed', 'unconfirmed')):
                        if op['status'] == 'unconfirmed':
                            p.notice = '组队答复结果不明，不会自动重发。'
                        elif op['action'] == 'decline':
                            p.notice = '已提交拒绝组队，尚未确认对方是否收到。'
                        else:
                            p.notice = '已提交接受组队，等待原服名单。'
                if self._party_current(p):
                    self._party_publish(p)
            if not self._party_allowed(p):
                return dict(party=None, operation=dict(request_id=request_id, action=obj['action'],
                                                       status='unconfirmed'))
            return dict(party=self.party_snapshot(), operation=op.copy())
