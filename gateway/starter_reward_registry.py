"""Durable reward namespaces for one deployment/account, never HTTP paths.

The host authenticates the selected character and its complete empty baseline
before create=True, and advances the registry epoch before using any child.
Slot/name/type is deliberately conservative: deleting/recreating that tuple
retains its old tombstone. There is no eviction, repair, or retry API.
"""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from threading import RLock
from types import SimpleNamespace

from durable_json_store import AtomicJSONStore, _unique_pairs, _reject_constant
from starter_reward_journal import (
    CharacterStarterRewardJournal, StarterRewardJournal, SCHEMA as LEGACY_SCHEMA,
    MAX_BYTES as JOURNAL_MAX_BYTES, MAX_COUNTER, _canonical, _identity, _keys,
    _uint, _validate,
)
from starter_reward_snapshot import PROFILE


SCHEMA = 'lrmm-starter-reward-registry-v1'
MAX_CHARACTERS = 256
MAX_BYTES = 128 * 1024
LEGACY_IDENTITY = {'slot': 1, 'name': '1707120701', 'type': 0}
REGISTRY_FILE = 'registry.json'


def _key(identity):
    return hashlib.sha256(_canonical(_identity(identity)).encode('ascii')).hexdigest()


def _validate_registry(value):
    _keys(value, ('schema', 'revision', 'epoch_high_water', 'epoch_state',
                  'legacy_digest', 'characters'))
    if value['schema'] != SCHEMA:
        raise ValueError('Unsupported starter registry schema')
    _uint(value['revision'])
    _uint(value['epoch_high_water'])
    if value['epoch_state'] not in ('ready', 'advancing'):
        raise ValueError('Invalid registry epoch state')
    digest = value['legacy_digest']
    if digest is not None and (type(digest) is not str or
                              re.fullmatch('[0-9a-f]{64}', digest) is None):
        raise ValueError('Invalid legacy journal digest')
    entries = value['characters']
    if type(entries) is not dict or len(entries) > MAX_CHARACTERS:
        raise ValueError('Starter registry capacity exceeded')
    for key, entry in entries.items():
        _keys(entry, ('identity', 'state'))
        identity = _identity(entry['identity'])
        if identity == LEGACY_IDENTITY or key != _key(identity):
            raise ValueError('Invalid or reserved character namespace')
        if entry['state'] not in ('creating', 'ready'):
            raise ValueError('Invalid character registration state')
    return deepcopy(value)


@contextmanager
def _directory(path):
    """Open every component without following symlinks, including parents."""
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for component in path.parts[1:]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def _owned(info, *, directory=False):
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if (not expected(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o022 or (not directory and info.st_nlink != 1)):
        raise ValueError('Registry requires owned, non-shared directories/files')


def _legacy_bytes(path):
    with _directory(path.parent) as directory:
        try:
            fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                         dir_fd=directory)
        except FileNotFoundError:
            return None
        try:
            info = os.fstat(fd)
            _owned(info)
            if info.st_size > JOURNAL_MAX_BYTES:
                raise ValueError('Legacy journal exceeds size limit')
            result = bytearray()
            while len(result) <= JOURNAL_MAX_BYTES:
                block = os.read(fd, JOURNAL_MAX_BYTES + 1 - len(result))
                if not block:
                    break
                result.extend(block)
            if len(result) > JOURNAL_MAX_BYTES:
                raise ValueError('Legacy journal exceeds size limit')
            return bytes(result)
        finally:
            os.close(fd)


def _digest(raw):
    return None if raw is None else hashlib.sha256(raw).hexdigest()


