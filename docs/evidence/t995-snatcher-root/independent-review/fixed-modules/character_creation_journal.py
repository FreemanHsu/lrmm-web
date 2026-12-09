"""Bounded local creation guard, not SQL durability or a recovery protocol.

The owner supplies a fixed runtime path, never a request-provided path. Call
record synchronously from the command callback before writing 05. All failures
propagate; a failed storage operation permanently blocks this instance. A
single latest record cannot remember every historical request ID. The owner
must advance its session counters past public() on restart and retain its own
process-lifetime request ID guard. No reset, retry or reconciliation is offered.
"""
from contextlib import contextmanager
from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import uuid


MAX_BYTES = 4096
_FIELDS = frozenset(('epoch', 'selection_id', 'request_id', 'slot', 'type',
                     'head', 'name', 'status', 'listed', 'phase', 'sent', 'active'))
_IDENTITY = ('epoch', 'selection_id', 'request_id', 'slot', 'type', 'head', 'name')
_TRANSITIONS = {
    'prepared': {'prepared', 'pending', 'cancelled'},
    'pending': {'pending', 'unconfirmed', 'created_unverified', 'name_taken', 'slot_occupied'},
    'created_unverified': {'created_unverified'},
    'unconfirmed': {'unconfirmed'},
    'name_taken': {'name_taken'},
    'slot_occupied': {'slot_occupied'},
    'cancelled': {'cancelled'},
}


def _validate(value):
    if type(value) is not dict or set(value) != _FIELDS:
        raise ValueError('创建记录字段无效')
    for key, lower, upper in (('epoch', 0, 2**63 - 1),
                              ('selection_id', 1, 2**63 - 1),
                              ('slot', 0, 2), ('type', 0, 3), ('head', 0, 65535)):
        if type(value[key]) is not int or not lower <= value[key] <= upper:
            raise ValueError('创建记录整数无效')
    for key, pattern in (('request_id', r'[A-Za-z0-9_-]{1,80}'),
                         ('name', r'[A-Za-z0-9]{2,12}')):
        if type(value[key]) is not str or re.fullmatch(pattern, value[key]) is None:
            raise ValueError('创建记录名称或请求身份无效')
    for key in ('sent', 'listed', 'active'):
        if type(value[key]) is not bool:
            raise ValueError('创建记录布尔值无效')
    status, phase = value['status'], value['phase']
    if (type(status) is not str or status not in _TRANSITIONS
            or type(phase) is not str):
        raise ValueError('创建记录状态无效')
    if status == 'prepared':
        valid = (not value['sent'] and not value['listed']
                 and value['active'] and phase == 'queued')
    elif status == 'cancelled':
        valid = (not value['sent'] and not value['listed']
                 and not value['active'] and phase in ('closed', 'failed'))
    elif status == 'pending':
        valid = (value['sent'] and not value['listed']
                 and value['active'] and phase == 'awaiting_result')
    elif status == 'unconfirmed':
        valid = (value['sent'] and not value['listed']
                 and not value['active'] and phase in ('closed', 'failed'))
    elif status == 'created_unverified':
        valid = value['sent'] and (
            (value['listed'] and phase == 'completed')
            or (not value['listed'] and value['active'] and phase == 'awaiting_list')
            or (not value['listed'] and not value['active'] and phase in ('closed', 'failed')))
    else:
        valid = value['sent'] and not value['listed'] and phase == 'completed'
    if not valid:
        raise ValueError('创建记录状态组合无效')
    return dict(value)


def _blocked(value):
    return value is not None and value['sent'] and (
        value['status'] in ('pending', 'unconfirmed')
        or (value['status'] == 'created_unverified' and not value['listed']))


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('创建记录含重复字段')
        result[key] = value
    return result


