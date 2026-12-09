"""Bounded synchronous JSON storage, not a business recovery protocol.

The owner supplies a fixed program path, never an HTTP-provided path, and a
pure, deterministic, idempotent schema validator returning a JSON value or
raising on invalid input. A validation-only callback returning None would
store JSON null; callbacks must return the validated value explicitly.
There is no retry, reset, deletion, network request or success inference here.
Only a missing file is empty; all other startup failures propagate.
"""
from contextlib import contextmanager
from copy import deepcopy
import fcntl
import json
import math
import os
from pathlib import Path
import stat
import uuid


MAX_BYTES = 65536


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('JSON store contains duplicate keys')
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError('JSON store contains a non-finite number')


def _json_types(value, active=None):
    """Reject coercions such as tuple -> array and integer keys -> strings."""
    kind = type(value)
    if value is None or kind in (str, bool, int):
        return
    if kind is float:
        if not math.isfinite(value):
            _reject_constant(value)
        return
    if kind not in (dict, list):
        raise ValueError('JSON store accepts only JSON values')
    active = set() if active is None else active
    if id(value) in active:
        raise ValueError('JSON store contains a cycle')
    active.add(id(value))
    try:
        if kind is dict:
            if any(type(key) is not str for key in value):
                raise ValueError('JSON store object keys must be strings')
            children = value.values()
        else:
            children = value
        for child in children:
            _json_types(child, active)
    finally:
        active.remove(id(value))


class AtomicJSONStore:
    """Locked compare-and-replace of a validated, isolated JSON value.

    value is a cached deep copy (None also represents an absent file). The CAS
    separately distinguishes absence from JSON null and compares original disk
    bytes, so schema normalization cannot hide an external change. A stale
    instance never adopts another writer's value. The owner must serialize its
    own business operations and must not interpret a new instance as recovery.

    Validation/size errors before storage leave the instance usable. Once a
    storage operation starts, any failure latches faulted, including a directory
    fsync failure after replacement. The old cached value then remains visible;
    it is not evidence that the disk still contains that value.
    """

    def __init__(self, path, validator, max_bytes=MAX_BYTES):
        if type(max_bytes) is not int or max_bytes < 1:
            raise ValueError('JSON store size limit must be a positive integer')
        if not callable(validator):
            raise ValueError('JSON store requires a schema validator')
        self._path = Path(os.path.abspath(os.fspath(path)))
        if self._path == Path('/') or not self._path.name:
            raise ValueError('JSON store path is invalid')
        self._validator = validator
        self._max_bytes = max_bytes
        self._faulted = False
        with self._locked_directory() as directory:
            self._expected, self._value = self._read(directory)

    @property
    def value(self):
        return deepcopy(self._value)

    @property
    def faulted(self):
        return self._faulted

    def _decode(self, raw):
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_pairs,
                           parse_constant=_reject_constant)
        _json_types(value)  # Also rejects exponent overflow, e.g. 1e999.
        return value

    def _encode(self, value):
        _json_types(value)
        encoder = json.JSONEncoder(ensure_ascii=True, allow_nan=False,
                                   sort_keys=True, separators=(',', ':'))
        data = bytearray()
        for part in encoder.iterencode(value):
            if len(data) + len(part) + 1 > self._max_bytes:
                raise ValueError('JSON store exceeds size limit')
            data.extend(part.encode('ascii'))
        data.extend(b'\n')
        return bytes(data)

    def _validated(self, value):
        # Do not give the validator the caller's containers, or retain its
        # containers: even a validator that returns a shared object is isolated.
        isolated = self._decode(self._encode(value))
        data = self._encode(self._validator(isolated))
        return self._decode(data), data

    @staticmethod
    def _regular(fd):
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('JSON store requires a single-link regular file')
        return info

    @contextmanager
    def _locked_directory(self):
        directory = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
        lock = None
        try:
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
                raise ValueError('JSON store is locked by another writer') from None
            yield directory
        finally:
            if lock is not None:
                os.close(lock)
            os.close(directory)

    def _read(self, directory):
        try:
            fd = os.open(self._path.name, os.O_RDONLY | os.O_NOFOLLOW
                         | os.O_NONBLOCK, dir_fd=directory)
        except FileNotFoundError:
            return None, None
        try:
            if self._regular(fd).st_size > self._max_bytes:
                raise ValueError('JSON store exceeds size limit')
            raw = bytearray()
            while len(raw) <= self._max_bytes:
                chunk = os.read(fd, self._max_bytes + 1 - len(raw))
                if not chunk:
                    break
                raw.extend(chunk)
            if len(raw) > self._max_bytes:
                raise ValueError('JSON store exceeds size limit')
        finally:
            os.close(fd)
        value, _ = self._validated(self._decode(raw))
        return bytes(raw), value

    def write(self, value):
        """Return only after file fsync, atomic replacement and directory fsync."""
        if self._faulted:
            raise ValueError('JSON store previously failed; further writes forbidden')
        new, data = self._validated(value)
        try:
            with self._locked_directory() as directory:
                current, _ = self._read(directory)
                if current != self._expected:
                    raise ValueError('JSON store changed since it was loaded')
                temporary = '.' + self._path.name + '.' + uuid.uuid4().hex + '.tmp'
                fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                             | os.O_NOFOLLOW, 0o600, dir_fd=directory)
                try:
                    try:
                        self._regular(fd)
                        os.fchmod(fd, 0o600)
                        remaining = memoryview(data)
                        while remaining:
                            count = os.write(fd, remaining)
                            if count <= 0:
                                raise OSError('JSON store write made no progress')
                            remaining = remaining[count:]
                        os.fsync(fd)
                    finally:
                        os.close(fd)
                    os.replace(temporary, self._path.name,
                               src_dir_fd=directory, dst_dir_fd=directory)
                    os.fsync(directory)
                finally:
                    try:
                        os.unlink(temporary, dir_fd=directory)
                    except FileNotFoundError:
                        pass
        except BaseException:
            self._faulted = True
            raise
        self._expected = data
        self._value = new
