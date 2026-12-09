"""Root-only fixed skill25 SELECT checks; never enables casting by itself.

Import and --help are offline. Only explicit main execution reads credentials
or queries the root-owned console, with normal gateway-offline guards.
"""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
from check_enchant_result_save import offline

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'docs/evidence/t999-owner-cleanse-contract/source.json'
SOURCE_SHA = '13f1616d4e4b64949fae876302c1146f91030bd05530b20b62feccd7643bd94b'
QUERY_SOURCE = 'docs/evidence/t999-owner-cleanse-contract/deployment-query.json'
QUERY_SHA = '32fbd9c9b22ff8c7bd537cfbba0639f2747422b9c07f874de93c4725e3d15e0c'
_NAME_EXPECTED = [[25, 'E8A7A3E6AF92E69CAF', '7431313131313130',
                   '7431313131313130', 1]]
# The shared console transport accepts integer rows only. Root approved this
# exact numeric projection of T999's HEX columns, with BINARY byte equality:
# no case-insensitive collation, truncation, NULL normalization to success, or
# arbitrary caller-provided SQL. The original archived query stays untouched.
NAME_SQL = (
    'SELECT COALESCE(skillIndex,-1),'
    "COALESCE(CAST(HEX(name) AS BINARY)=CAST('E8A7A3E6AF92E69CAF' AS BINARY),-1),"
    "COALESCE(CAST(HEX(targetClass) AS BINARY)=CAST('7431313131313130' AS BINARY),-1),"
    "COALESCE(CAST(HEX(pkTargetClass) AS BINARY)=CAST('7431313131313130' AS BINARY),-1),"
    '(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=25) '
    'FROM S_Data.s_SkillProperty WHERE skillIndex=25 LIMIT 2;')


def contract():
    """Load the exact original source/query pair; no deployment inspection."""
    values = []
    for name, digest in ((SOURCE, SOURCE_SHA), (QUERY_SOURCE, QUERY_SHA)):
        raw = (ROOT / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('Original skill25 contract changed')
        values.append(json.loads(raw))
    original = values[1]
    if (values[0]['deployment_query'] != original
            or original['name_expected'] != _NAME_EXPECTED):
        raise ValueError('Original skill25 name contract changed')
    return original


def _exact_integer_rows(rows, expected):
    return (type(rows) is list and len(rows) == len(expected)
            and all(type(row) is list and len(row) == len(wanted)
                    and all(type(value) is int for value in row)
                    for row, wanted in zip(rows, expected))
            and rows == expected)


def matches(rows):
    """Require all 3x25 Data/Property/count/mask/learning integer fields."""
    return _exact_integer_rows(rows, contract()['expected'])


def name_matches(rows):
    """Require the one exact name/mask equality row and unique Property."""
    contract()
    return _exact_integer_rows(rows, [[25, 1, 1, 1, 1]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup-doc', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--expected-epoch', required=True, type=int)
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT / 'var') or out.exists():
        parser.error('Fresh output under repository var required')
    if args.expected_epoch < 0:
        parser.error('Nonnegative expected epoch required')
    original = contract()
    queries = (original['sql'], NAME_SQL)
    paths = ('tools/check_owner_cleanse_configuration.py',
             'tools/owned_console_query.py', 'tools/check_starter_reward_save.py',
             'tools/check_inventory_save.py', 'tools/check_enchant_result_save.py',
             'gateway/owner_cleanse_profiles.py', 'gateway/owner_cleanse_codec.py',
             SOURCE, QUERY_SOURCE)

    def source_hashes():
        return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                for name in paths}

    # Guard before any credential access. Repeated below after each query;
    # the first query's post-guard is also the second query's pre-guard.
    offline(args.expected_epoch)
    hashes = source_hashes()
    report = dict(
        read_only=True, actual_game_server=False, query=queries[0],
        name_query=queries[1], original_name_query=original['name_sql'],
        expected_original=original['expected'],
        original_name_expected=original['name_expected'],
        name_expected=[[25, 1, 1, 1, 1]],
        source_commit=subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        source_sha256=hashes, observed_at_utc=datetime.now(timezone.utc).isoformat(),
        complete=False, console_logged_out=False, checks=[],
        limits=['Current DB configuration only; not runtime memory or fresh learned permission.',
                'Skill25 self/owned active pet candidates only; no game or save changes.',
                'Name/masks use exact BINARY HEX equality for integer-only transport.'])
    try:
        credentials = load_credentials(args.setup_doc)
        for label, query, validator in (('configuration', queries[0], matches),
                                        ('name', queries[1], name_matches)):
            report['console_logged_out'] = False
            result = run_fixed_query(credentials, query, allowed_queries=queries)
            rows = result.get('tabular_rows', [])
            logged_out = result.get('console_logged_out') is True
            report['checks'].append(dict(check=label, rows=rows,
                                         console_logged_out=logged_out,
                                         matches=validator(rows)))
            report['console_logged_out'] = logged_out
            offline(args.expected_epoch)
            if not logged_out or not report['checks'][-1]['matches']:
                break
        report['complete'] = (len(report['checks']) == 2
                              and all(item['console_logged_out'] and item['matches']
                                      for item in report['checks']))
    except Exception as error:
        report['error_type'] = type(error).__name__
    report['source_hashes_stable'] = hashes == source_hashes()
    report['complete'] = report['complete'] and report['source_hashes_stable']
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x') as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in
                      ('complete', 'console_logged_out', 'source_hashes_stable')}))
    return 0 if report['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
