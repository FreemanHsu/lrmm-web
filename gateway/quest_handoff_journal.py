"""Bounded local tree-handoff history; no transport or hidden-save inference.

The host authenticates identity/baseline, owns the shared A7 channel and calls
mark only inside its actual write guard. This journal never resumes a sender.
One directory belongs to one trusted deployment/account, never an HTTP path.
Startup failures propagate; runtime storage failures latch. Cached records are
diagnostics after a fault, not evidence of the current disk contents.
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

from durable_json_store import AtomicJSONStore
from quest_handoff import TreeHandoffIntent


SCHEMA = 'lrmm-tree-handoff-journal-v1'
PROFILE = 'npc251-tree-handoff-v1'
JOURNAL_FILE = 'journal.json'
MAX_COUNTER = 2 ** 53 - 1
MAX_CHARACTERS = 64
MAX_RECORDS = 16
MAX_BYTES = 8 * 1024 * 1024
MAX_BASELINE_BYTES = 64 * 1024
RESERVE_BYTES = 32 * 1024
MAX_REASON = 160
_ENVELOPE = {'epoch', 'request_id', 'npc_key', 'expected_resource',
             'revision', 'baseline_digest'}
_RECORD = {'identity', 'envelope', 'context', 'baseline', 'receipt',
           'delivery', 'reason', 'revision', 'raw'}


def _keys(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError('Tree journal requires exact object fields')


def _uint(value, maximum=MAX_COUNTER):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('Tree journal integer outside bounds')


def _json(value, depth=0, budget=None):
    """Bound recursion before copying/encoding; bool is JSON, never an int."""
    budget = [70000] if budget is None else budget
    budget[0] -= 1
    if depth > 24 or budget[0] < 0:
        raise ValueError('Tree journal JSON exceeds bounds')
    kind = type(value)
    if value is None or kind is bool:
        return
    if kind is int:
        if not -MAX_COUNTER <= value <= MAX_COUNTER:
            raise ValueError('Tree journal JSON integer outside bounds')
        return
    if kind is str and len(value) <= MAX_BASELINE_BYTES:
        return
    if kind is dict and len(value) <= 65536:
        if any(type(k) is not str or len(k) > MAX_BASELINE_BYTES for k in value):
            raise ValueError('Invalid tree journal JSON key')
        children = value.values()
    elif kind is list and len(value) <= 65536:
        children = value
    else:
        raise ValueError('Tree journal requires strict native JSON')
    for child in children:
        _json(child, depth + 1, budget)


def _canonical(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False,
                      sort_keys=True, separators=(',', ':'))


def _identity(value):
    _keys(value, ('slot', 'name', 'type'))
    _uint(value['slot'], 2)
    _uint(value['type'], 255)
    if type(value['name']) is not str or not 1 <= len(value['name']) <= 24:
        raise ValueError('Invalid tree journal character name')
    return deepcopy(value)


def _key(identity):
    return hashlib.sha256(_canonical(_identity(identity)).encode('ascii')).hexdigest()


def _request_id(value):
    if (type(value) is not str or re.fullmatch(
            r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', value) is None):
        raise ValueError('Tree journal requires a canonical UUID')


def _envelope(value):
    _keys(value, _ENVELOPE)
    _request_id(value['request_id'])
    _uint(value['epoch'])
    _uint(value['revision'])
    if type(value['expected_resource']) is not int or value['expected_resource'] != 251:
        raise ValueError('Tree journal requires NPC resource251')
    if (type(value['npc_key']) is not str or re.fullmatch(
            r'5:(?:[0-9]|[1-5][0-9]|6[0-3])', value['npc_key']) is None):
        raise ValueError('Invalid tree journal NPC key')
    if (type(value['baseline_digest']) is not str
            or re.fullmatch('[0-9a-f]{64}', value['baseline_digest']) is None):
        raise ValueError('Invalid tree journal baseline digest')
    return deepcopy(value)


def _context(value, envelope):
    _keys(value, ('entry_generation', 'map', 'npc_id', 'npc_cell'))
    _uint(value['entry_generation'])
    _uint(value['npc_id'], 63)
    if (type(value['map']) is not str or value['map'] != '017'
            or envelope['npc_key'] != f"5:{value['npc_id']}"):
        raise ValueError('Tree journal NPC context mismatch')
    if type(value['npc_cell']) is not list or len(value['npc_cell']) != 2:
        raise ValueError('Invalid tree journal NPC cell')
    for coordinate in value['npc_cell']:
        _uint(coordinate, 255)
    return deepcopy(value)


def _baseline(value, envelope):
    if type(value) is not dict:
        raise ValueError('Tree journal baseline must be an object')
    _json(value)
    raw = _canonical(value).encode('ascii')
    if (len(raw) > MAX_BASELINE_BYTES
            or hashlib.sha256(raw).hexdigest() != envelope['baseline_digest']):
        raise ValueError('Tree journal baseline size or digest mismatch')
    return deepcopy(value)


def _reason(value):
    if type(value) is not str or not 1 <= len(value) <= MAX_REASON:
        raise ValueError('Invalid tree journal reason')


def _model(record, *, marked=True):
    receipt = record['receipt']
    use = TreeHandoffIntent(record['envelope']['request_id'],
                           npc=record['context']['npc_id'],
                           sequence=receipt['initial_sequence'])
    if marked and record['delivery'] == 'may_have_sent':
        use.mark_write_started(sequence=receipt['write_sequence'])
    return use


def _reply(use, raw, sequence, status):
    if not isinstance(raw, (bytes, bytearray)) or not 4 <= len(raw) <= 1000:
        raise ValueError('Invalid tree journal raw A7')
    _uint(sequence)
    if raw[0] != 0xa7 or use.observe(raw, sequence=sequence) != status:
        raise ValueError('Tree journal A7 does not prove the claimed receipt')


def _allocation(record):
    # An immutable prepared-form size, allowing the largest revision width.
    # Keep the full 32KiB for raw hex PLUS ensure_ascii receipt expansion.
    prepared = dict(record, delivery='prepared', reason=None, raw=None,
                    revision=MAX_COUNTER, receipt=_model(record, marked=False).public())
    return len(_canonical(prepared)) + RESERVE_BYTES


def _budget(data):
    # Charge the final counter widths once. Charging the current widths plus
    # fixed padding would grow the budget again at 9 -> 10 despite reserving
    # that byte already, and could fault a mark at the exact capacity limit.
    maximum_counters = dict(data, revision=MAX_COUNTER, epoch_high_water=MAX_COUNTER)
    size = len(_canonical(maximum_counters)) + 1
    for character in data['characters'].values():
        pending = [r for r in character['records'] if r['receipt']['status'] == 'pending']
        if pending and character['tombstone'] is None:
            size += 34  # JSON null -> canonical 36-character UUID string.
        for record in pending:
            size += max(0, _allocation(record) - len(_canonical(record)))
    return size


def _validate(data):
    _keys(data, ('schema', 'profile', 'revision', 'epoch_high_water', 'characters'))
    if data['schema'] != SCHEMA or data['profile'] != PROFILE:
        raise ValueError('Unsupported tree journal schema/profile')
    _uint(data['revision'])
    _uint(data['epoch_high_water'])
    characters = data['characters']
    if type(characters) is not dict or len(characters) > MAX_CHARACTERS:
        raise ValueError('Tree journal character capacity exceeded')
    for key, character in characters.items():
        _keys(character, ('identity', 'records', 'tombstone'))
        identity = _identity(character['identity'])
        if type(key) is not str or key != _key(identity):
            raise ValueError('Tree journal namespace identity mismatch')
        records = character['records']
        if type(records) is not list or not 1 <= len(records) <= MAX_RECORDS:
            raise ValueError('Tree journal record capacity exceeded')
        ids, marked, pending = set(), [], 0
        for record in records:
            _keys(record, _RECORD)
            if _canonical(_identity(record['identity'])) != _canonical(identity):
                raise ValueError('Tree journal record identity mismatch')
            envelope = _envelope(record['envelope'])
            _context(record['context'], envelope)
            _baseline(record['baseline'], envelope)
            rid = envelope['request_id']
            if rid in ids or envelope['epoch'] > data['epoch_high_water']:
                raise ValueError('Tree journal duplicate ID or future epoch')
            ids.add(rid)
            _uint(record['revision'])
            if not 1 <= record['revision'] <= data['revision']:
                raise ValueError('Tree journal invalid record revision')
            if (type(record['delivery']) is not str
                    or record['delivery'] not in ('prepared', 'not_sent', 'may_have_sent')):
                raise ValueError('Invalid tree journal delivery')
            receipt = record['receipt']
            _keys(receipt, ('kind', 'request_id', 'quest', 'npc', 'resource', 'choice',
                            'status', 'may_have_sent', 'initial_sequence', 'write_sequence',
                            'observed', 'hidden_count', 'hidden_write_verified',
                            'persistence_verified'))
            _json(receipt)
            use = _model(record)
            status = receipt.get('status')
            if status == 'pending':
                pending += 1
                if record['delivery'] == 'not_sent' or record['reason'] is not None or record['raw'] is not None:
                    raise ValueError('Invalid pending tree journal record')
            elif status == 'unconfirmed':
                _reason(record['reason'])
                if record['delivery'] == 'prepared' or record['raw'] is not None:
                    raise ValueError('Invalid sealed tree journal record')
                use.finish()
            elif status in ('reply_observed', 'unexpected_reply'):
                _reason(record['reason'])
                raw = record['raw']
                _keys(raw, ('hex', 'sequence'))
                if (record['delivery'] != 'may_have_sent' or type(raw['hex']) is not str
                        or re.fullmatch(r'(?:[0-9a-f]{2}){4,1000}', raw['hex']) is None):
                    raise ValueError('Invalid stored tree journal reply')
                _reply(use, bytes.fromhex(raw['hex']), raw['sequence'], status)
            else:
                raise ValueError('Invalid tree journal receipt status')
            if _canonical(receipt) != _canonical(use.public()):
                raise ValueError('Tree journal receipt differs from reconstructed evidence')
            if len(_canonical(record)) > _allocation(record):
                raise ValueError('Tree journal record exceeded reserved terminal space')
            if record['delivery'] == 'may_have_sent':
                marked.append(rid)
        if pending > 1 or len(marked) > 1 or character['tombstone'] != (marked[0] if marked else None):
            raise ValueError('Tree journal tombstone or pending invariant violated')
    if _budget(data) > MAX_BYTES:
        raise ValueError('Tree journal reserved capacity exceeded')
    return deepcopy(data)


@contextmanager
def _directory(path):
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        yield fd
    finally:
        os.close(fd)


def _owned(info, *, directory=False):
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if (not expected(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o022
            or not directory and info.st_nlink != 1):
        raise ValueError('Tree journal requires owned non-shared regular storage')


class QuestHandoffJournal:
    def __init__(self, directory):
        self._lock = RLock()
        self._faulted = False
        self._uncertain_mark = None
        self._files = {}
        self._directory = Path(os.path.abspath(os.fspath(directory)))
        if self._directory == Path('/'):
            raise ValueError('Invalid tree journal directory')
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
        self._check_layout(required=not created)
        self._store = AtomicJSONStore(self._directory / JOURNAL_FILE, _validate, max_bytes=MAX_BYTES)
        self._data = self._store.value
        if created:
            if self._data is not None:
                raise ValueError('Unexpected tree journal during initialization')
            self._data = dict(schema=SCHEMA, profile=PROFILE, revision=0,
                              epoch_high_water=0, characters={})
            self._store.write(self._data)
        elif self._data is None:
            raise ValueError('Existing tree journal directory has no journal')
        self._check_layout(accept_write=created)
        self._loaded = {(key, r['envelope']['request_id'])
                        for key, c in self._data['characters'].items() for r in c['records']}
        recovered = deepcopy(self._data)
        changed = []
        for key, character in recovered['characters'].items():
            for record in character['records']:
                if record['receipt']['status'] != 'pending':
                    continue
                use = _model(record)
                use.finish()
                record['receipt'] = use.public()
                if record['delivery'] == 'prepared':
                    record.update(delivery='not_sent', reason='restart_before_write')
                else:
                    record['reason'] = 'restart_after_maybe_write'
                changed.append((key, record['envelope']['request_id']))
        if changed:
            self._commit(recovered, changed)

    @property
    def faulted(self):
        return self._faulted or self._store.faulted

    @property
    def epoch_high_water(self):
        return self._data['epoch_high_water']

    @property
    def revision(self):
        return self._data['revision']

    def _check_layout(self, *, required=True, accept_write=False):
        with _directory(self._directory) as fd:
            info = os.fstat(fd)
            _owned(info, directory=True)
            if (info.st_dev, info.st_ino) != self._directory_id:
                raise ValueError('Tree journal directory was replaced')
            names = set(os.listdir(fd))
            if (names - {JOURNAL_FILE, '.' + JOURNAL_FILE + '.lock'}
                    or required and JOURNAL_FILE not in names):
                raise ValueError('Unexpected or missing tree journal file')
            for name in names:
                info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                _owned(info)
                file_id = (info.st_dev, info.st_ino)
                if (name in self._files and self._files[name] != file_id
                        and not (accept_write and name == JOURNAL_FILE)):
                    raise ValueError('Tree journal file was replaced')
                self._files[name] = file_id
            if set(self._files) - names:
                raise ValueError('Tree journal storage file was removed')

    def _available(self):
        if self.faulted:
            raise ValueError('Tree journal storage fault; mutations forbidden')

    @staticmethod
    def _find(data, key, request_id):
        character = data['characters'].get(key)
        return next((r for r in ([] if character is None else character['records'])
                     if r['envelope']['request_id'] == request_id), None)

    def _commit(self, data, changed=()):
        self._available()
        if self.revision == MAX_COUNTER:
            self._faulted = True
            raise ValueError('Tree journal revision exhausted')
        data['revision'] = self.revision + 1
        for key, rid in changed:
            self._find(data, key, rid)['revision'] = data['revision']
        try:
            self._check_layout()
            self._store.write(data)
            self._check_layout(accept_write=True)
        except BaseException:
            self._faulted = True
            raise
        self._data = data

    def _view(self, key, record):
        result = deepcopy(record)
        rid = record['envelope']['request_id']
        if self._uncertain_mark is not None and self._uncertain_mark[:2] == (key, rid):
            use = _model(record, marked=False)
            use.mark_write_started(sequence=self._uncertain_mark[2])
            use.finish()
            result.update(delivery='may_have_sent', reason='storage_unavailable', receipt=use.public())
        elif self.faulted and record['delivery'] == 'may_have_sent' and record['receipt']['status'] == 'pending':
            use = _model(record)
            use.finish()
            result.update(reason='storage_unavailable', receipt=use.public())
        result.update(prior_session=(key, rid) in self._loaded,
                      storage_fault=self.faulted, journal_revision=self.revision)
        return result

    def records(self, identity):
        with self._lock:
            key = _key(identity)
            character = self._data['characters'].get(key)
            return [self._view(key, r) for r in ([] if character is None else character['records'])]

    def lookup(self, identity, request_id, envelope=None):
        with self._lock:
            key = _key(identity)
            _request_id(request_id)
            if envelope is not None:
                envelope = _envelope(envelope)
                if envelope['request_id'] != request_id:
                    raise ValueError('Tree journal lookup ID mismatch')
            record = self._find(self._data, key, request_id)
            if record is None:
                return None
            if envelope is not None and _canonical(envelope) != _canonical(record['envelope']):
                raise ValueError('Tree journal request ID reused with different envelope')
            return self._view(key, record)

    def advance_epoch(self, epoch):
        with self._lock:
            self._available()
            _uint(epoch)
            if epoch < self.epoch_high_water:
                raise ValueError('Tree journal epoch cannot regress')
            if epoch != self.epoch_high_water:
                data = deepcopy(self._data)
                data['epoch_high_water'] = epoch
                self._commit(data)
            return self.epoch_high_water

    def prepare(self, identity, envelope, *, context, baseline, sequence):
        with self._lock:
            identity, envelope = _identity(identity), _envelope(envelope)
            old = self.lookup(identity, envelope['request_id'], envelope)
            if old is not None:
                return old
            self._available()
            context, baseline = _context(context, envelope), _baseline(baseline, envelope)
            _uint(sequence)
            if envelope['epoch'] != self.epoch_high_water:
                raise ValueError('Tree journal prepare requires current durable epoch')
            key = _key(identity)
            character = self._data['characters'].get(key)
            if character is not None:
                if character['tombstone'] is not None:
                    raise ValueError('Tree handoff profile already may have been sent')
                if len(character['records']) >= MAX_RECORDS:
                    raise ValueError('Tree journal record capacity reached')
                if any(r['receipt']['status'] == 'pending' for r in character['records']):
                    raise ValueError('Tree journal character already has a pending record')
            elif len(self._data['characters']) >= MAX_CHARACTERS:
                raise ValueError('Tree journal character capacity reached')
            record = dict(identity=identity, envelope=envelope, context=context, baseline=baseline,
                          receipt=TreeHandoffIntent(envelope['request_id'], npc=context['npc_id'],
                                                    sequence=sequence).public(),
                          delivery='prepared', reason=None, revision=self.revision + 1, raw=None)
            data = deepcopy(self._data)
            if key not in data['characters']:
                data['characters'][key] = dict(identity=identity, records=[], tombstone=None)
            data['characters'][key]['records'].append(record)
            if _budget(data) > MAX_BYTES:
                raise ValueError('Tree journal cannot reserve terminal capacity')
            self._commit(data, [(key, envelope['request_id'])])
            return self.lookup(identity, envelope['request_id'])

    def mark_may_have_sent(self, identity, request_id, *, sequence):
        with self._lock:
            self._available()
            key = _key(identity)
            _request_id(request_id)
            _uint(sequence)
            record = self._find(self._data, key, request_id)
            if (record is None or (key, request_id) in self._loaded
                    or record['delivery'] != 'prepared' or record['receipt']['status'] != 'pending'
                    or record['envelope']['epoch'] != self.epoch_high_water
                    or self._data['characters'][key]['tombstone'] is not None):
                raise ValueError('Only a current new prepared tree request can be marked')
            use = _model(record)
            use.mark_write_started(sequence=sequence)
            data = deepcopy(self._data)
            changed = self._find(data, key, request_id)
            changed.update(delivery='may_have_sent', receipt=use.public())
            data['characters'][key]['tombstone'] = request_id
            try:
                self._commit(data, [(key, request_id)])
            except BaseException:
                self._uncertain_mark = (key, request_id, sequence)
                raise
            return self.lookup(identity, request_id)

    def finish(self, identity, request_id, *, status='unconfirmed', reason, raw=None, sequence=None):
        with self._lock:
            key = _key(identity)
            _request_id(request_id)
            record = self._find(self._data, key, request_id)
            if record is None:
                raise ValueError('Unknown tree journal request ID')
            if record['receipt']['status'] != 'pending':
                return self._view(key, record)
            self._available()
            _reason(reason)
            if type(status) is not str or status not in ('unconfirmed', 'reply_observed', 'unexpected_reply'):
                raise ValueError('Invalid tree journal terminal status')
            use = _model(record)
            observation = None
            delivery = record['delivery']
            if status == 'unconfirmed':
                if raw is not None or sequence is not None:
                    raise ValueError('Unconfirmed tree receipt cannot carry reply evidence')
                use.finish()
                if delivery == 'prepared':
                    delivery = 'not_sent'
            else:
                if delivery != 'may_have_sent':
                    raise ValueError('Unsent tree request cannot have a reply receipt')
                _reply(use, raw, sequence, status)
                observation = dict(hex=bytes(raw).hex(), sequence=sequence)
            data = deepcopy(self._data)
            changed = self._find(data, key, request_id)
            changed.update(delivery=delivery, reason=reason, raw=observation, receipt=use.public())
            self._commit(data, [(key, request_id)])
            return self.lookup(identity, request_id)
