"""T853 bounded archive reuse only; no original assets, live I/O, or SQL."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'gateway'))
from delayed_consumable_provider import ITEMS, profile

PATHS = {
    'pet': ('docs/evidence/t743-original-pet-items/pet-stat-consumables-source.json',
            'eedd532eada0a5b4714494495aa67c612411ae865fcf9f27266d23cece5f067e'),
    'delayed': ('docs/evidence/t846-delayed-source/delayed-consumables-source.json',
                '25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79'),
    'current': ('docs/evidence/t849-current-config-01.json',
                'dacee8afe73d1a5125163ac0bf6838170f77a4cabf4bbcc5226a990f05923902'),
}
data = {}
for key, (path, expected) in PATHS.items():
    raw = (ROOT / path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == expected, path
    data[key] = json.loads(raw)

rows = data['delayed']['accepted']
assert len(rows) == 56 and {r['item'] for r in rows} == set(ITEMS)
assert data['current']['complete'] and len(data['current']['comparisons']) == 56
assert all(r['matches'] for r in data['current']['comparisons'])
result = []
for row in rows:
    item, cfg = row['item'], row['configuration']
    assert row['client_row'][8] == '1'
    assert all(cfg[k] == 0 for k in ('require_level', 'require_type', 'require_value',
                                    'equip_type', 'duration_type'))
    assert cfg['restrict_type'] & ((1 << 4) | (1 << 7)) == 0
    assert row['effect'][0] == 1 and row['effect'][1] in (10, 11)
    assert 0 < row['effect'][2] <= 65535
    p = profile(item)
    assert p['target'] == 3 and p['configuration'] == cfg
    assert p['stat_index'] == row['effect'][1] and p['amount'] == row['effect'][2]
    assert p['client_delay_ms'] == row['client_delay_ms']
    result.append(dict(item=item, client_target_column8=1,
                       stat_index=p['stat_index'], amount=p['amount'],
                       client_delay_ms=p['client_delay_ms'],
                       restrict_type=cfg['restrict_type']))

report = dict(task='T853', kind='offline archive reuse, not live or original execution',
              source_baseline='eb13619', live_operations=0,
              archives={k: dict(path=v[0], sha256=v[1]) for k, v in PATHS.items()},
              candidate_count=len(rows), source_target_column8_values=[1],
              provider_target_before_extension=3,
              pet_extension_scope='own current active slots 0..2, status0',
              shared_delay_scope='same owner and item ID across character/pet targets',
              rows=result)
(ROOT / 'var/t853/scope-check.json').write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print('PASS: 56 archived target rows and trusted-provider scope; no new configuration query')
