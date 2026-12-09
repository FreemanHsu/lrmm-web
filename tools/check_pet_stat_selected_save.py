"""One root-only numeric SELECT of owned arlen pet0 and ordinary3704 slot18.

No game connection, mutation, retry, arbitrary query, credentials in output or
full save claim. Invoke only after root's normal offline and port checks.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
ROOT=Path(__file__).resolve().parents[1]
OWNER="c.id_idx=1 AND c.hero_order=0 AND BINARY c.name=BINARY 'arlen1707'"
QUERY=("SELECT 7510,h.id_idx,h.hero_order,h.monster_type,h.position,h.hench_order,h.hp,h.mp,(SELECT COUNT(*) FROM gamedata.u_hench_1 x WHERE x.id_idx=1 AND x.hero_order=0 AND x.position=0 AND x.hench_order=0) FROM gamedata.u_hench_1 h JOIN gamedata.u_hero c ON c.id_idx=h.id_idx AND c.hero_order=h.hero_order WHERE "+OWNER+" AND h.position=0 AND h.hench_order=0 AND h.monster_type=1318 UNION ALL SELECT 7511,i.id_idx,i.hero_order,i.item_idx,i.socket_type,i.socket_num,i.count,i.duration,(SELECT COUNT(*) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=0 AND x.socket_type=0 AND x.socket_num=18) FROM gamedata.u_item i JOIN gamedata.u_hero c ON c.id_idx=i.id_idx AND c.hero_order=i.hero_order WHERE "+OWNER+" AND i.socket_type=0 AND i.socket_num=18 AND i.item_idx=3704 LIMIT 4;")

def inspect(rows):
 if type(rows)is not list or len(rows)!=2 or any(type(r)is not list or len(r)!=9 or any(type(v)is not int for v in r)for r in rows):raise ValueError('Incomplete numeric selected rows')
 pets=[r for r in rows if r[:6]==[7510,1,0,1318,0,0] and r[8]==1];items=[r for r in rows if r[:6]==[7511,1,0,3704,0,18] and r[8]==1]
 if len(pets)!=1 or len(items)!=1 or not all(0<=v<=65535 for v in pets[0][6:8]) or not 0<items[0][6]<=1000 or items[0][7]!=0:raise ValueError('Selected identity or fields differ')
 return dict(pet_hp=pets[0][6],pet_mp=pets[0][7],ordinary3704_count=items[0][6])

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.output.resolve()
 if not a.execute or out.parent!=ROOT/'var' or out.exists():p.error('Explicit execution and fresh direct var output required')
 files=('tools/check_pet_stat_selected_save.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','docs/evidence/t747-pet-item-actual02/report.json')
 hashes={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in files}
 actual=json.loads((ROOT/files[-1]).read_text());assert actual['normal_close_verified'] and actual['terminal_state']['phase']=='offline' and actual['terminal_state']['epoch']==377 and actual['normal_logout_first']
 r=dict(read_only=True,actual_game_server=False,query=QUERY,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at_utc=datetime.now(timezone.utc).isoformat(),complete=False,console_logged_out=False,limits=['Current selected SQL fields only; not a save-queue barrier, transaction or full-save proof.','No SQL preimage and no additional item consumption; observations follow normaloffline377.','Existing pinned schema names reused; owner/name/slots/types and unique rows checked.'])
 try:
  result=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,));r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'));r['selected']=inspect(r['rows']);r['complete']=r['console_logged_out']is True
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in files};r['complete']=r['complete']and r['source_hashes_stable'];out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:r.get(k)for k in ('complete','console_logged_out','selected','error_type')}));return 0 if r['complete']else 1
# T1006 is opt-in. Historical QUERY, inspect and main above stay intact.
ACTIVE_RESOURCES = (543, 2035, 2034)
ACTIVE_COLUMNS = ('id_idx', 'hero_order', 'monster_type', 'position',
                  'hench_order', 'hp', 'mp', 'slot0_count', 'slot1_count',
                  'slot2_count', 'owner_count', 'active_count')
ACTIVE_QUERY = (
    'SELECT ' + ','.join('COALESCE(h.' + f + ',-1)' for f in ACTIVE_COLUMNS[:7]) + ',' +
    ','.join('(SELECT COUNT(*) FROM gamedata.u_hench_1 x WHERE x.id_idx=1 '
             'AND x.hero_order=0 AND x.position=0 AND x.hench_order=' + str(slot) + ')'
             for slot in (0, 1, 2)) + ','
    '(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0),'
    '(SELECT COUNT(*) FROM gamedata.u_hench_1 x WHERE x.id_idx=1 AND x.hero_order=0 AND x.position=0)'
    ' FROM gamedata.u_hench_1 h JOIN gamedata.u_hero c ON c.id_idx=h.id_idx AND c.hero_order=h.hero_order'
    ' WHERE ' + OWNER + ' AND h.position=0 AND h.hench_order IN (0,1,2)'
    ' ORDER BY h.hench_order LIMIT 4;'
)
ACTIVE_PINNED = {
    'docs/evidence/t995-snatcher-actual05/report.json.gz':
        '0229f51b04aefcd415ed48f35b6c1a167a14e01a591a182301e6f467196786f7',
    'docs/evidence/t995-snatcher-observe01/report.json.gz':
        'b5a93e025a3e8d84068db03888a1a8ca17c61d81f5fc8f507db3b307ecbee570',
    'docs/evidence/t995-snatcher-observe01/asset-reviews.json.gz':
        '754a9b7c6d90b2e6aea169f0f9fd8427b5c3c8c5759fda0ebceb57ef0dfb0db7',
    'docs/evidence/t928-pet19-actual02/selected-save-01.json':
        '539a71a0fb0f93c2b821d3babf2e45f3354ce0d56a845d6f55ff662dc5ea831d',
}
ACTIVE_SOURCE_FILES = (
    'tools/check_pet_stat_selected_save.py', 'tools/owned_console_query.py',
    'tools/check_starter_reward_save.py', 'tools/check_inventory_save.py',
    'tools/check_enchant_result_save.py',
) + tuple(ACTIVE_PINNED)


def active_source_hashes():
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
            for f in ACTIVE_SOURCE_FILES}


def active_archive_reference(hashes):
    """Check fixed archived 67 identities, never derive a query from report input."""
    import gzip
    if any(hashes.get(f) != digest for f, digest in ACTIVE_PINNED.items()):
        raise ValueError('Pinned active-pet evidence differs')
    names = tuple(ACTIVE_PINNED)
    reports = [json.loads(gzip.decompress((ROOT / f).read_bytes())) for f in names[:2]]
    reference = []
    for report, labels, epochs in zip(reports,
            (('snatcher_before_close',), ('fresh_entry', 'recovered', 'final_assets')),
            ((641,), (644, 645, 645))):
        if not (report['actual_game_server'] is True and report['synthetic_events'] is False
                and report['ended_offline'] is True and report['normal_close_verified'] is True
                and report['source_hashes_stable'] is True and report['errors'] == []):
            raise ValueError('Completed historical archive required')
        for label, epoch in zip(labels, epochs):
            states = [s['state'] for s in report['steps'] if s['step'] == label]
            if len(states) != 1 or states[0]['epoch'] != epoch:
                raise ValueError('Unique historical snapshot required')
            world = states[0]['world']
            if world['player']['name'] != 'arlen1707':
                raise ValueError('Historical owner differs')
            pets = world['pets']
            if {k for k in pets if k.startswith('0:')} != {'0:0', '0:1', '0:2'}:
                raise ValueError('Historical active roster differs')
            selected = []
            for slot, resource in enumerate(ACTIVE_RESOURCES):
                pet = pets['0:' + str(slot)]
                origin = pet['origin']
                raw = bytes.fromhex(origin['record_hex'])
                if (len(raw) != 120 or raw[:2] != bytes((0, slot))
                        or int.from_bytes(raw[2:4], 'little') != resource
                        or hashlib.sha256(raw).hexdigest() != origin['raw_hash']
                        or (pet['storage'], pet['slot'], pet['resource']) != (0, slot, resource)
                        or (origin['storage'], origin['slot']) != (0, slot)):
                    raise ValueError('Historical original 67 identity differs')
                selected.append(dict(slot=slot, resource=resource,
                    original67_hp=int.from_bytes(raw[82:84], 'little'),
                    original67_mp=int.from_bytes(raw[84:86], 'little'),
                    original67_sha256=origin['raw_hash'],
                    snapshot_hp=pet['stats'][10], snapshot_mp=pet['stats'][11]))
            reference.append(dict(step=label, epoch=epoch, selected=selected))
    terminal = reports[1]['terminal_state']
    if terminal['epoch'] != 646 or terminal['phase'] != 'offline':
        raise ValueError('Historical terminal differs')
    reviews = json.loads(gzip.decompress((ROOT / names[2]).read_bytes()))
    for label, epoch in zip(('fresh_entry', 'recovered', 'final_assets'), (644, 645, 645)):
        review = reviews[label]
        if (review['epoch'] != epoch or review['protected_differences'] != []
                or not review['vitals_unaccepted']
                or any(v['accepted_as_persistence'] is not False for v in review['vitals_unaccepted'])):
            raise ValueError('Historical review must not claim vital persistence')
    return dict(historical_offline_epoch=646, current_offline_attestation=False,
                snapshots=reference)


def inspect_active_vitals(rows):
    if (type(rows) is not list or len(rows) != 3
            or any(type(row) is not list or len(row) != len(ACTIVE_COLUMNS)
                   or any(type(v) is not int for v in row) for row in rows)):
        raise ValueError('Incomplete numeric active-pet rows')
    ordered = sorted(rows, key=lambda row: row[4])
    selected = []
    for slot, (row, resource) in enumerate(zip(ordered, ACTIVE_RESOURCES)):
        if (row[:5] != [1, 0, resource, 0, slot] or row[7:] != [1, 1, 1, 1, 3]
                or any(not 0 <= v <= 65535 for v in row[5:7])):
            raise ValueError('Active-pet identity, count or vital range differs')
        selected.append(dict(slot=slot, resource=resource, hp=row[5], mp=row[6]))
    return selected


def offline(epoch):
    # Reuse the established current-epoch guard; no call on import or help.
    from check_enchant_result_save import offline as check_offline
    return check_offline(epoch)


def active_main(argv=None):
    parser = argparse.ArgumentParser(description=(
        'One fixed active-pet HP/MP SELECT before a separately controlled fresh login. '
        'Historical T747 mode remains the default; no automatic login or retry.'))
    parser.add_argument('--active-pet-vitals', action='store_true', required=True)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--expected-epoch', type=int, required=True)
    parser.add_argument('--setup-doc', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    out = args.output.resolve()
    if (not args.execute or args.expected_epoch < 0 or args.output.is_symlink()
            or out.parent != ROOT / 'var' or out.exists()):
        parser.error('Explicit execution, current offline epoch and fresh direct var output required')
    report = dict(mode='active_pet_vitals', read_only=True, actual_game_server=False,
        query=ACTIVE_QUERY, columns=ACTIVE_COLUMNS, expected_epoch=args.expected_epoch,
        observed_at_utc=datetime.now(timezone.utc).isoformat(), complete=False,
        console_logged_out=False, offline_before=False, offline_after=False,
        source_hashes_stable=False, limits=[
            'Only selected DB HP/MP fields at this observation; not a save-queue barrier, transaction or full-save proof.',
            'No running-memory, actual load-input, clamp-instruction or permanent pet identity proof.',
            'Archived offline646 is historical only; current offline epoch is checked before credentials and after the single query.',
            'No game login, second query, retry or automatic observer; root controls any subsequent fresh login separately.',
        ])
    # Exclusive creation closes the overwrite race before credentials/transport.
    with out.open('x') as sink:
        hashes = None
        try:
            hashes = active_source_hashes()
            report['source_sha256'] = hashes
            report['archive_reference'] = active_archive_reference(hashes)
            report['source_commit'] = subprocess.check_output(
                ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
            offline(args.expected_epoch)
            report['offline_before'] = True
            credentials = load_credentials(args.setup_doc)
            try:
                result = run_fixed_query(credentials, ACTIVE_QUERY, allowed_queries=(ACTIVE_QUERY,))
                report['console_logged_out'] = result.get('console_logged_out') is True
                # Never copy diagnostic, raw console text or unvalidated rows.
                selected = inspect_active_vitals(result.get('tabular_rows'))
                report['rows'] = result['tabular_rows']
                report['selected'] = selected
            finally:
                offline(args.expected_epoch)
                report['offline_after'] = True
        except Exception as error:
            report['error_type'] = type(error).__name__
        try:
            report['source_hashes_stable'] = hashes is not None and hashes == active_source_hashes()
        except Exception:
            report['source_hashes_stable'] = False
        report['complete'] = (report['console_logged_out'] and report['offline_before']
            and report['offline_after'] and report['source_hashes_stable']
            and 'selected' in report and 'error_type' not in report)
        sink.write(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report.get(k) for k in
                     ('complete', 'console_logged_out', 'selected', 'error_type')}))
    return 0 if report['complete'] else 1


def cli():
    import sys
    return active_main() if '--active-pet-vitals' in sys.argv[1:] else main()


if __name__ == '__main__':
    raise SystemExit(cli())
