"""Private, entry-scoped friend notifications and local whisper muting.

F5/F6 have no client request ID. The roster, not a write, proves membership.
Only the configured owned identities may interact during isolated acceptance.
"""
import asyncio
from copy import deepcopy

from client import ProtocolError


SUBMITTING = '正在提交好友操作。'


def _name(raw):
    if not 1 <= len(raw) <= 12 or any(b < 0x21 or b == 0x7f for b in raw):
        raise ValueError('Invalid friend name')
    name = raw.decode('gb18030', errors='strict')
    if name.encode('gb18030') != raw or '\ufffd' in name:
        raise ValueError('Invalid friend name')
    return name


def _record(data):
    # The zone strips the private word after each 16-byte GMS record.
    if len(data) != 16 or b'\0' not in data[3:]:
        raise ValueError('Malformed friend record')
    return dict(name=_name(data[3:].split(b'\0', 1)[0]), status=data[0],
                map=int.from_bytes(data[1:3], 'little'))


def parse_contact(body):
    if type(body) is not bytes or len(body) < 3 or body[0] != 0xf6:
        raise ValueError('Invalid friend notification')
    kind, data = body[1], body[2:]
    if kind == 2 and data[-1] == 0:
        return 'invitation', _name(data[:-1])
    if kind == 3 and data[-1] == 0 and data[0] <= 4:
        return 'failure', (data[0], _name(data[1:-1]))
    if kind == 5:
        return 'member', _record(data)
    if kind == 6 and len(data) >= 3 and data[-2] == 0:
        return 'status', (_name(data[:-2]), data[-1])
    if kind == 7 and data[0] <= 50 and len(data) == 1+16*data[0]:
        rows = [_record(data[i:i+16]) for i in range(1, len(data), 16)]
        if len({r['name'] for r in rows}) == len(rows):
            return 'list', rows
    raise ValueError('Unsupported or malformed friend notification')


def contact_request(action, name):
    prefix = {'invite': b'\xf5\x01', 'accept': b'\xf5\x02\x01',
              'decline': b'\xf5\x02\x02'}.get(action)
    if (not prefix or type(name) is not str or not 1 <= len(name) <= 12
            or not name.isascii() or not name.isalnum()):
        raise ValueError('Invalid friend operation')
    return prefix + name.encode('ascii') + b'\0'


class Contacts:
    def __init__(self, owner):
        self.owner = owner
        self.revision = 1
        self.members = {}
        self.known = False
        self.invitations = set()
        self.pending = set()
        self.blocked = set()
        self.requests = {}
        self.notice = ''

    def allowed(self, host):
        names = getattr(host, 'social_allowed_names', None)
        if (not isinstance(names, (set, frozenset)) or self.owner not in names
                or host.world.get('player', {}).get('name') != self.owner):
            return set()
        return {name for name in names if name != self.owner and type(name) is str
                and name.isascii() and name.isalnum() and len(name) <= 12}

    def peers(self, host):
        allowed = self.allowed(host)
        result = {}
        for key, e in host.world.get('entities', {}).items():
            if (e.get('kind') == 3 and e.get('name') in allowed and e.get('key') == key
                    and key == f"3:{e.get('id')}" and type(e.get('entry_generation')) is int
                    and e['entry_generation'] > 0):
                result[key] = e
        return result

    def snapshot(self, host):
        allowed = self.allowed(host)
        if not allowed:
            return None
        return dict(revision=self.revision, known=self.known, notice=self.notice,
                    friends=[dict(row) for name, row in self.members.items() if name in allowed],
                    peers=[dict(name=e['name'], key=e['key'], generation=e['entry_generation'])
                           for e in self.peers(host).values()],
                    invitations=sorted(self.invitations & allowed),
                    pending=sorted(self.pending & allowed), blocked=sorted(self.blocked & allowed))

    def observe(self, host, body):
        kind, data = parse_contact(body)
        allowed = self.allowed(host)
        if not allowed:
            return False
        if kind == 'list':
            self.members = {r['name']: r for r in data if r['name'] in allowed}
            self.known = True
            self.invitations.difference_update(self.members)
            self.pending.difference_update(self.members)
            self.notice = '已同步好友名单。'
        elif kind == 'member' and data['name'] in allowed:
            name = data['name']
            self.members[name] = data
            self.invitations.discard(name)
            self.pending.discard(name)
            self.notice = name+' 已加入好友名单。'
        elif (kind == 'invitation' and data in allowed and data not in self.members
              and data not in self.pending):
            # The native prompt holds just one name. Retire its predecessor
            # without synthesizing or automatically sending a rejection.
            self.invitations = {data}
            self.notice = data+' 请求添加好友。'
        elif kind == 'failure' and data[1] in allowed:
            code, name = data
            self.pending.discard(name)
            self.notice = name+(' 拒绝了好友申请。' if code == 2 else ' 的好友申请未成功。')
        elif kind == 'status' and data[0] in self.members and data[0] in allowed:
            self.members[data[0]]['status'] = data[1]
        else:
            return False
        self.revision += 1
        return True

    def target(self, host, obj):
        action, name = obj['action'], obj['name']
        if type(name) is not str or name not in self.allowed(host):
            raise ValueError('Friend target not available')
        if action == 'invite':
            if (type(obj['key']) is not str or type(obj['generation']) is not int
                    or name in self.members or name in self.pending or name in self.invitations):
                raise ValueError('Friend invitation unavailable')
            entity = self.peers(host).get(obj['key'])
            if (not entity or entity['entry_generation'] != obj['generation']
                    or entity['name'] != name):
                raise ValueError('Friend target moved')
            return entity
        if action in ('accept', 'decline') and name in self.invitations and name not in self.pending:
            return None
        if action == 'block' and name not in self.blocked and (
                name in self.members or any(e['name'] == name for e in self.peers(host).values())):
            return None
        if action == 'unblock' and name in self.blocked:
            return None
        raise ValueError('Friend operation unavailable')

    def reserve(self, obj):
        if len(self.requests) >= 256:
            raise ValueError('Friend request limit reached')
        saved = deepcopy(obj)
        self.requests[obj['request_id']] = saved
        return saved

    def begin(self, obj):
        action, name = obj['action'], obj['name']
        if action == 'block':
            self.blocked.add(name)
            self.notice = '本次入图期间不再显示来自 '+name+' 的新私聊。'
        elif action == 'unblock':
            self.blocked.remove(name)
            self.notice = '已恢复显示来自 '+name+' 的新私聊。'
        else:
            self.invitations.discard(name)
            # Even a decline must stay pinned until its write drains. A repeated
            # F6 invitation has no token distinguishing it from the old prompt.
            self.pending.add(name)
            self.notice = SUBMITTING
        self.revision += 1


