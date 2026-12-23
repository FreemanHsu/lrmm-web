"""Build a self-contained local inspection page from the verified client 11 records."""
import argparse
import csv
import json
import os
from pathlib import Path

from matrix import HERE, catalog, check, evaluate, read_runs, render, unique


def snapshot():
    groups = catalog()
    target = json.loads((HERE/'target.json').read_text(), object_pairs_hook=unique)
    runs = list(read_runs(HERE))
    records = evaluate(groups, runs, target)
    for name, rows in groups.items():
        check((HERE/(name+'.tsv')).read_bytes() == render(rows), name+' is stale')
    with (HERE.parent/'review/legacy-decisions.tsv').open(encoding='utf8', newline='') as f:
        decisions = list(csv.DictReader(f, delimiter='\t'))
    check(len(decisions) == 63, 'check the approved legacy scope')
    with (HERE.parent/'review/scope-20261221.tsv').open(encoding='utf8', newline='') as f:
        added = list(csv.DictReader(f, delimiter='\t'))
    check({r['id'] for r in added} == {'K12','W12','W28','V06','V07','V10','W22'}, 'scope mismatch')
    for item in decisions + added:
        record = records[item['id']]
        check('decision' not in record, 'duplicate decision')
        record['decision'] = {k: item[k] for k in list(item)[1:9]}
    # Keep the run metadata once per session and omit the private workspace path.
    sessions = {}
    for name, run in runs:
        sessions[name] = {k:run[k] for k in ('date','channel','system','browser','commit','package','binary')}
        for row in run['rows']:
            records[row['id']].setdefault('samples', []).append(dict(run=name, **row))
    groups.pop('web')
    return dict(groups=groups, target=target, sessions=sessions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    destination = parser.parse_args().output
    check(destination.suffix == '.html', 'choose a new .html file')
    data = snapshot()
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    template = (HERE/'viewer.html.in').read_text(encoding='utf8')
    check(template.count('@@DATA@@') == 1, 'template marker')
    os.umask(0o077)
    with destination.open('x', encoding='utf8') as out:
        out.write(template.replace('@@DATA@@', text))
    print(len(data['sessions']), 'runs, last', max(data['sessions']))


if __name__ == '__main__':
    main()
