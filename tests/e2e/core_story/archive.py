"""Read only s20c's isolated exports. No browser or live database connection."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.core_story import ledger, rules
from tests.e2e.story import archive
from tests.integration import audit


def compare():
    rules.sources()
    directory = ROOT/'var/items/s20c'

    def raw(name):
        path = directory/name
        assert path.resolve() == path and path.is_file()
        return path.read_bytes()

    def data(name):
        return json.loads(raw(name+'.json'))

    saved, rows, later = data('after'), data('ledger'), data('deaths')
    before, original, earlier = data('before'), data('before-ledger'), data('before-deaths')
    rules.same(before, saved)
    rules.same(original, rows)
    archive.grounds(earlier, later)
    sink = archive.Export(rows)
    audit.reconcile(saved, sink, read_accounts=sink.read)
    assert sink.checked
    report = data('report')
    rules.same(report['saved'], saved)
    events = report['events']
    progress = [json.loads(line) for line in raw('progress.jsonl').splitlines()]
    rules.same(archive.evidence(progress), archive.evidence(events))
    for key in ('charge', 'return', 'consumed', 'claimed', 'one receipt', 'refused', 'UI refused'):
        rules.same(ledger.active(events, key), ledger.active(progress, key))
    pre = archive.terminal(events, 'final', saved)
    ledger.verify(pre, before, original, earlier, 'final', cold=False)
    totals = ledger.verify(events, saved, rows, later, 'final', cold=True)
    rules.same(totals, report['totals'])
    required = ['training-kit', 'too-early-144', 'surrender-143', 'surrender-109', 'after-trial', 'relogin-0']
    required += [f'hunt-{k}-1' for k in rules.FIELDS]
    required += [f"review-{e['number']}-{e['mode']}-{e['version']}" for e in ledger.active(events, 'story review')]
    for name in required:
        assert raw(name+'.png').startswith(b'\x89PNG\r\n\x1a\n')
    return totals


if __name__ == '__main__':
    print(json.dumps(compare(), ensure_ascii=False, sort_keys=True))
