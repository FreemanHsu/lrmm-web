"""Offline root audit/archive of T436 actual first learning and SP allocation.

No network, credentials, game actions, database or journal access. --check-only
verifies archived immutable artifacts without reattesting later runtime/cache.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import check_first_skill_live as driver

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('t436-run-01', 't436-reentry-01')
RUN_SHA = '9f47fbff38626722e7ec18fdca75093e25aee50c1ecc2d007d7e53ba1f8083be'
check = driver.require
read = driver.base.read_regular


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    reports = {}
    result = {'scope': 'Actual single learning, single 3 SP allocation and normal saved reentry; not fault recovery, SQL or full skill coverage', 'reports': {}}
    for name in NAMES:
        folder = ROOT / ('docs/evidence' if args.check_only else 'var') / name
        raw = read(folder / 'report.json')
        r = json.loads(raw, object_pairs_hook=driver.entry.creation.unique_pairs)
        check(r['status'] == 'observed' and r['ended_offline'] and not r['errors']
              and r['source_hashes_stable'] and r['assets_stable']
              and r['actual_game_server'] and not r['synthetic_events'], 'Incomplete actual report')
        check(r['source_sha256_start'] == r['source_sha256_end']
              and r['commit_start'] == r['commit_end'], 'Source changed during execution')
        if not args.check_only:
            for path, expected in r['source_sha256_start'].items():
                blob = subprocess.run(['git', 'show', r['commit_start'] + ':' + path], cwd=ROOT, capture_output=True)
                data = blob.stdout if blob.returncode == 0 else read(ROOT / path)
                check(sha(data) == expected, 'Frozen source mismatch: ' + path)
            for path, expected in r['assets'].items():
                check(sha(read(ROOT / ('web/index.html' if path == '/' else 'web/' + path.lstrip('/')))) == expected, 'Actual HTTP asset mismatch')
        files = {'report.json': raw}
        for shot in r['screenshots']:
            data = read(folder / shot['file'])
            check(sha(data) == shot['sha256'], 'Screenshot changed')
            files[shot['file']] = data
        dest = ROOT / 'docs/evidence' / name
        if not args.check_only:
            dest.mkdir(exist_ok=False)
            for filename, data in files.items():
                (dest / filename).write_bytes(data)
                check(read(dest / filename) == data, 'Archive differs')
        reports[name] = r
        result['reports'][name] = dict(sha256=sha(raw), source_commit=r['commit_start'],
            loaded_gateway_commit=r['loaded_gateway_commit'], sources=len(r['source_sha256_start']),
            http_assets=len(r['assets']), screenshots=len(r['screenshots']), epoch=r['after_public']['epoch'])
    run, reentry = (reports[n] for n in NAMES)
    check(result['reports'][NAMES[0]]['sha256'] == RUN_SHA, 'Unique run changed')
    prior = json.loads(read(ROOT / driver.PRIOR))
    driver.prior_run(run, prior)
    check(reentry['selected_assets_saved'] and reentry['mode'] == 'reentry'
          and reentry['run_report_sha256'] == RUN_SHA
          and reentry['protected_full_rows'] == run['protected_full_rows']
          and [q['path'] for q in reentry['requests']] == [driver.LOGIN, driver.SELECT, driver.LOGOUT], 'Passive reentry differs')
    driver.reward.saved_reward(run['after_public'], reentry['after_public'])
    check(reentry['closes'] == [dict(epoch=reentry['after_public']['epoch'], complete=True, roles=['login', 'manager', 'zone'])], 'Incomplete reentry close')
    result.update(learning_request_id=run['learning_intent']['request_id'], allocation_request_id=run['allocation_intent']['request_id'],
        learning_cancel_zero_post=run['learn_cancel_zero_post'], allocation_cancel_zero_post=run['allocation_cancel_zero_post'],
        preserved_other_assets=True, selected_assets_saved=True, protected_old_characters_unchanged=True,
        final=dict(character='1707120702', map='057', cell=reentry['after_public']['player']['cell'], gold=9000, skill_points=2, skills=reentry['after_public']['skills']))
    output = ROOT / 'docs/evidence/t436-root-verification.json'
    if args.check_only:
        check(json.loads(read(output)) == result, 'Audit summary differs')
    else:
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