class ContactSession:
    async def contact_chat(self, obj):
        ctx, contacts = self.chat_context, self.chat_contacts
        async with self.request_lock:
            fields = {'action','name','request_id','epoch','entry_generation','revision'}
            if type(obj) is dict and obj.get('action') == 'invite':
                fields |= {'key', 'generation'}
            if (type(obj) is not dict or set(obj) != fields or type(obj['action']) is not str
                    or type(obj['request_id']) is not str or not 1 <= len(obj['request_id']) <= 128
                    or any(not 0x21 <= ord(c) <= 0x7e for c in obj['request_id'])
                    or any(type(obj[k]) is not int for k in ('epoch', 'entry_generation', 'revision'))
                    or not self._chat_current(ctx) or contacts is not self.chat_contacts
                    or self.ready is not True or self.phase != 'online'
                    or obj['epoch'] != ctx[0] or obj['entry_generation'] != ctx[4]):
                raise ValueError('Invalid or stale friend request')
            previous = contacts.requests.get(obj['request_id'])
            if previous is not None:
                if previous != obj:
                    raise ValueError('Conflicting friend request')
                return {'chat': self.chat_snapshot()}
            if obj['revision'] != contacts.revision:
                raise ValueError('Friend list changed')
            target = contacts.target(self, obj)
            action, name = obj['action'], obj['name']
            packet = None if action in ('block','unblock') else contact_request(action, name)
            envelope = getattr(ctx[3], 'envelope', None)
            if packet and (type(envelope) is not bytes or len(envelope) != 5
                           or not any(envelope[:4]) or envelope[4] >= 3):
                raise ValueError('Friend connection unavailable')
            # Reserve the request ID immediately. Only consume a prompt or mark a
            # peer pending once the same intent passes the connection write lock.
            obj = contacts.reserve(obj)
            if not packet:
                contacts.begin(obj)
                self._publish_chat()
                return {'chat': self.chat_snapshot()}

            revision = contacts.revision
            started = False

            def guard():
                nonlocal started, revision
                if (started or not self._chat_current(ctx) or self.ready is not True
                        or self.phase != 'online' or contacts is not self.chat_contacts
                        or contacts.revision != revision or ctx[3].envelope is not envelope):
                    return False
                try:
                    if contacts.target(self, obj) is not target:
                        return False
                except ValueError:
                    return False
                started = True
                contacts.begin(obj)
                revision = contacts.revision
                self._publish_chat()
                return True

            drained = False
            notice = '好友操作结果不明，不会自动重发。'
            try:
                await asyncio.wait_for(ctx[1].send_guarded(packet, guard), 3)
                drained = True
                notice = ('已提交拒绝，未确认对方是否收到。' if action == 'decline'
                          else '已提交好友操作，等待原服名单或通知。')
            except (OSError, ProtocolError, TimeoutError):
                pass
            finally:
                if (self._chat_current(ctx) and contacts is self.chat_contacts
                        and (contacts.revision == revision or (started and name in contacts.pending))):
                    if started and drained and action == 'decline':
                        contacts.pending.discard(name)
                    if contacts.revision == revision or contacts.notice == SUBMITTING:
                        contacts.notice = notice if started else '好友操作未发送，请重新核对名单和对象。'
                    contacts.revision += 1
                    self._publish_chat()
            if not self._chat_current(ctx):
                return {'chat': self._inactive_chat(ctx[0], ctx[4])}
            return {'chat': self.chat_snapshot()}
