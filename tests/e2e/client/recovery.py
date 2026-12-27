"""11C02. Local, stopped-world rehearsals. No live database is replaced or rolled back."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from . import drain
from .lab import binary_for, CONTENT, LAB, PINS, ROOT, Installation, digest, owned, restricted_env, save
from .upgrade.run import PINS as UPGRADE_FILES
from tests.recovery.restore.run import ARCHIVE, BASELINE, Recovery
from server.acceptance.v010.audit import audit

# Extend v010's 20 business tables with identity, membership, social state and
# the complete operation history. No row bodies leave the read-only session.
EXTRA = ('accounts','characters','guilds','guild_members','guild_pending','guild_receipts',
         'social_links','social_blocks','social_settings','social_messages','social_audience',
         'social_receipts','rule_revisions','ground_drops')


def extra_sql():
    tables = list(EXTRA)+['receipts','login_leases']
    return ' UNION ALL '.join(f"""SELECT json_build_object('table','{t}','count',count(*),
        'sha256',encode(sha256(convert_to(coalesce(string_agg(h,'' order by h collate "C"),''),'utf8')),'hex'))
        FROM (SELECT encode(sha256(convert_to(to_jsonb(rec)::text,'utf8')),'hex') h FROM {t} rec) sub"""
        for t in tables)


# A CLI backup claims a request before pg_dump. The completed source has two
# results, while the new database necessarily contains the in-flight claim.
def operators(db, out):
    sql = """SELECT json_build_object(
        'seq',o.sequence_no, 'local',o.operator_name='local-cli' AND o.role_name='maintainer',
        'action',o.action,'at',o.at_ms,'status',o.status,'archive',o.archive,
        'dest',o.destination,'end',o.finished_at, 'linked',r.request_id IS NOT NULL,
        'claim',encode(sha256(convert_to(jsonb_build_array(
          to_jsonb(o)-ARRAY['status','archive','destination','finished_at'],to_jsonb(r)
          )::text,'utf8')),'hex'))
        FROM operator_audit o FULL JOIN operator_requests r USING(operator_name, request_id)
        ORDER BY o.sequence_no"""
    records = db.query(sql)
    assert records and all(r['linked'] and r['seq'] and r['at']>0 for r in records)
    assert len(set(r['claim'] for r in records))==len(records)
    save(out/'operators.json',records)
    return records


def match_archive(original, final, recovered, archive, dest):
    n = len(original)
    assert original == final[:n] == recovered[:n]
    backup, restore = final[n:]
    pending, = recovered[n:]
    for op, action, path in ((backup,'backup',''), (restore,'restore',dest)):
        assert op['local'] and op['action']==action and op['status']=='success'
        assert op['archive']==archive and op['dest']==path and op['end']>=op['at']
    assert backup['seq']<restore['seq'] and pending==dict(backup,status='pending',archive='',end=0)


def audit_sql(catalog=ROOT/'server/content/v010.json'):
    # This ledger belongs to client 11. A source comparison may supply an
    # offline reconstruction, but only the exact archived file is admissible.
    equipment = ROOT/'server/content/equipment.json'
    assert digest(catalog) == UPGRADE_FILES['content/v010.json']
    assert digest(equipment) == UPGRADE_FILES['content/equipment.json']
    sql = audit.render(catalog, equipment)
    # Recovery.query enforces the read-only transaction and cluster guard.
    begin = 'BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;'
    end = ';\nCOMMIT;\n'
    assert sql.count(begin)==1 and sql.endswith(end)
    return sql.split(begin)[1][:-len(end)]


def snapshot(db, out):
    out.mkdir(mode=0o700)
    leases = drain.assert_idle(db)
    first, = db.query(BASELINE)
    assert first['active']==0 and first['schema']==15 and first['manifest']==CONTENT
    ledger, = db.query(audit_sql())
    save(out/'audit.json', ledger)
    problems = audit.verify(audit.read(out/'audit.json'), [], fresh=True)
    if problems:
        raise ValueError(problems)
    more = {r['table']:r for r in db.query(extra_sql())}
    assert len(more)==len(EXTRA)+2 and db.query(BASELINE)==[first]
    assert drain.assert_idle(db)==leases
    save(out/'leases.json',leases)
    save(out/'extra.json',more)
    save(out/'summary.json',first)
    return first, ledger, more


def command(root, *args):
    assert root.parent==LAB and root.name in PINS
    assert digest(owned(root/'SHA256SUMS'))==PINS[root.name]
    assert digest(owned(root/'lrmm'))==binary_for(PINS[root.name])
    assert digest(owned(root/'control'))==digest(ROOT/'server/deploy/control')
    return subprocess.check_output([root/'control',*args],cwd=root,env=restricted_env(),
                                   timeout=600,text=True).strip()


def new_copy(src, name, restored):
    dst = LAB/name
    assert re.fullmatch('(restore|withdraw)[1-9][0-9]*',name)
    assert not os.path.lexists(dst) and PINS[name]==PINS[src.root.name]
    pkg = next(ROOT/'var'/n for n in PINS if n.startswith('rc') and PINS[n]==PINS[name])
    assert digest(owned(pkg/'SHA256SUMS'))==PINS[name]
    assert not os.path.lexists(pkg/'var') and len(str(dst/'var/s1/restores/r12345678/socket/.s.PGSQL.55437'))<=103
    subprocess.run(['/bin/cp','-cR',pkg,dst],check=True)
    subprocess.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=dst,env=restricted_env(),
                   check=True,stdout=subprocess.DEVNULL)
    assert digest(owned(dst/'prepare'))==digest(ROOT/'server/deploy/prepare')
    subprocess.run([dst/'prepare',src.bin],cwd=dst,env=restricted_env(),check=True)
    command(dst,'adopt-restored',restored)
    return dst


class Offline:
    query = Recovery.query

    def __init__(self, root):
        self.root = owned(root,directory=True,private=True)
        self.profile = owned(root/'var/s1/candidate',directory=True,private=True)
        assert not os.path.lexists(self.profile/'server.pid')
        assert not os.path.lexists(self.profile/'network.json')
        self.data = owned(self.profile/'data',directory=True,private=True)
        self.SOCKET = owned(self.profile/'socket',directory=True,private=True)
        self.psql = Path('/opt/homebrew/opt/postgresql@17/bin/psql').resolve(strict=True)
        path,self.system_id = owned(self.profile/'cluster.id',private=True).read_text().split()
        assert path==str(root) and self.system_id.isdecimal()


def rehearsal(name, target, groups):
    src = Installation(name)
    assert target in PINS and PINS[name]==PINS[target]
    assert re.fullmatch('(restore|withdraw)[1-9][0-9]*',target)
    assert not os.path.lexists(LAB/target) and not os.path.lexists(LAB/(target+'-source.json'))
    assert src.check()['active']==0
    assert len(set(groups)) == len(groups) and 'source' not in groups
    assert not any(re.fullmatch(r'high[0-9]+|perf',g) for g in groups)
    players = {g:src.players(g) for g in groups}
    assert all(not os.path.lexists(LAB/(target+'-'+g+'.json')) for g in players)
    folder = Path(tempfile.mkdtemp(prefix='rehearsal-',dir=LAB))
    print(folder,flush=True)
    start = time.monotonic()
    before = snapshot(src,folder/'before')
    initial = operators(src,folder/'before')
    drain.verify(src,folder/'before')
    assert src.check()==before[0]
    # stop refuses foreign PIDs or other PG clients. A failure leaves all evidence in place.
    command(src.root,'stop')
    assert not (src.data/'postmaster.pid').exists()
    command(src.root,'db-start')
    db = Offline(src.root)
    assert db.system_id==src.system_id
    stopped = snapshot(db,folder/'drained')
    assert stopped==before and operators(db,folder/'drained')==initial
    t0 = time.monotonic()
    archive = command(src.root,'backup')
    assert ARCHIVE.fullmatch(archive)
    path = src.profile/'backups'/archive
    meta = json.loads(owned(path/'metadata.json',private=True).read_bytes())
    assert meta['name']==archive and meta['database']=='lrmm_s1_candidate'
    assert meta['software_sha256']==src.proof['binary'] and meta['sha256']==digest(owned(path/'database.dump',private=True))
    assert all(meta[key]==v for key,v in before[0].items() if key!='active')
    t1 = time.monotonic()
    restored = Path(command(src.root,'restore',archive))
    assert restored.parent==src.root/'var/s1/restores' and re.fullmatch('r[0-9a-f]{8}',restored.name)
    assert not (restored/'data/postmaster.pid').exists()
    assert json.loads(owned(restored/'restored.json',private=True).read_bytes())==meta
    t2 = time.monotonic()
    assert snapshot(db,folder/'closed')==before
    finished = operators(db,folder/'closed')
    command(src.root,'stop')
    dst = new_copy(src,target,restored)
    command(dst,'db-start')
    dest = Offline(dst)
    assert dest.system_id!=src.system_id
    assert snapshot(dest,folder/'adopted')==before
    match_archive(initial,finished,operators(dest,folder/'adopted'),archive,restored.name)
    command(dst,'stop')
    assert not (dest.data/'postmaster.pid').exists() and not (src.data/'postmaster.pid').exists()
    # No gameplay has been admitted on the new cluster. Exercise reverting
    # admission to the stopped source, using only a verified read-only probe.
    t3 = time.monotonic()
    command(src.root,'db-start')
    reopened = Offline(src.root)
    assert reopened.system_id==db.system_id
    assert snapshot(reopened,folder/'fallback')==before
    assert operators(reopened,folder/'fallback')==finished
    command(src.root,'stop')
    assert not (src.data/'postmaster.pid').exists()
    t4 = time.monotonic()
    proof = dict(source=name,archive=archive,sha256=meta['sha256'],system_id=dest.system_id,package=PINS[name])
    for group,creds in players.items():
        save(LAB/(target+'-'+group+'.json'),creds)
    save(LAB/(target+'-source.json'),proof)
    report = dict(proof, target=target, totals=before[0], checks=len(before[1]['checks']),
                  tables=len(audit.TABLES), extra=len(before[2]), started=meta['at'],
                  backup_seconds=t1-t0, restore_seconds=t2-t1, adopted_seconds=t3-t2,
                  fallback_seconds=t4-t3, total_seconds=time.monotonic()-start)
    save(folder/'result.json',report)
    print(json.dumps(report),flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',choices=tuple(PINS))
    parser.add_argument('target',choices=tuple(PINS))
    parser.add_argument('groups',nargs='*')
    args=parser.parse_args()
    rehearsal(args.source,args.target,args.groups)
