"""Fixed T1006 offline evidence review only; no external service calls."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_pet_stat_selected_save as probe

hashes = probe.active_source_hashes()
reference = probe.active_archive_reference(hashes)
packet_checks = []
for name in ('t995-snatcher-actual05', 't995-snatcher-observe01'):
    directory = ROOT / 'docs/evidence' / name
    report = json.loads(gzip.decompress((directory / 'report.json.gz').read_bytes()))
    raw = gzip.decompress((directory / 'packets.ndjson.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest() == report['raw_sha256']
    packets = [json.loads(line) for line in raw.splitlines()]
    originals = []
    for index, packet in enumerate(packets, 1):
        body = bytes.fromhex(packet['data'])
        if len(body) != 121 or body[:2] != b'\x67\x00':
            continue
        record = body[1:]
        slot = record[1]
        assert slot in (0, 1, 2)
        resource = int.from_bytes(record[2:4], 'little')
        assert resource == probe.ACTIVE_RESOURCES[slot]
        originals.append(dict(line=index, epoch=packet['epoch'], slot=slot,
            resource=resource, hp=int.from_bytes(record[82:84], 'little'),
            mp=int.from_bytes(record[84:86], 'little'),
            original67_sha256=hashlib.sha256(record).hexdigest()))
    if name == 't995-snatcher-observe01':
        assert len(originals) == 6
        for label, epoch in (('fresh_entry', 644), ('recovered', 645)):
            selected = next(s for s in reference['snapshots'] if s['step'] == label)['selected']
            for pet in selected:
                matches = [p for p in originals if p['epoch'] == epoch and p['slot'] == pet['slot']]
                assert len(matches) == 1 and matches[0]['original67_sha256'] == pet['original67_sha256']
    else:
        # actual05 packet capture starts later; origin67 lives in its pinned snapshots.
        assert originals == []
    packet_checks.append(dict(archive=name, packets=len(packets), raw_sha256=report['raw_sha256'],
        compressed_sha256=hashlib.sha256((directory / 'packets.ndjson.gz').read_bytes()).hexdigest(),
        active_original67=originals))
schema = json.loads((ROOT / 'docs/evidence/t928-pet19-actual02/selected-save-01.json').read_text())
assert schema['complete'] and schema['console_logged_out'] and schema['source_hashes_stable']
assert schema['rows'] == schema['expected']
for name in probe.ACTIVE_COLUMNS[:7]:
    assert ('p.' + name in schema['query'] or 'h.' + name in schema['query'])
assert [r[6] for r in schema['rows'] if r[4] == 0] == [543, 2035, 2034]
print(json.dumps(dict(task='T1006', offline_only=True, database_queried=False,
    source_sha256=hashes, archive_reference=reference, packet_checks=packet_checks,
    prior_selected_schema_observed=True, query=probe.ACTIVE_QUERY,
    query_sha256=hashlib.sha256(probe.ACTIVE_QUERY.encode()).hexdigest(),
    limits=['No current offline attestation or DB value was obtained.',
            'Only six observer original67 packets matched; actual05 origin67 is pinned snapshot evidence.',
            'HP/MP rollback, runtime clamp execution and complete save remain unproven.']), indent=2))
