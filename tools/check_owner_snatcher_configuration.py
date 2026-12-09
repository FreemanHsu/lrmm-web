"""Root-only fixed read-only skill5 configuration; never enables casting alone."""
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
SOURCE = 'docs/evidence/t991-owner-snatcher-contract/source.json'
SOURCE_SHA = '3b65e25694770ad55df70417187cae18ff42bc820ffa3db555c473095ef41ac1'


def contract():
    raw = (ROOT / SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('Original skill5 contract changed')
    return json.loads(raw)['deployment_query']


def matches(rows):
    expected = contract()['expected']
    return (type(rows) is list and len(rows) == 7
            and all(type(row) is list and len(row) == 25
                    and all(type(value) is int for value in row) for row in rows)
            and rows == expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup-doc', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--expected-epoch', required=True, type=int)
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT / 'var') or out.exists():
        parser.error('Fresh output under repository var required')
    original = contract()
    query = original['sql']
    offline(args.expected_epoch)
    paths = ('tools/check_owner_snatcher_configuration.py',
             'tools/owned_console_query.py', 'tools/check_starter_reward_save.py',
             'tools/check_inventory_save.py', 'tools/check_enchant_result_save.py',
             SOURCE)

    def source_hashes():
        return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                for name in paths}

    hashes = source_hashes()
    report = dict(
        read_only=True, actual_game_server=False, query=query,
        expected_original=original['expected'],
        source_commit=subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        source_sha256=hashes, observed_at_utc=datetime.now(timezone.utc).isoformat(),
        complete=False, console_logged_out=False,
        limits=['Current DB configuration only; not runtime memory or fresh learned permission.',
                'Only skill5 owner/monster planned; no game or save changes.'])
    try:
        result = run_fixed_query(load_credentials(args.setup_doc), query,
                                 allowed_queries=(query,))
        report.update(rows=result.get('tabular_rows', []),
                      console_logged_out=result['console_logged_out'],
                      diagnostic=result.get('diagnostic'))
        offline(args.expected_epoch)
        report['complete'] = (report['console_logged_out'] is True
                              and matches(report['rows']))
    except Exception as error:
        report['error_type'] = type(error).__name__
    report['source_hashes_stable'] = hashes == source_hashes()
    report['complete'] = report['complete'] and report['source_hashes_stable']
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in
                      ('complete', 'console_logged_out', 'source_hashes_stable')}))
    return 0 if report['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
