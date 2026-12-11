"""T1797 root-only candidate: one fixed 5917 configuration SELECT.

Import/help/digest are offline. No execution occurred during child review.
The root must review the source and supply fresh ownership/offline attestations.
Reuses T378's guarded console/credential/offline implementation unchanged.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tools'))
import check_npc_sale_configuration as legacy

prior, offline = legacy.prior, legacy.offline
require = prior.require
PROFILE = 't1797-item5917-configuration-v1'
FIELDS = legacy.ITEM_FIELDS
BOUNDS = legacy.ITEM_BOUNDS
QUERY = ('SELECT 1797,' + ','.join('COALESCE('+f+',-1)' for f in FIELDS)
    + ',(SELECT COUNT(*) FROM (SELECT idx FROM S_Data.s_item WHERE idx=5917 LIMIT 2) bounded_5917)'
    + ' FROM S_Data.s_item WHERE idx=5917 ORDER BY idx LIMIT 2;')
ORIGINAL = dict(idx=5917,type=1,price=2750,maxCnt=0,duration=0,duration_type=0,
                restrict_type=2,make_synergy_type=0,make_synergy_level=0)


def parse_rows(rows):
    require(type(rows) is list and len(rows)==1, 'Exactly one5917 row required')
    r=rows[0]
    require(type(r) is list and len(r)==11 and all(type(v) is int for v in r), 'Fixed numeric row')
    require(r[0]==1797 and r[1]==5917 and r[-1]==1, 'Marker identity and uniqueness')
    observed=legacy.checked_fields(r[1:10],FIELDS,BOUNDS)
    differences={k:dict(original=ORIGINAL[k],observed=observed[k])
                 for k in FIELDS if observed[k]!=ORIGINAL[k]}
    return dict(schema_version=1,profile=PROFILE,item=observed,unique_rows=1,
                original_comparison=dict(matches=not differences,differences=differences),
                production_profile_enabled=False)


_legacy_sources = legacy.source_fingerprints
def source_fingerprints():
    sources=_legacy_sources()
    for name in ('check_5917_configuration_candidate.py','test_5917_configuration_candidate.py'):
        path=Path(__file__).with_name(name)
        sources[str(path.relative_to(ROOT))]=prior.sha(prior.no_symlink(path).read_bytes())
    return sources


def bind_legacy_adapter():
    # These replacements exist only in this candidate's process. No disk edit,
    # no transport change, no arbitrary query parameter or schema fallback.
    legacy.QUERY=QUERY
    legacy.parse_rows=parse_rows
    legacy.source_fingerprints=source_fingerprints


def main(argv=None):
    try:
        argv=list(sys.argv[1:] if argv is None else argv)
        options=[v.split('=',1)[0] for v in argv if v.startswith('--')]
        require(len(options)==len(set(options)), 'Repeated options')
        ap=prior.SafeParser(description=__doc__,allow_abbrev=False)
        for n in ('print-source-digest','exclusive-root-lease','execute-fixed-query','root-reviewed'):
            ap.add_argument('--'+n,action='store_true')
        for n in ('gateway-pid','expected-offline-epoch','expected-close-epoch','expected-retry'):
            ap.add_argument('--'+n,type=int)
        for n in ('source-commit','loaded-source-commit','source-digest'):
            ap.add_argument('--'+n)
        for n in ('setup-doc','output'):
            ap.add_argument('--'+n,type=Path)
        args=ap.parse_args(argv)
        if args.print_source_digest:
            require(not any(v is not None and v is not False for k,v in vars(args).items()
                            if k!='print_source_digest'), 'Mixed mode')
            print(prior.source_digest(source_fingerprints()));return 0
        require(args.execute_fixed_query and args.exclusive_root_lease and args.root_reviewed
            and type(args.gateway_pid) is int and 0<args.gateway_pid<2**31 and args.setup_doc and args.output
            and re.fullmatch('[0-9a-f]{40}',args.source_commit or '')
            and re.fullmatch('[0-9a-f]{40}',args.loaded_source_commit or '')
            and re.fullmatch('[0-9a-f]{64}',args.source_digest or ''), 'Root review and attestations')
        offline.expected_offline(args.expected_offline_epoch,args.expected_close_epoch,args.expected_retry)
        output=prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources=source_fingerprints()
        require(prior.source_digest(sources)==args.source_digest,'Source digest')
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')));return 1
    result=dict(tool='T1797-5917-config-candidate',schema_version=1,configuration_profile=PROFILE,
        status='running',read_only=True,queries=[QUERY],maximum_console_logins=1,game_actions=False,
        service_process_access=False,runtime_loaded_verified=False,live_service_verified=False,
        sale_quote_verified=False,sale_transaction_verified=False,funds_obtained=False,
        production_profile_enabled=False,source_digest=args.source_digest,source_sha256_start=sources,
        tool_disk_commit_attested=args.source_commit,gateway_loaded_commit_attested=args.loaded_source_commit,
        gateway_pid_attested=args.gateway_pid,exclusive_root_lease_attested=True,root_reviewed=True,
        console_logged_in=None,console_logged_out=None,observed_start_utc=datetime.now(timezone.utc).isoformat())
    bind_legacy_adapter()
    try:
        with prior.total_deadline():legacy.run(result,args,sources)
    except Exception:
        result.update(status='failed',error='inspection_failed')
    result['observed_end_utc']=datetime.now(timezone.utc).isoformat()
    try:
        prior.validate_output(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
    except Exception:
        print(json.dumps(dict(status='failed',error='output_failed')));return 1
    print(json.dumps({k:result[k] for k in ('status','console_logged_in','console_logged_out')}))
    return 0 if result['status']=='configuration_observed' else 1


if __name__=='__main__':
    raise SystemExit(main())
