"""Root-only read observation of a fresh gateway after the fixed T312 close.

Does not restart, log in, send POSTs, or change the durable reward journal.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--root-fresh-process-attested', action='store_true')
    parser.add_argument('--loaded-gateway-commit', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    assert args.exclusive_root_lease and args.root_fresh_process_attested
    assert re.fullmatch('[0-9a-f]{40}', args.loaded_gateway_commit)
    spec = importlib.util.spec_from_file_location('fresh_swap_helpers',
        ROOT/'tests/browser/test_pet_pocket_swap_reentry_live.py')
    live = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(live)
    assert live.selection.commit() == args.loaded_gateway_commit
    loaded = live.observe.loaded_gateway_sources(args.loaded_gateway_commit)
    live.historical_retry_sources(live.pinned_retry_bridge())
    output = ROOT/args.output
    assert output.resolve().is_relative_to(ROOT/'var') and not output.exists()
    assert not any(p.is_symlink() for p in (output, *output.parents))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), live.helper.NoRedirect())
    url = live.ORIGIN+'/api/state'
    with opener.open(url, timeout=5) as response:
        assert response.status == 200 and response.geturl() == url
        raw = response.read(4*1024*1024+1)
    assert len(raw) <= 4*1024*1024
    state = json.loads(raw, object_pairs_hook=live.creation.unique_pairs)
    epoch = state['epoch']
    assert type(epoch) is int and epoch > 25
    live.base.fresh_start_preflight(state, epoch)
    journal = live.creation.read_regular(live.observe.JOURNAL, 1024*1024)
    data = json.loads(journal, object_pairs_hook=live.creation.unique_pairs)
    checked = live.observe.validate_journal(data)
    operation = live.base.journal_operation(data, epoch)
    assert live.digest(operation) == live.OPERATION_SHA
    result = dict(tool='T310 root fresh watermark', status='observed',
        observed_utc=datetime.now(timezone.utc).isoformat(), post_count=0,
        root_fresh_process_attested=True, loaded_gateway_commit=args.loaded_gateway_commit,
        loaded_gateway_sha256=loaded, state=state,
        journal=dict(journal_sha256=hashlib.sha256(journal).hexdigest(),
            epoch_high_water=checked['epoch_high_water'], tombstone=checked['tombstone'],
            operation_sha256=live.digest(operation)),
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limitation='Process ownership/source are root attestations; no game entry or new SQL observation.')
    assert live.selection.commit() == args.loaded_gateway_commit
    assert live.observe.loaded_gateway_sources(args.loaded_gateway_commit) == loaded
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x') as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(dict(status='observed', epoch=epoch, post_count=0)))


if __name__ == '__main__':
    main()