class _ReadOnlyLegacy:
    """Reuse legacy receipt projections without opening a writable store."""
    def __init__(self, raw):
        data = (dict(schema=LEGACY_SCHEMA, profile=PROFILE, revision=0,
                     epoch_high_water=0, tombstone=None, operations=[])
                if raw is None else _validate(json.loads(
                    raw.decode('utf-8'), object_pairs_hook=_unique_pairs,
                    parse_constant=_reject_constant)))
        view = object.__new__(StarterRewardJournal)
        view._data = data
        view._store = SimpleNamespace(faulted=False)
        view._faulted = False
        view._uncertain_mark = None
        view._loaded = {op['request']['request_id'] for op in data['operations']}
        view._lock = RLock()
        self._view = view

    @property
    def faulted(self):
        return self._view.faulted

    @property
    def epoch_high_water(self):
        return self._view.epoch_high_water

    def state(self):
        return self._view.state()

    def get(self, request_id):
        return self._view.get(request_id)

    def _refuse(self, *args, **kwargs):
        raise ValueError('Legacy starter journal is permanently read-only')

    advance_epoch = prepare = mark_may_have_sent = mark_not_sent = _refuse
    observe_validated = seal_source = record_postcondition = _refuse


class _RegisteredJournal(CharacterStarterRewardJournal):
    """Keep child durability errors and epoch bounds in the owning registry."""
    def __init__(self, registry, path, identity, *, create=False):
        self._registry = registry
        super().__init__(path, identity, create=create)
        self._lock = registry._lock

    def _available(self):
        super()._available()
        self._registry._available()

    def _commit(self, data, changed=None):
        registry = self._registry
        registry._available()
        if data['epoch_high_water'] > registry.epoch_high_water:
            raise ValueError('Advance registry epoch before changing a child')
        try:
            registry._check_disk()
            # Hold the registry lock across child CAS. Another registry instance
            # cannot begin an epoch transition between these two checks/writes.
            with registry._store._locked_directory() as directory:
                current, _ = registry._store._read(directory)
                if current != registry._store._expected:
                    raise ValueError('Registry changed since this child was loaded')
                super()._commit(data, changed)
        except BaseException:
            self._faulted = True
            registry._faulted = True
            raise


