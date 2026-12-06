"""T211 root-only fixed NPC383 disk/config observation, before gateway restart.

Two console reads, optionally a third same-image check. No game packet, SQL
write, arbitrary query, retries, process control, or loaded-Lua claim.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re

from check_created_character_save import (
    SafeParser, require, sha, source_digest, no_symlink, validate_output,
    require_offline, offline_state, total_deadline, TOTAL_TIMEOUT_SECONDS,
)
from check_inventory_save import load_credentials, run_console
from research_starter_npc_binding import reference_files, digest, REFERENCE, MANIFEST_FILE_SHA

ROOT = Path(__file__).resolve().parents[1]
QUERY = 'SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE idx=383;'
EXPECTED_NPC = [383, 51, 130, 134, 151]
GATEWAY_PID = 31196
LOADED_COMMIT = '665360d'
ZONE_SHA = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
EXPECTED_ROOTS = frozenset(('/root/mm2/server/zones-a/script', '/root/mm2/server/zones-b/script'))
LIMITS = [
    'Root lease/PID/loaded-source attestations are declarations, not acquired locks or process probes.',
    'Tool source fingerprints describe current disk files, not gateway loaded code.',
    'Process cwd script hashes are disk observations, not Lua VM globals or load-order evidence.',
    'The fixed SELECT observes current database configuration, not loaded NPC state.',
    'Independent reads are not atomic; no game action, retry or automatic recovery is performed.',
    'Optional executable hashes do not establish loaded Lua bindings.',
    'Neither NPC383 choice1 nor compound reward choice2 is enabled by this report.',
]


def expected_offline():
    return dict(mode='standalone', phase='offline', connected=False, ready=False,
                epoch=6, retry=0, transport={'last_close': {
                    'epoch': 5, 'complete': True, 'roles': ['login', 'manager', 'zone']}})


def source_fingerprints():
    names = ('tools/check_starter_npc_deployment.py', 'tools/research_starter_npc_binding.py',
             'tools/check_inventory_save.py', 'tools/check_created_character_save.py',
             'tools/check_creation_slot.py', 'tools/research_npc_dialog.py',
             'tools/research_inventory.py', 'tools/check_npc_deployment.py',
             'docs/evidence/t014-npc-deployment.json', 'docs/evidence/t014-npc-schema.json',
             'tests/unit/test_starter_npc_deployment.py', 'docs/tasks/T211-starter-npc-deployment.md')
    return {name: sha(no_symlink(ROOT / name).read_bytes()) for name in names}


def decode_hex(value):
    require(isinstance(value, str) and 0 < len(value) <= 4096 and len(value) % 2 == 0
            and re.fullmatch('[0-9a-f]+', value), 'Invalid name encoding')
    raw = bytes.fromhex(value)
    try:
        return raw.decode('utf8')
    except UnicodeDecodeError:
        return raw.decode('gb18030')


def validate_deployment(rows):
    wanted = reference_files()
    require(isinstance(rows, list) and len(rows) == 250, 'Invalid deployment size')
    groups = {}
    roots = {}
    for row in rows:
        require(isinstance(row, dict) and type(row.get('pid')) is int
                and 0 < row['pid'] < 2 ** 31, 'Invalid Zone PID')
        root, name = decode_hex(row.get('root_hex')), decode_hex(row.get('name_hex'))
        require(root in EXPECTED_ROOTS, 'Unexpected script root')
        require(row['pid'] not in roots or roots[row['pid']] == root, 'Duplicate PID roots')
        roots[row['pid']] = root
        require(Path(name).name == name and name.endswith('.lua')
                and isinstance(row.get('sha256'), str)
                and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'Invalid script row')
        groups.setdefault(row['pid'], []).append(dict(file=name, sha256=row['sha256']))
    require(len(roots) == 2 and set(roots.values()) == EXPECTED_ROOTS, 'Missing deployment root')
    servers = []
    for pid, files in sorted(groups.items()):
        files.sort(key=lambda item: item['file'])
        require(files == wanted and digest(files) == REFERENCE, 'Deployment manifest differs')
        # No paths or console payloads in delivered observations.
        servers.append(dict(pid=pid, script_root_sha256=sha(roots[pid].encode()),
                            manifest_sha256=REFERENCE, files=files))
    return servers


def validate_npc(rows):
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], list)
            and len(rows[0]) == 5 and all(type(v) is int for v in rows[0])
            and rows[0] == EXPECTED_NPC, 'NPC383 configuration differs')
    return dict(zip(('idx', 'type', 'birth_zone_idx', 'birth_zone_x', 'birth_zone_y'), rows[0]))


def validate_fingerprints(rows, pids):
    require(isinstance(rows, list) and len(rows) == len(pids) + 1, 'Invalid image count')
    wanted = {f'/proc/{pid}/exe' for pid in pids} | {'/root/mm2/server/zs1/ZoneServer'}
    require(all(isinstance(r, dict) and set(r) == {'path', 'sha256'}
                and isinstance(r['path'], str) and r['path'] in wanted
                and r['sha256'] == ZONE_SHA for r in rows), 'Zone image differs')
    require({r['path'] for r in rows} == wanted, 'Image PID mismatch')
    return dict(processes=[dict(pid=pid, sha256=ZONE_SHA) for pid in sorted(pids)],
                reference_disk_sha256=ZONE_SHA)


def inspect(result, expected_sources, setup_doc, check_image=False):
    def guard():
        require(source_fingerprints() == expected_sources, 'Source drift')

    def sample(label):
        guard()
        result['inspection_stage'] = label
        state = require_offline(offline_state())
        guard()
        require(state == expected_offline(), 'Offline identity changed')
        result[label] = state

    def read(label, payload, key):
        sample('offline_before_' + label)
        result.update(inspection_stage=label, console_logged_out=False)
        metadata = run_console({**credentials, **payload, 'logout_existing': True})
        require(isinstance(metadata, dict) and metadata.get('read_only') is True
                and metadata.get('console_logged_out') is True, 'Read/logout not confirmed')
        result['console_logged_out'] = True
        sample('offline_after_' + label)
        return metadata.get(key)

    sample('offline_before')
    credentials = load_credentials(setup_doc)
    try:
        guard()
        servers = validate_deployment(read('deployment', {'operation': 'npc_deployment'}, 'npc_scripts'))
        npc = validate_npc(read('configuration', {'query': QUERY}, 'tabular_rows'))
        images = (validate_fingerprints(read('images', {'operation': 'server_fingerprint'}, 'fingerprints'),
                                       {row['pid'] for row in servers}) if check_image else None)
        sample('offline_after')
        end = source_fingerprints()
        require(end == expected_sources, 'Source drift at completion')
        result.update(status='disk_configuration_observed', inspection_stage='complete',
                      servers=servers, npc=npc, images=images, source_sha256_end=end,
                      console_reads=3 if check_image else 2, deployment_matches_reference=True,
                      npc_configuration_matches=True)
    finally:
        credentials.clear()


def parser():
    ap = SafeParser(description=__doc__, allow_abbrev=False)
    ap.add_argument('--print-source-digest', action='store_true')
    ap.add_argument('--exclusive-root-lease', action='store_true')
    ap.add_argument('--read-only', action='store_true')
    ap.add_argument('--gateway-pid', type=int)
    ap.add_argument('--loaded-source-commit')
    ap.add_argument('--source-commit')
    ap.add_argument('--source-digest')
    ap.add_argument('--setup-doc', type=Path)
    ap.add_argument('--output', type=Path)
    ap.add_argument('--check-zone-image', action='store_true')
    return ap


def main(argv=None):
    try:
        args = parser().parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed digest mode')
            print(source_digest(source_fingerprints()))
            return 0
        require(args.exclusive_root_lease and args.read_only and args.gateway_pid == GATEWAY_PID
                and args.loaded_source_commit == LOADED_COMMIT and args.setup_doc and args.output
                and isinstance(args.source_digest, str) and re.fullmatch('[0-9a-f]{64}', args.source_digest)
                and isinstance(args.source_commit, str) and re.fullmatch('[0-9a-f]{7,40}', args.source_commit),
                'Execution opt-ins required')
        output = validate_output(args.output)
        no_symlink(args.setup_doc)
        reference_files()
        fingerprints = source_fingerprints()
        require(source_digest(fingerprints) == args.source_digest, 'Reviewed source digest differs')
    except Exception:
        print(json.dumps({'status': 'refused', 'error': 'preflight_failed'}))
        return 1
    result = dict(tool='T211', status='running', read_only=True, game_actions=False,
                  exclusive_root_lease_attested=True, lock_acquired=False,
                  gateway_pid_attested=GATEWAY_PID, gateway_loaded_commit_attested=LOADED_COMMIT,
                  tool_disk_commit_attested=args.source_commit, source_digest=args.source_digest,
                  source_sha256_start=fingerprints, query_sha256=sha(QUERY.encode()),
                  reference_manifest_sha256=REFERENCE, reference_file_sha256=MANIFEST_FILE_SHA,
                  deployment_matches_reference=False, npc_configuration_matches=False,
                  vm_binding_verified=False, loaded_npc_configuration_verified=False,
                  choice1_enabled=False, choice2_enabled=False, console_logged_out=False,
                  limits=LIMITS, total_timeout_seconds=TOTAL_TIMEOUT_SECONDS,
                  observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with total_deadline():
            inspect(result, fingerprints, args.setup_doc, args.check_zone_image)
    except Exception:
        # No exception text, console streams, credentials, raw metadata or partial
        # configuration claims are ever copied into a failed report.
        result.update(status='failed', error='inspection_failed')
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    except Exception:
        print(json.dumps({'status': 'failed', 'error': 'output_failed'}))
        return 1
    print(json.dumps({key: result[key] for key in ('status', 'read_only', 'deployment_matches_reference',
                                                  'npc_configuration_matches')}))
    return 0 if result['status'] == 'disk_configuration_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
