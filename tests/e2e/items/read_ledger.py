"""Read-only projections scoped to this suite's fresh one or two characters."""
import json
import os
import subprocess


def settlements_sql(ids):
    ids = list(ids)
    assert 1 <= len(ids) <= 2 and len(set(ids)) == len(ids)
    assert all(type(i) is str and i.isascii() and i.isdecimal() and int(i) > 0 for i in ids)
    scope = ','.join(ids)
    return f"""
    SELECT json_build_object(
        'id', k.kill_id, 'killer', k.character_id::text, 'version', k.version,
        'read_at', (extract(epoch FROM statement_timestamp()) * 1000)::bigint,
        'shares', COALESCE((SELECT json_agg(to_jsonb(s) ORDER BY s.character_id)
           FROM kill_settlements s WHERE s.kill_id=k.kill_id), '[]'),
        'drops', COALESCE((SELECT json_agg(to_jsonb(d) || jsonb_build_object(
            'ground',g.id IS NOT NULL, 'picked',to_jsonb(p)) ORDER BY d.drop_id)
           FROM settlement_drops d LEFT JOIN ground_drops g ON g.id=d.drop_id
           LEFT JOIN pickups p ON p.drop_id=d.drop_id WHERE d.kill_id=k.kill_id), '[]'),
        'unclaimed', (SELECT count(*) FROM ground_drops g WHERE g.kill_id=k.kill_id),
        'picks', (SELECT count(*) FROM pickups p WHERE p.kill_id=k.kill_id))
    FROM kill_rewards k WHERE current_database()='lrmm_s1_e2e' AND
        (k.character_id IN ({scope}) OR EXISTS
           (SELECT 1 FROM kill_settlements s WHERE s.kill_id=k.kill_id AND s.character_id IN ({scope})))
    ORDER BY k.kill_id
    """


def settlements(ids):
    from tests.integration import audit
    sql = settlements_sql(ids)
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS'] = '-c default_transaction_read_only=on'
    res = subprocess.run(['psql', '-XAt', '-v', 'ON_ERROR_STOP=1', '-w', '-h', str(audit.SOCKET),
                          '-U', 'lrmm_s1', '-p', '55447', '-d', 'lrmm_s1_e2e', '-c', sql],
                         env=env, check=True, text=True, capture_output=True, timeout=25)
    return [json.loads(line) for line in res.stdout.splitlines()]