class StarterRewardRegistry:
    """Fixed, finite namespace registry; all ready children load at startup.

    An absent directory authorizes its initial durable creation. An existing
    directory without its registry, an interrupted registration/epoch advance,
    or a corrupt/missing owned file is never treated as an empty installation.
    Startup raises; runtime persistence/CAS failures latch faulted. Read-only
    cached receipts remain available so the host can display history and quit.
    """
    def __init__(self, legacy_path, directory):
        self._lock = RLock()
        self._faulted = False
        self._children = {}
        self._directory = Path(os.path.abspath(os.fspath(directory)))
        self._legacy_path = Path(os.path.abspath(os.fspath(legacy_path)))
        if self._directory == Path('/') or self._directory in self._legacy_path.parents:
            raise ValueError('Legacy journal must be outside the registry directory')
        raw = _legacy_bytes(self._legacy_path)
        self._legacy = _ReadOnlyLegacy(raw)
        with _directory(self._directory.parent) as parent:
            try:
                os.mkdir(self._directory.name, 0o700, dir_fd=parent)
                created = True
            except FileExistsError:
                created = False
            fd = os.open(self._directory.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                         dir_fd=parent)
            try:
                info = os.fstat(fd)
                _owned(info, directory=True)
                self._directory_id = (info.st_dev, info.st_ino)
                if created:
                    os.fsync(fd)
                    os.fsync(parent)
            finally:
                os.close(fd)
        # Inspect ownership before AtomicJSONStore can open/chmod its lock file.
        self._check_layout(None)
        self._store = AtomicJSONStore(self._directory / REGISTRY_FILE,
                                      _validate_registry, max_bytes=MAX_BYTES)
        self._data = self._store.value
        if created:
            if self._data is not None:
                raise ValueError('Unexpected registry during initialization')
            self._data = dict(schema=SCHEMA, revision=0,
                              epoch_high_water=self._legacy.epoch_high_water,
                              epoch_state='ready', legacy_digest=_digest(raw), characters={})
            self._store.write(self._data)
        elif self._data is None:
            raise ValueError('Existing registry directory has no registration record')
        if self._data['legacy_digest'] != _digest(raw):
            raise ValueError('Legacy journal bytes changed')
        if self.epoch_high_water < self._legacy.epoch_high_water:
            raise ValueError('Registry epoch is below legacy high water')
        if self._data['epoch_state'] != 'ready' or any(
                entry['state'] != 'ready' for entry in self._data['characters'].values()):
            raise ValueError('Interrupted registry transition requires offline investigation')
        self._check_layout(self._data)
        for key, entry in self._data['characters'].items():
            child = _RegisteredJournal(self, self._directory / (key + '.json'), entry['identity'])
            if child.epoch_high_water != self.epoch_high_water:
                raise ValueError('Child epoch differs from durable registry epoch')
            self._children[key] = child

    @property
    def epoch_high_water(self):
        return self._data['epoch_high_water']

    @property
    def faulted(self):
        return (self._faulted or self._store.faulted or
                any(child.faulted for child in self._children.values()))

    def _available(self):
        if self.faulted:
            raise ValueError('Starter registry storage unavailable; mutations forbidden')

    def _check_layout(self, data):
        with _directory(self._directory) as directory:
            info = os.fstat(directory)
            _owned(info, directory=True)
            if (info.st_dev, info.st_ino) != self._directory_id:
                raise ValueError('Registry directory was replaced')
            names = set(os.listdir(directory))
            allowed = {REGISTRY_FILE, '.' + REGISTRY_FILE + '.lock'}
            required = set()
            if data is not None:
                required.add(REGISTRY_FILE)
                for key, entry in data['characters'].items():
                    filename = key + '.json'
                    allowed.update((filename, '.' + filename + '.lock'))
                    if entry['state'] == 'ready':
                        required.add(filename)
                if names - allowed or required - names:
                    raise ValueError('Unexpected or missing registered journal file')
            for name in names:
                _owned(os.stat(name, dir_fd=directory, follow_symlinks=False))

    def _check_disk(self):
        self._check_layout(self._data)
        if _digest(_legacy_bytes(self._legacy_path)) != self._data['legacy_digest']:
            raise ValueError('Legacy journal bytes changed')

    def _commit(self, data):
        self._available()
        if self._data['revision'] == MAX_COUNTER:
            self._faulted = True
            raise ValueError('Registry revision exhausted')
        data['revision'] = self._data['revision'] + 1
        try:
            self._check_disk()
            self._store.write(data)
        except BaseException:
            self._faulted = True
            raise
        self._data = data

    def is_legacy(self, identity):
        return _identity(identity) == LEGACY_IDENTITY

    def journal(self, identity, *, create=False):
        identity = _identity(identity)
        if type(create) is not bool:
            raise ValueError('Registry create requires an exact boolean')
        with self._lock:
            if self.is_legacy(identity):
                return self._legacy
            key = _key(identity)
            if key in self._children:
                return self._children[key]
            if not create:
                return None
            self._available()
            if key in self._data['characters']:
                raise ValueError('Character registration is incomplete')
            if len(self._data['characters']) >= MAX_CHARACTERS:
                raise ValueError('Starter registry capacity reached; no eviction permitted')
            data = deepcopy(self._data)
            data['characters'][key] = dict(identity=identity, state='creating')
            self._commit(data)
            try:
                child = _RegisteredJournal(self, self._directory / (key + '.json'),
                                           identity, create=True)
                self._children[key] = child
                if self.epoch_high_water:
                    child.advance_epoch(self.epoch_high_water)
                data = deepcopy(self._data)
                data['characters'][key]['state'] = 'ready'
                self._commit(data)
            except BaseException:
                self._faulted = True
                raise
            return child

    def advance_epoch(self, epoch):
        _uint(epoch, minimum=1)
        with self._lock:
            self._available()
            if epoch < self.epoch_high_water:
                raise ValueError('Registry epoch cannot regress')
            # A no-op still verifies the registry CAS: another instance may have
            # advanced it. It must never revive this instance's old writers.
            data = deepcopy(self._data)
            data.update(epoch_high_water=epoch, epoch_state='advancing')
            self._commit(data)
            try:
                for child in self._children.values():
                    child.advance_epoch(epoch)
                data = deepcopy(self._data)
                data['epoch_state'] = 'ready'
                self._commit(data)
            except BaseException:
                self._faulted = True
                raise
            return self.epoch_high_water
