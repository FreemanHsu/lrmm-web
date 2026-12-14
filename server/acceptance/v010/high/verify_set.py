"""Verify a complete five-band set against the private e2e settlement ledger."""
import argparse,hashlib,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from server.acceptance.v010.high.check import verify, read
from server.acceptance.s8a.browser import guard


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def validate(folders,package=None):
    assert __debug__ and ROOT==Path.cwd()==Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web')
    guard()
    live=digest(ROOT/'var/s1/lrmm')
    catalog=read(ROOT/'server/content/v010.json')['id']
    if package:
        assert package==package.resolve() and digest(package/'lrmm')==live
        subprocess.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=package,check=True,stdout=subprocess.DEVNULL)
    seen,roles,ids,bosses=set(),set(),set(),set()
    hits,grants=[],[]
    for path in folders:
        assert path.resolve()==path and path.parent==ROOT/'var/v010/highdraft'
        verify(path)
        report=read(path/'report.json')
        if package:
            assert report['binary']==live and report['catalog']==catalog
        for sample in report['samples']:
            band=sample['band']
            actor=sample['character']
            assert band not in seen and actor.isdecimal() and actor not in roles
            seen.add(band)
            roles.add(actor)
            for line in (path/f'band-{band}.jsonl').read_text().splitlines():
                event=json.loads(line)
                if event['action']=='kill':
                    k=event['instance']
                    assert re.fullmatch('[a-zA-Z0-9_-]{1,100}',k) and k not in ids
                    ids.add(k)
                    if event['boss']:
                        bosses.add(event['zone'])
                    species,xp,gp=(int(event[key]) for key in ['kind','xp','gp'])
                    hits.append(f"({actor},'{k}',{species},{xp},{gp})")
                if event['action']=='delivery':
                    grants.append(f"({actor},'quest:{int(event['quest'])}',{int(event['version'])})")
    assert seen=={'early',3,4,5} and len(ids)==35 and bosses=={'085','035','114','108'}
    d=ROOT/'var/s1/e2e'
    assert d.resolve()==d and (d/'data/postmaster.pid').read_text().splitlines()[1]==str(d/'data')
    sql=f"""
    BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
    SET LOCAL search_path = pg_catalog,public;
    SELECT 1/((current_database()='lrmm_s1_e2e' AND current_user='lrmm_s1' AND inet_client_addr() IS NULL
      AND current_setting('data_directory')='{d}/data' AND current_setting('listen_addresses')=''
      AND current_setting('unix_socket_directories')='{d}/socket'
      AND (SELECT data::json->>'manifest' FROM rule_revisions ORDER BY version DESC LIMIT 1)='{catalog}')::int);
    WITH wanted(character_id,kill_id,species,hero_xp,gp) AS (VALUES {','.join(hits)})
    SELECT count(*) FROM wanted w JOIN kill_settlements s USING(character_id,kill_id,species,hero_xp,gp)
    JOIN receipts r ON r.character_id=s.character_id AND r.version=s.version AND r.kind='game'
    WHERE s.team_id='' AND s.forfeit_gp=0;
    WITH wanted(character_id,reward,version) AS (VALUES {','.join(grants)})
    SELECT count(*) FROM wanted w JOIN reward_grants g USING(character_id,reward,version)
    JOIN receipts r ON r.character_id=g.character_id AND r.version=g.version AND r.kind='game';
    COMMIT;
    """
    result=subprocess.run(['/opt/homebrew/opt/postgresql@17/bin/psql','-XqAtw','-v','ON_ERROR_STOP=1',
        '-h',d/'socket','-p','55437','-U','lrmm_s1','-d','lrmm_s1_e2e','-f','-'],input=sql,
        env={'PATH':'/usr/bin:/bin','PGOPTIONS':'-c default_transaction_read_only=on'},text=True,capture_output=True)
    assert result.returncode==0,'ledger query failed'
    counts=list(map(int,result.stdout.split()))
    assert counts==[1,len(hits),len(grants)],counts
    return dict(actors=len(roles),kills=len(hits),deliveries=len(grants),boss_maps=sorted(bosses),
                catalog=catalog,matched_package=digest(package/'SHA256SUMS') if package else None)


if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('reports',type=Path,nargs='+')
    p.add_argument('--package',type=Path)
    args=p.parse_args()
    print(json.dumps(validate(args.reports,args.package)))
