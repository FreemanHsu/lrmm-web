"""Profession transport. Never treat A6 or a timeout as a quest receipt."""
import asyncio
from copy import deepcopy
import re

from client import ProtocolError
from durable_json_store import AtomicJSONStore
from npc import npc_request
from profession_chain import MENTORS, plan
from profession_session import ProfessionSession, _INVALID, _require, strict_equal
from region_travel import _character, _contact, _integer
from types import SimpleNamespace


# D008–011, req 1, PCs 5–14. The wrong class returns before any quest calls.
_REFUSAL = {resource: (kind, cell) for kind,(resource,cell) in MENTORS.items()}
_REFUSAL[207] = (3, (128, 86))


def mentor_error(resource, role):
    name = {269:'合成能手', 265:'阿弗莱德', 322:'赫斯', 207:'狄默亚'}[resource]
    if type(role) is not int or role != _REFUSAL[resource][0]:
        return f'请停稳并靠近{name}，核对角色和导师身份后再查看问候。'
    return f'请核对{name}身份和当前任务进度，使用职业任务专用预览。'


def refusal(host, key, generation, resource=265):
    """An ordinary open is allowed only on the early return for other classes."""
    try:
        role = _character(host)
        expected, cell = _REFUSAL[resource]
        _require(host.world['map'] == '057' and role[2] in (0, 1, 2, 3) and role[2] != expected)
        npc = SimpleNamespace(resource=resource, npc_cell=cell)
        return _contact(host, npc, key, generation)
    except _INVALID:
        return None


def mentor_read(host, key, generation, resource):
    other = refusal(host, key, generation, resource)
    if other or resource != 269:
        return other
    # D008.0.1 PCs 2–252 only read on choice 1. This is deliberately a
    # narrower route than the script. Initial visits still need a preview.
    try:
        role = _character(host)
        w = host.world
        q = w['quests']
        _require(resource == 269 and role[2] == 0 and w['map'] == '057'
                 and w['quests_snapshot_complete'] is True and type(q) is dict
                 and type(q.get('115')) is int and q['115'] == 1
                 and all(type(k) is str for k in q)
                 and not any(str(k) in q for k in (114, 116, 117, 118, 119)))
        npc = SimpleNamespace(resource=resource, npc_cell=MENTORS[0][1])
        return _contact(host, npc, key, generation)
    except _INVALID:
        return None


def ledger(rows):
    _require(type(rows) is list and 1 <= len(rows) <= 12)
    seen, requests, completed = set(), set(), {}
    for index, row in enumerate(rows):
        _require(type(row) is dict and set(row) == {'owner', 'before', 'receipt'})
        owner, before, op = row['owner'], row['before'], row['receipt']
        kind = before['role_type']
        _require(type(kind) is int and kind in MENTORS)
        step = plan(before, MENTORS[kind][0])
        _require(type(owner) is list and len(owner) == 3 and _integer(owner[0], 0, 2)
                 and strict_equal(owner[1:], [before['hero']['name'], kind]) and step['ready']
                 and type(op) is dict and set(op) == {'epoch', 'request_id', 'expected', 'status'}
                 and _integer(op['epoch']) and type(op['request_id']) is str
                 and re.fullmatch(r'[a-zA-Z0-9_-]{1,80}', op['request_id'])
                 and op['request_id'] not in requests
                 and (op['status'] == 'effects_observed' or index == len(rows)-1
                      and op['status'] in ('pending', 'unconfirmed')))
        c = op['expected']
        _require(type(c) is dict and _integer(c['revision'])
                 and type(c['npc_key']) is str and re.fullmatch(r'5:(?:[0-9]|[1-5][0-9]|6[0-3])', c['npc_key'])
                 and (c['menu_revision'] is None if step['choice_candidate']==1 else _integer(c['menu_revision']))
                 and strict_equal(c, dict(epoch=op['epoch'], revision=c['revision'], npc_key=c['npc_key'],
                     expected_resource=step['resource'], quest=step['quest'], action=step['action'],
                     choice=step['choice_candidate'], menu_revision=c['menu_revision'], write_enabled=True)))
        stage = (*owner, c['quest'], c['action'])
        _require(stage not in seen)
        if kind==0 and c['action'] in ('deliver','claim'):
            previous = 'accept' if c['action']=='deliver' else 'deliver'
            prior = completed.get((*owner,115,previous))
            _require(prior is not None and prior<op['epoch'])
        if op['status']=='effects_observed':
            completed[stage] = op['epoch']
        seen.add(stage)
        requests.add(op['request_id'])
    return rows


