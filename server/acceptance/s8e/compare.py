"""Compare a quiescent post-run database with its new restore, before re-backup.

Only row counts leave this process. Generate all table fingerprints inside
the two local PostgreSQL instances. The source must have executed exactly
one backup and one restore since the completed gameplay run.
"""
import json
import re
import sys
from pathlib import Path

from snapshot import Recovery, PROFILE, database, owned
from run import ARCHIVE

RELATIONS = """
SELECT json_build_object('name',relname,'type',relkind)
FROM pg_class WHERE relnamespace='public'::regnamespace AND relkind IN ('r','S')
ORDER BY relname COLLATE "C"
"""


def inventory(db, relations, name, source):
    assert ARCHIVE.fullmatch(name)
    assert not (db.root/PROFILE/'server.pid').exists()
    # Backups include their own intent. The source later finalizes that intent
    # and records the separate restore. Compare the audit prefix at snapshot time.
    actions = ("SELECT sequence_no,action,status,archive,finished_at,destination "
               "FROM operator_audit ORDER BY sequence_no DESC LIMIT 2")
    sql = ["SET LOCAL TIME ZONE 'UTC'",
           "SELECT to_jsonb(x) FROM (" + actions + ") x",
           "SELECT to_jsonb(count(*)) FROM login_leases WHERE expires_at>now()"]
    for row in relations:
        table = row['name']
        assert re.fullmatch('[a-z][a-z_0-9]*',table)
        expr = 'to_jsonb(r)'
        where = ''
        if source:
            if table=='operator_audit':
                where = "WHERE sequence_no < (SELECT max(sequence_no) FROM operator_audit)"
                expr = """CASE WHEN sequence_no=(SELECT max(sequence_no)-1 FROM operator_audit)
                    THEN to_jsonb(r)||'{"status":"pending","archive":"","finished_at":0}'::jsonb
                    ELSE to_jsonb(r) END"""
            if table=='operator_requests':
                where = """WHERE (r.operator_name,r.request_id) NOT IN
                    (SELECT operator_name,request_id FROM operator_audit ORDER BY sequence_no DESC LIMIT 1)"""
        if row['type']=='S':
            # log_cnt is a PostgreSQL WAL-reservation detail, not a client counter.
            offset = int(source and table=='operator_audit_sequence_no_seq')
            expr = f"jsonb_build_array(r.last_value-{offset},r.is_called)"
        sql.append(f"""
            SELECT json_build_object('count',count(*),'hash',
              encode(sha256(convert_to(coalesce(string_agg(h,'' ORDER BY h COLLATE "C"),''),'UTF8')),'hex'))
            FROM (SELECT encode(sha256(convert_to(({expr})::text,'UTF8')),'hex') h
                  FROM public."{table}" r {where}) hashes
        """)
    newest,prev,online,*values = Recovery.query(db,';\n'.join(sql))
    assert online==0 and len(values)==len(relations)
    if source:
        assert newest['action']=='restore' and newest['destination']
        assert prev['action']=='backup' and prev['sequence_no']==newest['sequence_no']-1
        assert all(r['status']=='success' and r['archive']==name and r['finished_at']>0 for r in (newest,prev))
    else:
        assert newest['action']=='backup' and newest['status']=='pending' and not newest['archive']
    return dict(zip((r['name'] for r in relations),values,strict=True))


def compare(source, copy, folder):
    first,_ = database(source,folder)
    second,meta = database(copy,folder)
    assert first.system_id != second.system_id and source!=copy
    claim = owned(first.root/PROFILE/'acceptance.claim',private=True)
    assert json.loads(claim.read_bytes())['evidence']==folder.name
    assert not (second.root/PROFILE/'acceptance.claim').exists()
    done = json.loads((folder/'complete.json').read_bytes())
    assert done['logged_out']==3 and done['at_ms']<=meta['at']
    relations = Recovery.query(first,RELATIONS)
    assert relations and relations==Recovery.query(second,RELATIONS)
    a = inventory(first,relations,meta['name'],True)
    b = inventory(second,relations,meta['name'],False)
    assert a==b,[k for k in a if a[k]!=b[k]]
    assert a['accounts']['count']==a['characters']['count']==5
    assert a['kill_rewards']['count']==done['verified']['kills']
    tables = [r['name'] for r in relations if r['type']=='r']
    print(json.dumps(dict(tables=len(tables),sequences=len(relations)-len(tables),
                          rows=sum(a[k]['count'] for k in tables),
                          accounts=a['accounts']['count'],receipts=a['receipts']['count'])))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4:
        raise SystemExit('usage: compare.py <stopped app REC> <fresh REC2> <evidence>')
    compare(sys.argv[1],sys.argv[2],Path(sys.argv[3]))
