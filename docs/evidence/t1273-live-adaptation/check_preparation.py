"""Finite disk-only consistency check; no driver imports or live operations."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'var/t1273'
index = json.loads((OUT / 'source-index.json').read_text())
for path, record in index.items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == record['sha256'], path
facts = json.loads((OUT / 'finite-observations.json').read_text())
assert facts['last_complete_epoch'] == 819
assert facts['full_snapshot_hp'] == 38331 < facts['tail_hp_floor'] == 38397
assert facts['tail_is_not_complete_snapshot'] is True and facts['selected_save_complete'] is True
assert [(x['option'], x['option_level']) for x in facts['protected_201'].values()] == [(2, 1), (4, 1)]
timer = facts['timer_formula_comparison']
assert timer['old_refined_limit_s'] == timer['actual_T1255_snapshot_gap_s'] + 5
assert timer['actual_type2_decrease'] < timer['old_refined_limit_s']
print(f'{len(index)} read-source fingerprints and bounded predecessor/timer distinctions verified; no product or live execution.')