class ProfessionLive:
    def __init__(self, path):
        self.core = ProfessionSession()
        self.store = AtomicJSONStore(path, ledger, max_bytes=1024*1024)
        self.rows = self.store.value or []
        self.active = self.receipt = self.candidate = self.owner = None
        self.observing = False
        for row in self.rows:
            op = row['receipt']
            self.core._used.add(op['request_id'])
            self.core._attempted.add((tuple(row['owner']), (op['expected']['quest'], op['expected']['action'])))
            if op['status'] == 'pending':
                op['status'] = 'unconfirmed'

    def check_idle(self):
        if self.observing:
            return
        if self.active or self.store.faulted or self.rows and self.rows[-1]['receipt']['status'] != 'effects_observed':
            raise ValueError('请先核对职业任务日志与资产，勿重复提交')

    def view(self, host):
        result = dict(profession_candidate=None, profession_operation=None)
        if not host.ready or not host.world:
            return result
        try:
            owner = list(host._bound_quest_identity())
        except _INVALID:
            return result
        if self.owner == owner and self.receipt and self.receipt['epoch'] == host.epoch:
            result['profession_operation'] = deepcopy(self.receipt)
        if self.owner == owner and self.candidate and self.candidate['epoch']==host.epoch:
            result['profession_candidate'] = deepcopy(self.candidate)
        return result

    def phase(self, host, phase):
        if phase == 'online':
            return
        if self.active:
            self.finish(host, 'unconfirmed', publish=False)
        self.core = self.fresh()
        self.receipt = self.candidate = self.owner = None

    def fresh(self):
        core = ProfessionSession()
        core._attempted = set(self.core._attempted)
        core._used = set(self.core._used)
        return core

    def offer(self, host, key):
        self.check_idle()
        try:
            candidate = self.core.preview(host, key)
        except _INVALID as exc:
            raise ValueError('请靠近本职业导师并停稳，核对职业任务日志、等级、背包和宠物。') from exc
        return dict(candidate, write_enabled=True)

    async def preview(self, host, obj):
        async with host.request_lock:
            _require(type(obj) is dict and set(obj) == {'epoch','npc_key','npc_generation'}
                     and _integer(obj['epoch']) and host.epoch == obj['epoch'] and host.ready
                     and host.dialog_session.dialog is None and type(obj['npc_key']) is str
                     and _integer(obj['npc_generation'])
                     and strict_equal(host.world['entities'].get(obj['npc_key'],{}).get('entry_generation'),
                                      obj['npc_generation']))
            self.candidate = self.offer(host, obj['npc_key'])
            return deepcopy(self.candidate)

    def finish(self, host, status, publish=True):
        op = self.active
        if not op:
            return
        self.active = None
        rid, c = op['request_id'], op['expected']
        if status == 'unconfirmed':
            self.core.invalidate()
        op['status'] = status
        if c['action'] != 'read':
            try:
                self.store.write(self.rows)
            except (OSError, ValueError):
                op['status'] = 'unconfirmed'
        flow = host.dialog_session
        if flow.pending and flow.pending['request_id'] == rid:
            if status == 'effects_observed' and c['action'] in ('accept','deliver','claim'):
                # Silent steps settle from exact observed deltas, without a synthetic A7.
                flow.requests[rid]['status'] = 'effects_observed'
                flow.pending = None
                flow.revision += 1
            else:
                flow.expire(rid)
            if publish:
                host.publish_dialog(deepcopy(flow.requests[rid]))
        if status == 'menu_observed':
            try:
                self.candidate = self.offer(host, c['npc_key'])
            except ValueError:
                self.candidate = None
        if publish and host.ready:
            host.emit('profession_state', **self.view(host))

    def review_ditt(self,host,body):
        flow = host.dialog_session
        if not flow.dialog or flow.dialog['resource']!=269 or self.active:
            return
        self.candidate = None
        try:
            self.check_idle()
            owner = list(host._bound_quest_identity())
            completed = {r['receipt']['expected']['action']:r['receipt']['epoch']
                         for r in self.rows if strict_equal(r['owner'],owner)
                         and r['receipt']['status']=='effects_observed'
                         and r['receipt']['expected']['quest']==115}
            _require('accept' in completed and 'claim' not in completed
                     and host.client.login_epoch>max(completed.values()))
            action = 'claim' if 'deliver' in completed else 'deliver'
            candidate = self.core.review(host,body,action)
            self.candidate = dict(candidate,write_enabled=True)
            self.owner,self.receipt = owner,None
        except _INVALID:
            return
        host.emit('profession_state', **self.view(host))

    def observe(self, host, body):
        if not self.active or body[0] not in (0xa7,0x42,0x43,0x67,0x68,0x85,0x91,0xb6,0xb8,0x46,0xbc,0xbd,0xbe):
            return
        self.observing = True
        try:
            status = self.core.observe(host, self.active['request_id'], body)
        finally:
            self.observing = False
        if status:
            self.finish(host, status)

    async def submit(self, host, obj):
        async with host.request_lock:
            _require(type(obj) is dict and set(obj) == {'epoch','request_id','expected'}
                     and _integer(obj['epoch']) and host.epoch == obj['epoch'] and host.ready)
            rid, c = obj['request_id'], obj['expected']
            owner = list(host._bound_quest_identity())
            if self.receipt and self.receipt['request_id'] == rid:
                _require(self.owner == owner and strict_equal(c, self.receipt['expected']))
                return deepcopy(self.receipt)
            self.check_idle()
            _require(type(c) is dict and strict_equal(self.candidate, c) and c['epoch'] == host.epoch)
            client, flow = host.client, host.dialog_session
            self.candidate = None
            try:
                request = self.core.reserve(host, rid, c['revision'])
            except _INVALID:
                # No dialog reservation and no transport call for a stale offer.
                return dict(request_id=rid, expected=deepcopy(c), status='rejected', epoch=host.epoch)
            try:
                actual, send = flow.request(rid, request['npc'], request['resource'], c['choice'], c['menu_revision'])
                _require(send and strict_equal(actual, request))
            except ValueError:
                self.core.invalidate()
                raise
            op = dict(request_id=rid, expected=deepcopy(c), status='pending', epoch=host.epoch)
            durable = c['action'] != 'read'
            def guard():
                try:
                    self.check_idle()
                    self.core.begin_observation(host, rid)
                    if durable:
                        rows = self.rows + [dict(owner=owner, before=deepcopy(self.core._pending['expected']), receipt=op)]
                        self.store.write(rows)
                        self.rows = rows
                    self.owner, self.active, self.receipt = owner, op, op
                    return True
                except (OSError, *_INVALID):
                    return False

            host.publish_dialog(request)
            try:
                await asyncio.wait_for(client.send_guarded(npc_request(request['npc'], c['choice']), guard), 3)
            except (OSError, ProtocolError, TimeoutError, asyncio.CancelledError) as exc:
                if self.active is op:
                    self.finish(host, 'unconfirmed')
                if isinstance(exc, asyncio.CancelledError):
                    raise
            if self.receipt is not op and op['status'] == 'pending':
                self.core.invalidate()
                if flow is host.dialog_session and (flow.pending or {}).get('request_id') == rid:
                    flow.pending = None
                    op['status'] = flow.requests[rid]['status'] = 'rejected'
                    host.publish_dialog(deepcopy(flow.requests[rid]))
                else:
                    op['status'] = 'unconfirmed'
            if self.active is op:
                async def expire():
                    await asyncio.sleep(10)
                    if self.active is op:
                        self.finish(host, 'unconfirmed')
                host.task(expire())
            return deepcopy(op)