class CreationJournal:
    """Latest operation with locked compare-and-replace across local instances.

    Different instances are not cooperating command owners: if another writer
    changes the file, the stale instance fails closed instead of adopting it.
    blocked/public are cached; record always rechecks the disk under flock.
    """

    def __init__(self, path):
        self._path = Path(os.path.abspath(os.fspath(path)))
        if not self._path.name or self._path == Path('/'):
            raise ValueError('创建记录路径无效')
        self._fault = False
        self._state = None
        self._expected = None
        with self._locked_directory() as directory:
            self._expected = self._read(directory)
        self._state = deepcopy(self._expected)
        if self._state is not None and self._state['status'] == 'pending':
            # Read-only normalization; do not claim a restart delivered a result.
            self._state.update(status='unconfirmed', phase='failed', active=False)

    @property
    def blocked(self):
        return self._fault or _blocked(self._state)

    def public(self):
        return deepcopy(self._state)

    @contextmanager
    def _locked_directory(self):
        directory = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
        lock = None
        try:
            # Walk every component without resolving symlinks, also pinning
            # directories against rename races for all subsequent operations.
            for component in self._path.parent.parts[1:]:
                next_directory = os.open(component, os.O_RDONLY | os.O_DIRECTORY
                                         | os.O_NOFOLLOW, dir_fd=directory)
                os.close(directory)
                directory = next_directory
            lock = os.open('.' + self._path.name + '.lock',
                           os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK,
                           0o600, dir_fd=directory)
            self._regular(lock)
            os.fchmod(lock, 0o600)
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError('创建记录正在被其他实例使用') from None
            yield directory
        finally:
            if lock is not None:
                os.close(lock)
            os.close(directory)

    @staticmethod
    def _regular(fd):
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('创建记录必须为独立普通文件')
        return info

    def _read(self, directory):
        try:
            fd = os.open(self._path.name, os.O_RDONLY | os.O_NOFOLLOW
                         | os.O_NONBLOCK, dir_fd=directory)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, 'rb') as stream:
            if self._regular(stream.fileno()).st_size > MAX_BYTES:
                raise ValueError('创建记录超过大小限制')
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('创建记录超过大小限制')
        return _validate(json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_pairs))

    def _advance(self, new):
        old = self._state
        if old is None:
            if new['status'] != 'prepared':
                raise ValueError('创建记录必须从prepared开始')
            return
        if old['request_id'] != new['request_id']:
            if (_blocked(old) or new['status'] != 'prepared'
                    or (new['epoch'], new['selection_id']) <= (old['epoch'], old['selection_id'])):
                raise ValueError('旧身份或未明创建记录不能被替换')
            return
        if any(old[key] != new[key] for key in _IDENTITY):
            raise ValueError('创建记录身份或角色不可改变')
        if (new['status'] not in _TRANSITIONS[old['status']]
                or (old['listed'] and not new['listed'])
                or (not old['active'] and new['active'])
                or (old['phase'] in ('completed', 'closed', 'failed')
                    and new['phase'] != old['phase'])):
            raise ValueError('创建记录不能倒退或重开')

    def record(self, snapshot):
        """Persist a complete command.public() before the owner's actual write.

        Strict schemas reject extra fields rather than copying payloads or
        credentials. Invalid caller transitions leave the current state intact.
        Storage failure latches blocked even if replace already succeeded.
        """
        new = _validate(snapshot)
        if self._fault:
            raise ValueError('创建记录此前写入失败，不能继续')
        self._advance(new)
        data = (json.dumps(new, ensure_ascii=True, separators=(',', ':'),
                           sort_keys=True) + '\n').encode('ascii')
        if len(data) > MAX_BYTES:
            raise ValueError('创建记录超过大小限制')
        try:
            with self._locked_directory() as directory:
                if self._read(directory) != self._expected:
                    raise ValueError('创建记录已被其他实例修改')
                temporary = '.' + self._path.name + '.' + uuid.uuid4().hex + '.tmp'
                fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                             | os.O_NOFOLLOW, 0o600, dir_fd=directory)
                try:
                    with os.fdopen(fd, 'wb') as stream:
                        os.fchmod(stream.fileno(), 0o600)
                        stream.write(data)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, self._path.name,
                               src_dir_fd=directory, dst_dir_fd=directory)
                    os.fsync(directory)
                finally:
                    try:
                        os.unlink(temporary, dir_fd=directory)
                    except FileNotFoundError:
                        pass
        except BaseException:
            self._fault = True
            raise
        self._expected = new
        self._state = deepcopy(new)
