"""Recover the pinned synthetic v0.9 snapshot twice. Never open an existing database."""
import argparse, hashlib, json, os, subprocess, tempfile, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
VAR=ROOT/'var/v010'
DUMP=VAR/'base/v09.dump'
PG=Path('/opt/homebrew/opt/postgresql@17/bin').resolve()
FROM='770a06df8fd284bd01bdccc5e8040a3abaed96f65c06ce9890305230aafb8011'
DB='lrmm_s1_e2e'
TABLES="""accounts adventure_ledger binding_openings character_assets characters gp_ledger ground_drops
guild_members guild_pending guild_receipts guilds item_ledger kill_rewards kill_settlements login_leases
pet_ledger pet_progress_ledger pickups positions progress receipts reward_grants s1_schema settlement_drops
social_audience social_blocks social_links social_messages social_receipts social_settings trade_moves trade_orders trade_sides""".split()
ENV={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LC_ALL':'C','HOME':str(Path.home())}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def trial(folder,install,to,prior,rollback=False,replay=False):
    start=time.monotonic()
    t=Path(tempfile.mkdtemp(prefix='lrmm-v010-up.',dir='/private/tmp'))
    assert t.resolve()==t
    d=t/'var/s1/e2e'
    sock=d/'socket'
    sock.mkdir(parents=True,mode=0o700)
    assert not (d/'data').exists() and len(str(sock))<80
    mode='rollback' if rollback else 'upgrade'
    print(mode,t,flush=True)
    def run(*args,env=ENV):
        return subprocess.check_output(args,env=env,cwd=t,text=True).strip()
    def sql(stmt):
        return run(PG/'psql',*conn,'-d',DB,'-XqAtw','-v','ON_ERROR_STOP=1','-c','BEGIN READ ONLY; '+stmt+'; COMMIT')
    def capture():
        out={}
        for name in TABLES:
            out[name]=sql(f"""select count(*)||':'||encode(sha256(convert_to(coalesce(string_agg(h,'' order by h collate "C"),''),'utf8')),'hex')
            from (select encode(sha256(convert_to(to_jsonb(t)::text,'utf8')),'hex') h from {name} t) s""")
        return out
    if not rollback:
        for name in ('lrmm','server','web'):
            run('/bin/cp','-cR',install/name,t)
        assert sha(t/'lrmm')==sha(install/'lrmm')
    run(PG/'initdb','-D',d/'data','-U','lrmm_s1','-E','UTF8','--locale=C','--auth-local=trust','--auth-host=reject')
    data=d/'data'
    conn=['-h',sock,'-p','55437','-U','lrmm_s1']
    run(PG/'pg_ctl','-D',data,'-l',d/'postgres.log','-o',f"-c listen_addresses='' -k {sock} -p 55437",'-w','start')
    try:
        pid=(data/'postmaster.pid').read_text().splitlines()
        assert pid[1]==str(data) and pid[4]==str(sock)
        run(PG/'createdb',*conn,'-w',DB)
        assert sql("select current_setting('data_directory') where current_setting('listen_addresses')='' and inet_client_addr() is null")==str(data)
        run(PG/'pg_restore',*conn,'-w','--single-transaction','--exit-on-error','-d',DB,DUMP)
        assert sql("select environment from s1_schema")==DB
        baseline=sql("select (select max(version) from migrations),version,data::json->>'manifest',(select sum(gold) from progress) from rule_revisions order by version desc limit 1")
        assert baseline=='13|15|'+FROM+'|2850',baseline
        before=capture()
        assert before['characters'].startswith('6:') and before['receipts'].startswith('30:')
        (folder/(mode+'-prior.json')).write_text(json.dumps(before))
        if rollback:
            assert prior==before
            assert sql("select to_regclass('collection_ledger') is null")=='t'
        else:
            env=dict(ENV,LRMM_FROM=FROM,LRMM_TO=to)
            for action in ['inspect','activate']:
                print(run(t/'lrmm',action,'e2e',env=env))
            run(t/'lrmm','migrate','e2e')
            current=sql("select (select max(version) from migrations),version,data::json->>'manifest',(select sum(gold) from progress) from rule_revisions order by version desc limit 1")
            assert current=='15|16|'+to+'|2850',current
            after=capture()
            assert before==after
            (folder/'after.json').write_text(json.dumps(after))
            assert sql('select count(*) from collection_ledger')==sql('select count(*) from revival_ledger')=='0'
            v=run(PG/'psql',*conn,'-d',DB,'-XqAtw','-v','ON_ERROR_STOP=1','-f',folder/'check.sql')
            (folder/'audit.json').write_text(v+'\n')
            if replay:
                cluster=sql('select system_identifier from pg_control_system()')
                assert cluster.isdecimal()
                response=json.loads(run(folder/'replay',cluster))
                assert response==dict(lookups=30,replayed=9,conflicts=9)
                current=capture()
                assert [k for k in before if current[k]!=before[k]]==['login_leases']
                assert sql('select count(*) from login_leases where expires_at>now()')=='0'
                (folder/'replay.json').write_text(json.dumps(response)+'\n')
                print('store replay',response)
        print(mode,len(before),'tables OK',round(time.monotonic()-start,3),flush=True)
        return before
    finally:
        p=(data/'postmaster.pid').read_text().splitlines()
        assert p[:2]==pid[:2] and run('/bin/ps','-ww','-p',p[0],'-o','command=')==str(PG/'postgres')+' -D '+str(data)+" -c listen_addresses= -k "+str(sock)+" -p 55437"
        run(PG/'pg_ctl','-D',data,'-m','fast','-w','stop')


def main():
    assert __debug__ and ROOT==Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web')==Path.cwd()
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('install',type=Path)
    parser.add_argument('package')
    parser.add_argument('catalog',type=Path)
    parser.add_argument('check',type=Path)
    parser.add_argument('--replay',action='store_true')
    args=parser.parse_args()
    assert sha(DUMP)=='38f972e900f4fa1e46fed304438d19de5acb4e223d3594688e9997af52dcfe95'
    assert args.install==args.install.resolve() and args.install.stat().st_uid==os.getuid()
    assert sha(args.install/'SHA256SUMS')==args.package
    subprocess.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=args.install,check=True,stdout=subprocess.DEVNULL)
    folder=Path(tempfile.mkdtemp(prefix='upgrade-',dir=VAR))
    print(folder,flush=True)
    (folder/'check.sql').write_bytes(args.check.read_bytes())
    to=json.loads(args.catalog.read_text())['id']
    if args.replay:
        subprocess.run(['go','build','-tags','v010receipt','-trimpath','-buildvcs=false','-o',
                        folder/'replay','./acceptance/v010/recovery'],cwd=ROOT/'server',check=True)
    before=trial(folder,args.install,to,None,replay=args.replay)
    trial(folder,args.install,to,before,True)
    (folder/'report.json').write_text(json.dumps(dict(tables=len(before),old=FROM,new=to,archive=sha(DUMP),package=args.package,receipts=30,characters=6,gp=2850,rollback=True))+'\n')


if __name__=='__main__':
    main()
