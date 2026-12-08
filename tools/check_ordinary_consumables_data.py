"""Root-only fixed read-only configuration check for the T683 ten-item family.

One existing private console invocation; no character/account/save query, no
writes, no game connection. Secret loading and console transport are reused.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from consumable_profiles import consumable_profiles
from check_inventory_save import load_credentials, run_console

IDS = '3704,3705,8101,8127,8143,8144,8205,8344,8345,9391'
QUERY = (
    'SELECT item_idx,effective_type,effective_sub_type,effective_value '
    'FROM S_Data.s_ItemEffectiveData WHERE item_idx IN (' + IDS + ') '
    'ORDER BY item_idx,effective_type,effective_sub_type,effective_value; '
    'SELECT idx,type,maxCnt,require_level,require_type,require_value,equip_type,duration_type,restrict_type '
    'FROM S_Data.s_item WHERE idx IN (' + IDS + ') ORDER BY idx;'
)
FIELDS = ('idx', 'type', 'maxCnt', 'require_level', 'require_type',
          'require_value', 'equip_type', 'duration_type', 'restrict_type')


def compare(rows):
    if not isinstance(rows, list) or any(not isinstance(r, list) or len(r) not in (4, 9)
        or any(type(n) is not int for n in r) or r[0] not in map(int, IDS.split(',')) for r in rows):
        raise ValueError('Unexpected configuration rows')
    effects = [r for r in rows if len(r) == 4]
    items = [r for r in rows if len(r) == 9]
    results = []
    for p in consumable_profiles():
        if p['item'] not in map(int,IDS.split(',')):
            continue  # This historical fixed query still checks only its ten IDs.
        i, e = p['item'], p['effect']
        actual_effects = [r for r in effects if r[0] == i]
        actual_items = [r for r in items if r[0] == i]
        wanted_effects = [[i, e['effective_type'], e['effective_sub_type'], e['effective_value']]]
        wanted_items = [[p['configuration'][f] for f in FIELDS]]
        results.append(dict(item=i, matches=actual_effects == wanted_effects and actual_items == wanted_items,
                            effects=actual_effects, configuration=actual_items))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup-doc', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--purchase-family', action='store_true', help='Check the same ten IDs full22 purchase generation fields instead of use effects')
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT / 'var') or out.exists():
        parser.error('Output must be a fresh file under repository var/')
    query = QUERY
    compare_rows = compare
    if args.purchase_family:
        from research_ordinary_purchase_family import current_configuration_query, compare_current_configuration
        query, compare_rows = current_configuration_query(), compare_current_configuration
    sources = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in (
        'tools/check_ordinary_consumables_data.py', 'tools/check_inventory_save.py',
        'gateway/consumable_profiles.py', 'gateway/ordinary_purchase_family.py',
        'tools/research_ordinary_purchase_family.py')}
    result = run_console({**load_credentials(args.setup_doc), 'query': query, 'logout_existing': True})
    checks = compare_rows(result['tabular_rows'])
    matches = checks['matches'] if args.purchase_family else all(r['matches'] for r in checks)
    report = dict(read_only=True, purpose='purchase_full22' if args.purchase_family else 'consumable_effects', query=query, observed_at_utc=datetime.now(timezone.utc).isoformat(),
                  commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  source_sha256=sources, console_logged_out=result['console_logged_out'],
                  comparisons=checks, matches=matches,
                  actual_game_server=False, limitations=['Database configuration only; not loaded-memory or actual item-use evidence'])
    assert all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in sources.items())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'matches': report['matches'], 'items': len(checks['configuration_by_item']) if args.purchase_family else len(checks),
                      'console_logged_out': report['console_logged_out'], 'report': str(out)}))


if __name__ == '__main__':
    main()
