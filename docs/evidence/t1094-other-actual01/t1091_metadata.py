"""Existing root metadata reader with an explicit finite byte budget.

Bind this reader to the shared root envelope only after validating the frozen
lease metadata_max_bytes; both explicit and automatic cleanup use that binding.
No HTTP, authentication payload logging, retry or state mutation.
"""
import json
from live_owned_session import require

def metadata(path, offset, after_id, current, *, max_bytes=2097152):
    require(type(max_bytes) is int and 0 < max_bytes <= 16 * 1024 * 1024, 'Invalid finite metadata byte bound')
    size = path.stat().st_size
    require(0 <= offset <= size and size - offset <= max_bytes, 'Recovery metadata bound exceeded')
    with path.open('rb') as stream:
        stream.seek(offset)
        data = stream.read(size - offset)
    rows = []
    for line in data[:data.rfind(b'\n') + 1].splitlines():
        row = json.loads(line)
        if after_id < row['id'] <= current['last_event_id'] and row['type'] in ('phase', 'protocol', 'login_status'):
            require(row['bridge_ms'] <= current['bridge_ms'], 'Metadata exceeds current snapshot')
            rows.append({k: row[k] for k in ('id', 'type', 'epoch', 'bridge_ms', 'phase', 'retry', 'reason', 'attempt', 'stage', 'shape', 'result', 'direction', 'role', 'opcode', 'bytes') if k in row})
    return rows
